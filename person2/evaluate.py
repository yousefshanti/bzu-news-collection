"""Prepare, run, validate, and summarize the Person 2 OpenRouter evaluation."""

import argparse
import csv
import hashlib
import json
import os
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZipFile

import rubric_scoring

ROOT = Path(__file__).resolve().parent
API_URL = "https://openrouter.ai/api/v1/chat/completions"
RESPONSE_SCHEMA_VERSION = "outlet-evaluation-v1"
MAX_RESPONSE_TOKENS = 2500
AXES = ("leaning", "credibility")
IMPACT = ("documented_impact", "no_documented_impact", "insufficient_evidence")


@contextmanager
def lock_output(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".run.lock").open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise ValueError("Another evaluation is using this output directory") from error
        # Closing the handle releases the lock on both platforms.
        yield


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_jsonl(path):
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8-sig").splitlines()
        if line.strip()
    ]


def packet_fingerprint(*values):
    canonical = json.dumps(values, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_inputs(rubric_path):
    rubric = read_json(rubric_path)
    weighted = rubric.get("schema") == "weighted-credibility-v1"
    prompt = (ROOT / ("approved_prompt.txt" if weighted else "prompt.txt")).read_text(encoding="utf-8")
    models = read_json(ROOT / "models.json")
    packets = read_jsonl(ROOT / "evidence.jsonl")
    if rubric["status"] not in {"provisional", "approved"}:
        raise ValueError("The rubric status must be provisional or approved")
    if rubric["status"] == "approved" and not rubric.get("approval_reference", "").strip():
        raise ValueError("The approved rubric must identify its approval reference")
    if weighted:
        weights = rubric["credibility_weights_percent"]
        if (
            set(weights) != set(rubric_scoring.CRITERIA) or sum(weights.values()) != 100
            or any(type(weight) is not int or weight <= 0 for weight in weights.values())
        ):
            raise ValueError("Credibility needs four positive integer weights totaling 100")
        if {key: value["score"] for key, value in rubric["leaning"].items()} != rubric_scoring.LEANING:
            raise ValueError("The leaning categories must use the Phase 1 Q2 mapping")
    else:
        for axis in AXES:
            levels = rubric[f"{axis}_score"]
            if len(levels) < 2 or any(str(int(k)) != k or not v.strip() for k, v in levels.items()):
                raise ValueError(f"The {axis} rubric needs distinct integer keys and level descriptions")
    if not models or len({model["id"] for model in models}) != len(models):
        raise ValueError("Expected distinct model IDs")
    if len(packets) != 36 or len({p["outlet_id"] for p in packets}) != 36:
        raise ValueError("Expected 36 unique outlet packets")
    for packet in packets:
        ids = [item["id"] for item in packet["evidence"]]
        if len(set(ids)) != len(ids) or not ids:
            raise ValueError(f"Missing or duplicate evidence IDs for {packet['outlet_id']}")
    return prompt, rubric, models, packets


def response_schema(outlet_id, rubric):
    if rubric.get("schema") == "weighted-credibility-v1":
        return rubric_scoring.schema(outlet_id)
    schema = {
        "outlet_id": {"type": "string", "enum": [outlet_id]},
        "funding_summary": {"type": "string"},
        "funding_evidence_ids": {"type": "array", "items": {"type": "string"}},
        "bias_impact": {"type": "string", "enum": list(IMPACT)},
        "bias_impact_reason": {"type": "string"},
        "bias_impact_evidence_ids": {"type": "array", "items": {"type": "string"}},
    }
    for axis in AXES:
        schema[f"{axis}_score"] = {"type": ["integer", "null"], "enum": [*map(int, rubric[f"{axis}_score"]), None]}
        schema[f"{axis}_reason"] = {"type": "string"}
        schema[f"{axis}_evidence_ids"] = {"type": "array", "items": {"type": "string"}}
    return {"type": "object", "properties": schema, "required": list(schema), "additionalProperties": False}


def validate_output(result, packet, rubric):
    if rubric.get("schema") == "weighted-credibility-v1":
        return rubric_scoring.validate(result, packet)
    schema = response_schema(packet["outlet_id"], rubric)
    if not isinstance(result, dict) or set(result) != set(schema["required"]):
        raise ValueError("Response fields do not match the outlet schema")
    evidence = {item["id"]: item for item in packet["evidence"]}
    for field, spec in schema["properties"].items():
        value = result[field]
        if spec["type"] == "string" and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"{field} must be nonempty text")
        if spec["type"] == "array":
            if not isinstance(value, list) or any(not isinstance(e, str) or e not in evidence for e in value):
                raise ValueError(f"{field} must use IDs present in the evidence packet")
        if "enum" in spec and (isinstance(value, bool) or value not in spec["enum"]):
            raise ValueError(f"{field} is outside its permitted values")
        if field.endswith("_score") and value is not None and type(value) is not int:
            raise ValueError(f"{field} must be an integer or null")
    if not any(evidence[e]["kind"] == "organization" for e in result["funding_evidence_ids"]):
        raise ValueError("The funding summary needs an organization evidence citation")
    for axis in AXES:
        cited = [evidence[e] for e in result[f"{axis}_evidence_ids"]]
        if result[f"{axis}_score"] is None:
            continue
        events = {item["event"] for item in cited if item["kind"] == "article"}
        if len(events) < 2:
            raise ValueError(f"A numeric {axis} score needs two distinct article events")
        if axis == "credibility" and not any(item["kind"] == "reference" and item["event"] in events for item in cited):
            raise ValueError("A numeric credibility score needs a reference for an article event")
    if result["bias_impact"] in {"documented_impact", "no_documented_impact"}:
        cited = [evidence[e] for e in result["bias_impact_evidence_ids"]]
        events = {item["event"] for item in cited if item["kind"] == "article"}
        if not any(item["kind"] == "reference" and item["event"] in events for item in cited):
            raise ValueError("A bias impact conclusion needs an article and reference for the same event")
    return result


def load_key(env_file):
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = raw.strip().removeprefix("export ").partition("=")
            if name.strip() == "OPENROUTER_API_KEY":
                return value.strip().strip("'\"")
    return ""


def request_model(key, model, prompt, rubric, packet):
    schema = response_schema(packet["outlet_id"], rubric)
    if model["id"].startswith("anthropic/") and rubric.get("schema") != "weighted-credibility-v1":
        # Anthropic checks enum values against one type at a time.
        for axis in AXES:
            field = f"{axis}_score"
            grades = [value for value in schema["properties"][field]["enum"] if value is not None]
            schema["properties"][field] = {"anyOf": [{"type": "integer", "enum": grades}, {"type": "null"}]}
    message = {"rubric": rubric, "packet": packet}
    body = {
        "model": model["id"],
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(message, ensure_ascii=False)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "outlet_evaluation", "strict": True, "schema": schema},
        },
        "provider": {"require_parameters": True},
        "max_tokens": MAX_RESPONSE_TOKENS,
    }
    if "temperature" in model:
        body["temperature"] = model["temperature"]
    if "reasoning" in model:
        body["reasoning"] = model["reasoning"]
    request = Request(
        API_URL,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=120) as response:
        return json.load(response)


def append_result(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def evaluate_pair(key, model, prompt, rubric, packet, fingerprint):
    pair = (packet["outlet_id"], model["id"])
    hard_stop = False
    record = {
        "outlet_id": pair[0], "model_id": pair[1], "input_fingerprint": fingerprint,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "max_response_tokens": MAX_RESPONSE_TOKENS,
    }
    try:
        payload = request_model(key, model, prompt, rubric, packet)
        record["response_id"] = payload.get("id")
        record["provider_model"] = payload.get("model")
        record["usage"] = payload.get("usage")
        record["provider"] = payload.get("provider")
        choice = payload["choices"][0]
        content = choice["message"].get("content")
        record["raw_content"] = content
        if choice.get("finish_reason") in {"length", "content_filter", "error"}:
            raise ValueError(f"Request ended with finish reason {choice['finish_reason']}")
        parsed = json.loads(content)
        result = validate_output(parsed, packet, rubric)
        record.update(status="valid", result=result)
        normalized = [field for field in result if parsed[field] != result[field]]
        if normalized:
            record["normalized_fields"] = normalized
    except HTTPError as error:
        detail = f"HTTP {error.code}"
        if error.code == 400:
            try:
                body = json.load(error).get("error") or {}
                message = body.get("message", "")
                metadata = body.get("metadata") or {}
                upstream = metadata.get("raw")
                if isinstance(upstream, str) and upstream:
                    try:
                        upstream_body = json.loads(upstream)
                        upstream = (upstream_body.get("error") or {}).get("message", upstream)
                    except (ValueError, AttributeError):
                        pass
                    message = f"{metadata.get('provider_name', 'provider')}: {upstream}"
                if isinstance(message, str) and message:
                    detail += ": " + " ".join(message.replace(key, "[redacted]").split())[:220]
            except (ValueError, AttributeError):
                pass
        record.update(status="http_error", error=detail)
        hard_stop = error.code in {401, 402, 403, 429}
    except (URLError, TimeoutError) as error:
        record.update(status="network_error", error=type(error).__name__)
        hard_stop = True
    except (ValueError, IndexError, KeyError, TypeError) as error:
        record.update(status="invalid_output", error=str(error))
    return record, hard_stop


def run_models(args, prompt, rubric, models, packets, fingerprint):
    if not args.pilot and rubric["status"] != "approved" and not args.allow_provisional:
        raise ValueError("Full scoring requires the approved rubric or --allow-provisional")
    key = load_key(args.env_file)
    if not key:
        raise ValueError("OPENROUTER_API_KEY is unavailable in the environment and the selected .env file")
    records = read_jsonl(args.out / "responses.jsonl")
    successful = {
        (r["outlet_id"], r["model_id"])
        for r in records
        if r.get("input_fingerprint") == fingerprint and r.get("status") == "valid"
    }
    pending = [
        (packet, model) for packet in packets for model in models
        if (packet["outlet_id"], model["id"]) not in successful
    ][:args.max_requests]
    submitted = 0
    failures = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for first in range(0, len(pending), args.workers):
            batch = pending[first:first + args.workers]
            requests = [
                executor.submit(evaluate_pair, key, model, prompt, rubric, packet, fingerprint)
                for packet, model in batch
            ]
            submitted += len(requests)
            stop = False
            for request in as_completed(requests):
                record, hard_stop = request.result()
                append_result(args.out / "responses.jsonl", record)
                failures += record["status"] != "valid"
                stop = stop or hard_stop
                print(f"{record['outlet_id']} | {record['model_id']} | {record['status']}", flush=True)
            if stop:
                break
    return submitted, failures


def axis_summary(results, axis, expected):
    scores = [r[f"{axis}_score"] for r in results if r[f"{axis}_score"] is not None]
    freq = Counter(scores)
    summary = {"score": "", "agreement_pct": "", "rated_models": len(scores), "status": "pending", "votes": ""}
    if scores:
        summary["votes"] = "|".join(f"{number}:{freq[number]}" for number in sorted(freq))
    if len(scores) < 2:
        if results:
            summary["status"] = "insufficient_scored_models"
        return summary
    top_score, top_count = freq.most_common(1)[0]
    summary["agreement_pct"] = round(100 * top_count / len(scores), 2)
    if top_count * 2 > len(scores):
        summary["score"] = top_score
        summary["status"] = "majority" if len(scores) == expected else "partial_majority"
    else:
        tied = sum(count == top_count for count in freq.values()) > 1
        summary["status"] = "tie" if tied else "no_majority"
    return summary


def summarize(out, rubric, models, packets, fingerprint):
    weighted = rubric.get("schema") == "weighted-credibility-v1"
    valid = {}
    attempted = set()
    by_outlet = {p["outlet_id"]: p for p in packets}
    model_ids = {model["id"] for model in models}
    for row in read_jsonl(out / "responses.jsonl"):
        if row.get("input_fingerprint") != fingerprint:
            continue
        if row["outlet_id"] not in by_outlet or row["model_id"] not in model_ids:
            continue
        pair = (row["outlet_id"], row["model_id"])
        attempted.add(pair)
        if row.get("status") == "valid":
            valid[pair] = validate_output(row["result"], by_outlet[row["outlet_id"]], rubric)
    per_model = {
        pair: rubric_scoring.scores(result, rubric["credibility_weights_percent"])
        for pair, result in valid.items()
    } if weighted else {}
    rows = []
    for packet in packets:
        pairs = [(packet["outlet_id"], model["id"]) for model in models]
        results = [valid[pair] for pair in pairs if pair in valid]
        attempted_count = sum(pair in attempted for pair in pairs)
        if len(results) == len(models):
            run_status = "complete"
        elif results:
            run_status = "partial"
        else:
            run_status = "no_valid_response" if attempted_count else "pending"
        row = {
            "outlet_id": packet["outlet_id"], "outlet": packet["outlet"], "pilot": "yes" if packet["pilot"] else "no",
            "rubric_version": rubric["version"], "rubric_status": rubric["status"],
            "expected_models": len(models), "attempted_models": attempted_count,
            "valid_responses": len(results), "run_status": run_status, "input_fingerprint": fingerprint,
        }
        for axis in AXES:
            if weighted:
                values = [per_model[pair][axis] for pair in pairs if pair in per_model]
                summary = rubric_scoring.axis_summary(values, axis, len(models), len(results))
            else:
                summary = axis_summary(results, axis, len(models))
            row.update({f"{axis}_{field}": value for field, value in summary.items()})
        if weighted:
            impact = Counter(result["bias_affects_credibility"] for result in results)
            row.update({f"bias_{option}_votes": impact[option] for option in rubric_scoring.IMPACT})
        rows.append(row)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=out, delete=False, mode="w", encoding="utf-8-sig", newline="") as handle:
        temp_path = Path(handle.name)
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    try:
        temp_path.replace(out / "outlet_scores.csv")
    finally:
        temp_path.unlink(missing_ok=True)
    planned = len(packets) * len(models)
    print(f"{len(valid)}/{planned} valid responses across {len(packets)} outlets using {rubric['version']}.")
    if weighted:
        rubric_scoring.write_agreement(out / "agreement.json", per_model, models, packets, AXES)
        rubric_scoring.write_model_scores(out / "model_scores.csv", valid, per_model)
    return rows


def package_submission(out, archive, rubric_path, models, rows, fingerprint, pilot=False):
    if pilot:
        rows = [row for row in rows if row["pilot"] == "yes"]
    expected_pairs = {(row["outlet_id"], model["id"]) for row in rows for model in models}
    valid_count = sum(row["valid_responses"] for row in rows)
    package_type = "Pilot package" if pilot else "Final submission"
    if valid_count != len(expected_pairs):
        raise ValueError(f"{package_type} needs all {len(expected_pairs)} valid model responses. Found {valid_count}.")

    ledger = [
        row for row in read_jsonl(out / "responses.jsonl")
        if row.get("input_fingerprint") == fingerprint
        and (row.get("outlet_id"), row.get("model_id")) in expected_pairs
        and (not pilot or row.get("status") == "valid")
    ]
    project_files = (
        ".gitignore", "README.md", "outlets.csv", "outlet_research.tsv", "evidence.jsonl",
        "reference_evidence.json", "phase1_q2_reference.csv", "source_registry.json",
        "prompt.txt", "approved_prompt.txt", "models.json", "evaluate.py", "build_evidence.py", "rubric_scoring.py",
    )
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=archive.parent, delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        with ZipFile(temp_path, mode="w", compression=ZIP_DEFLATED) as submission:
            for name in project_files:
                submission.write(ROOT / name, arcname=f"person2/{name}")
            if pilot:
                submission.write(rubric_path, arcname="person2/rubric.json")
            else:
                submission.write(ROOT / "rubric.json", arcname="person2/rubric.json")
                submission.write(rubric_path, arcname="person2/approved_rubric.json")
            submission.write(out / "outlet_scores.csv", arcname="person2/outlet_scores.csv")
            if read_json(rubric_path).get("schema") == "weighted-credibility-v1":
                submission.write(out / "agreement.json", arcname="person2/agreement.json")
                submission.write(out / "model_scores.csv", arcname="person2/model_scores.csv")
            submission.writestr(
                "person2/responses.jsonl",
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in ledger),
            )
        temp_path.replace(archive)
    finally:
        temp_path.unlink(missing_ok=True)

    unresolved = sum(row[f"{axis}_score"] == "" for row in rows for axis in AXES)
    print(f"{package_type}: {len(rows)} outlets and {valid_count} valid responses at {archive.resolve()}.")
    if unresolved:
        print(f"The table records {unresolved} outlet-axis outcomes without a grade.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run", "summarize", "package"))
    parser.add_argument("--pilot", action="store_true", help="Select the four pilot outlets for plan, run, or package")
    parser.add_argument("--rubric", type=Path, default=ROOT / "rubric.json")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--out", type=Path, default=ROOT)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--max-requests", type=int, help="Stop this invocation after the given number of requests")
    parser.add_argument("--workers", type=int, default=1, help="Maximum concurrent model requests")
    parser.add_argument("--allow-provisional", action="store_true", help="Allow a clearly marked provisional full run")
    args = parser.parse_args()
    if args.max_requests is not None and args.max_requests < 1:
        parser.error("--max-requests must be positive")
    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.archive is None:
        args.archive = ROOT.parent / ("Person2-pilot.zip" if args.pilot else "Person2-final.zip")
    if args.action == "package" and args.archive.suffix.lower() != ".zip":
        parser.error("package needs a .zip archive")
    try:
        prompt, rubric, models, packets = load_inputs(args.rubric)
        fingerprint = packet_fingerprint(RESPONSE_SCHEMA_VERSION, prompt, rubric, models, packets)
        selected = [p for p in packets if p["pilot"]] if args.pilot else packets
        if args.action == "plan":
            print(json.dumps({
                "rubric": rubric["version"], "rubric_status": rubric["status"],
                "outlets": [p["outlet_id"] for p in selected], "models": [m["id"] for m in models],
                "planned_requests": len(selected) * len(models), "input_fingerprint": fingerprint,
            }, indent=2))
            return 0
        if args.action == "package" and not args.pilot and rubric["status"] != "approved":
            raise ValueError("Final submission requires the approved outlet rubric")
        failures = 0
        with lock_output(args.out):
            if args.action == "run":
                submitted, failures = run_models(args, prompt, rubric, models, selected, fingerprint)
                print(f"Submitted {submitted} requests this invocation, with {failures} failed or invalid responses.")
            rows = summarize(args.out, rubric, models, packets, fingerprint)
            if args.action == "package":
                package_submission(args.out, args.archive, args.rubric, models, rows, fingerprint, pilot=args.pilot)
        return int(failures > 0)
    except (OSError, ValueError, KeyError) as error:
        print(f"Evaluation stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
