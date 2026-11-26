"""OpenRouter annotation runner (resumable, cost-ledgered, hard budget stop).

  python annotate.py run --models luna,gemini,deepseek,opus --ids ids.txt --run pilot [--workers 6]
  python annotate.py credit

One article per request, system + user only. Raw responses -> data/raw/<model>.jsonl,
ledger -> reports/cost_ledger.csv. A (model, id, run, prompt_version) key with a valid answer,
or with 3 failed attempts, is never requested again.
"""
import argparse, csv, json, os, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

P1 = Path(__file__).resolve().parents[1]
ROOT = P1.parents[1]
RAW, LEDGER = P1 / "data/raw", P1 / "reports/cost_ledger.csv"
HARD_SPEND, MIN_REMAINING, MAX_ATTEMPTS = 8.30, 0.50, 3
API = "https://openrouter.ai/api/v1"
BAD_TAGS = re.compile(r"flex|fast|priority|spot|ultrafast|nitro|fp4", re.I)

MODELS = {
    # name: (model id, provider slugs allowed (default tiers only), extra params)
    "luna": ("openai/gpt-6-luna", ["openai", "azure"], {"seed": 20231007}),
    "gemini": ("google/gemini-3.8-flash", ["google-ai-studio"], {"temperature": 0, "seed": 20231007}),
    "deepseek": ("deepseek/deepseek-v4.1-flash", None, {"temperature": 0}),  # None = all default-tier, non-fp4 endpoints except EXCLUDE
    "haiku": ("anthropic/claude-haiku-5.5", ["anthropic", "azure/global", "google-vertex/global"], {}),  # no temperature/seed offered
    "opus": ("anthropic/claude-opus-5.5", ["anthropic", "azure/global", "google-vertex/global", "claude-on-aws"], {}),
}
EXCLUDE_TAGS = {"baidu/fp8"}  # returned keys in alphabetical order (label before evidence) in the pilot
REASONING = {}  # filled from reports/reasoning_probe.json (lowest effort each model accepts)

Q0 = ["relevant", "partly_relevant", "not_relevant", "insufficient_text"]
Q1 = ["palestinian_side", "israeli_side", "neutral"]
Q2 = ["strong_israeli", "lean_israeli", "neutral", "lean_palestinian", "strong_palestinian"]
CONF = ["high", "medium", "low"]
SOFT = {"field_order", "extra_text", "evidence_over_3"}  # flagged, but the answer counts as valid
FIELDS = [("q0_relevance", Q0), ("q1_evidence", "ev"), ("q1_reasoning", "s"), ("q1_interest", Q1), ("q1_confidence", CONF),
          ("q2_evidence", "ev"), ("q2_reasoning", "s"), ("q2_framing", Q2), ("q2_confidence", CONF)]


def schema():
    props = {}
    for f, kind in FIELDS:
        # nullable fields as anyOf: Anthropic rejects enum + ["string","null"]
        if kind == "ev":
            props[f] = {"anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "null"}]}
        elif kind == "s":
            props[f] = {"anyOf": [{"type": "string"}, {"type": "null"}]}
        elif f == "q0_relevance":
            props[f] = {"type": "string", "enum": kind}
        else:
            props[f] = {"anyOf": [{"type": "string", "enum": kind}, {"type": "null"}]}
    return {"type": "json_schema", "json_schema": {"name": "annotation", "strict": True, "schema": {
        "type": "object", "properties": props, "required": [f for f, _ in FIELDS], "additionalProperties": False}}}


def load_prompt(version):
    t = (P1 / f"prompt_{version}.txt").read_text(encoding="utf-8")
    sys_part, user_part = t.split("\nUSER:\n", 1)
    return sys_part.removeprefix("SYSTEM:\n").strip(), user_part.strip()


def key():
    for line in (ROOT / ".env").read_text().splitlines():
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("OPENROUTER_API_KEY missing in .env")


def http(method, path, body=None, timeout=180):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def remaining_credit():
    d = http("GET", "/credits")["data"]
    return d["total_credits"] - d["total_usage"]


def endpoints(model_id):
    eps = http("GET", f"/models/{model_id}/endpoints")["data"]["endpoints"]
    return eps


def provider_cfg(name):
    mid, allow, extra = MODELS[name]
    eps = endpoints(mid)
    ok = []
    for e in eps:
        tag = e.get("tag") or ""
        if BAD_TAGS.search(tag) or BAD_TAGS.search(e.get("quantization") or ""):
            continue
        sp = set(e.get("supported_parameters", []))
        if "structured_outputs" not in sp or any(p not in sp for p in extra):
            continue
        if allow and tag not in allow or tag in EXCLUDE_TAGS:
            continue
        ok.append((float(e["pricing"]["prompt"]) + float(e["pricing"]["completion"]), tag, e))
    ok.sort(key=lambda x: x[0])
    if not ok:
        sys.exit(f"no eligible endpoint for {name}")
    return {"only": [t for _, t, _ in ok], "sort": "price", "allow_fallbacks": True, "require_parameters": True,
            "data_collection": "deny"}, ok[0][2]["pricing"]


_lock = threading.Lock()


def spent():
    if not LEDGER.exists():
        return 0.0
    return sum(float(r["cost"] or 0) for r in csv.DictReader(open(LEDGER)))


def ledger_add(row):
    with _lock:
        new = not LEDGER.exists()
        with open(LEDGER, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)


def raw_add(name, rec):
    with _lock:
        RAW.mkdir(parents=True, exist_ok=True)
        with open(RAW / f"{name}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def validate(content, article):
    """-> (obj or None, list of errors, evidence stats)"""
    errs = []
    try:
        obj = json.loads(content)
    except Exception:
        # first complete JSON object; anything around it is flagged (e.g. leaked reasoning, trailing junk)
        start = (content or "").find("{")
        try:
            obj, _ = json.JSONDecoder().raw_decode(content, start)
            errs.append("extra_text")
        except Exception:
            return None, ["json_parse"], (0, 0)
    if not isinstance(obj, dict):
        return None, ["not_object"], (0, 0)
    if list(obj) != [f for f, _ in FIELDS]:
        errs.append("field_order" if set(obj) == {f for f, _ in FIELDS} else "fields")
    for f, kind in FIELDS:
        v = obj.get(f)
        if kind == "ev":
            if v is not None and (not isinstance(v, list) or not all(isinstance(x, str) for x in v)):
                errs.append(f"{f}_type")
            elif v is not None and len(v) > 3:  # soft: labels are fine, keep the first 3 quotes
                errs.append("evidence_over_3")
                obj[f] = v[:3]
        elif kind == "s":
            if v is not None and not isinstance(v, str):
                errs.append(f"{f}_type")
        elif v is not None and v not in kind or (f == "q0_relevance" and v is None):
            errs.append(f"{f}_value")
    if obj.get("q0_relevance") in ("not_relevant", "insufficient_text"):
        if any(obj.get(f) is not None for f, _ in FIELDS[1:]):
            errs.append("null_consistency")
    elif obj.get("q0_relevance") in ("relevant", "partly_relevant"):
        if obj.get("q1_interest") is None or obj.get("q2_framing") is None:
            errs.append("missing_label")
    ev = [x for f in ("q1_evidence", "q2_evidence") for x in (obj.get(f) or []) if isinstance(x, str)]
    return obj, errs, (sum(1 for x in ev if x and x in article), len(ev))


def is_valid(r):
    """Re-check a raw record with the current validator (rules may have been relaxed since it was written)."""
    if not r.get("raw_output"):
        return False
    obj, errs, _ = validate(r["raw_output"], "")
    return obj is not None and not [e for e in errs if e not in SOFT]


def user_parts(user_t, text):
    """Same user text as one string, split so the constant instruction prefix can be cached
    (cache_control is used by Anthropic/Gemini; others cache identical prefixes automatically)."""
    head, tail = user_t.split("{article_text}", 1)
    return [{"type": "text", "text": head, "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": text + tail}]


def done_keys(name):
    p, done, tries = RAW / f"{name}.jsonl", set(), {}
    if p.exists():
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            k = (r["id"], r["run"], r["prompt_version"])
            if is_valid(r):
                done.add(k)
            if r.get("raw_output") is not None:  # unbilled errors (e.g. HTTP 400) do not use up attempts
                tries[k] = tries.get(k, 0) + 1
    return done | {k for k, n in tries.items() if n >= MAX_ATTEMPTS}, tries


class Budget(Exception):
    pass


def one(name, item, run, version, prov, sys_p, user_t, tries0):
    mid, _, extra = MODELS[name]
    k = (item["id"], run, version)
    for attempt in range(tries0.get(k, 0) + 1, MAX_ATTEMPTS + 1):
        with _lock:
            if spent() >= HARD_SPEND:
                raise Budget(f"cumulative spend reached ${HARD_SPEND}")
        body = {"model": mid, "max_tokens": 600, "response_format": schema(), "provider": prov,
                "usage": {"include": True},
                "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": user_parts(user_t, item["text"])}],
                **extra}
        if REASONING.get(name):
            body["reasoning"] = REASONING[name]
        t0 = datetime.now(timezone.utc).isoformat(timespec="seconds")
        err, resp = None, None
        try:
            resp = http("POST", "/chat/completions", body)
        except urllib.error.HTTPError as e:
            err = f"http_{e.code}: {e.read()[:300].decode('utf-8', 'replace')}"
        except Exception as e:
            err = f"{type(e).__name__}: {e}"[:300]
        usage = (resp or {}).get("usage") or {}
        content = None
        if resp and resp.get("choices"):
            content = resp["choices"][0]["message"].get("content")
        obj, errs, (ev_ok, ev_n) = validate(content or "", item["text"]) if content else (None, [err or "empty"], (0, 0))
        valid = obj is not None and not [e for e in errs if e not in SOFT]
        rec = {"id": item["id"], "run": run, "prompt_version": version, "attempt": attempt, "request_time": t0,
               "model": (resp or {}).get("model", mid), "provider": (resp or {}).get("provider"), "usage": usage,
               "cost": usage.get("cost"), "raw_output": content, "error": err, "errors": errs, "valid": valid,
               "evidence_ok": ev_ok, "evidence_n": ev_n,
               "finish_reason": (resp or {}).get("choices", [{}])[0].get("finish_reason") if resp else None}
        raw_add(name, rec)
        ptd = usage.get("prompt_tokens_details") or {}
        ctd = usage.get("completion_tokens_details") or {}
        ledger_add({"time": t0, "model": name, "model_id": rec["model"], "provider": rec["provider"], "id": item["id"],
                    "run": run, "prompt_version": version, "attempt": attempt,
                    "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
                    "cached_tokens": ptd.get("cached_tokens"), "cache_write_tokens": ptd.get("cache_write_tokens"),
                    "reasoning_tokens": ctd.get("reasoning_tokens"), "cost": usage.get("cost") or 0, "valid": valid})
        if valid:
            return
        time.sleep(2 * attempt)


def cmd_run(a):
    global REASONING
    rp = P1 / "reports/reasoning_probe.json"
    if rp.exists():
        REASONING = {k: v["use"] for k, v in json.load(open(rp)).items() if v.get("use")}
    items = {json.loads(l)["id"]: json.loads(l) for l in open(a.items, encoding="utf-8")}
    ids = [l.strip() for l in open(a.ids) if l.strip()] if a.ids else list(items)
    sys_p, user_t = load_prompt(a.version)
    names = a.models.split(",")
    plan, est = {}, 0.0
    for n in names:
        prov, price = provider_cfg(n)
        done, tries = done_keys(n)
        todo = [i for i in ids if (i, a.run, a.version) not in done]
        plan[n] = (prov, todo, tries)
        toks = sum(len(sys_p + user_t + items[i]["text"]) / 2.6 for i in todo)  # ~2.6 chars/token, Arabic-heavy
        est += toks * float(price["prompt"]) + len(todo) * 450 * float(price["completion"])
        print(f"{n}: {len(todo)} to do, providers {prov['only']}")
    rem = remaining_credit()
    print(f"estimated cost ${est:.3f}; remaining credit ${rem:.2f}; spent so far ${spent():.4f}")
    if est > rem - MIN_REMAINING or spent() + est > HARD_SPEND:
        sys.exit("STOP: estimate exceeds budget")
    if a.dry:
        return
    stop = threading.Event()
    counter = [0]

    def task(n, item_id):
        if stop.is_set():
            return
        prov, _, tries = plan[n]
        try:
            one(n, items[item_id], a.run, a.version, prov, sys_p, user_t, tries)
        except Budget as e:
            print("HARD STOP:", e)
            stop.set()
        with _lock:
            counter[0] += 1
            check = counter[0] % 50 == 0
        if check and remaining_credit() < MIN_REMAINING:
            print("HARD STOP: remaining credit below $0.50")
            stop.set()

    with ThreadPoolExecutor(a.workers * len(names)) as ex:
        for n in names:
            for i in plan[n][1]:
                ex.submit(task, n, i)
    print(f"done; spent so far ${spent():.4f}; remaining ${remaining_credit():.2f}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--models", required=True)
    r.add_argument("--ids")
    r.add_argument("--items", default=str(P1 / "data/sample_blind.jsonl"))
    r.add_argument("--run", required=True)
    r.add_argument("--version", default="v1")
    r.add_argument("--workers", type=int, default=6)
    r.add_argument("--dry", action="store_true")
    sub.add_parser("credit")
    a = ap.parse_args()
    if a.cmd == "credit":
        print(f"remaining ${remaining_credit():.2f}; ledger spend ${spent():.4f}")
    else:
        cmd_run(a)


if __name__ == "__main__":
    main()
