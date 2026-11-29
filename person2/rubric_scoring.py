"""Person 1's five-level leaning and weighted credibility rubric."""

import csv
import json
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations
from statistics import median

CRITERIA = ("cred_accuracy", "cred_sourcing", "cred_transparency", "cred_news_vs_opinion")
LEANING = {
    "strong_israeli": -2, "lean_israeli": -1, "neutral": 0,
    "lean_palestinian": 1, "strong_palestinian": 2, "insufficient_info": None,
}
CONFIDENCE = ("high", "medium", "low")
IMPACT = ("yes", "partly", "no", "insufficient_info")


def schema(outlet_id):
    def category(options):
        return {"type": "string", "enum": list(options)}

    reasons = {"type": "array", "items": {"type": "string"}}
    grade = {"anyOf": [{"type": "integer", "enum": list(range(1, 6))}, {"type": "null"}]}
    properties = {
        "channel": category((outlet_id,)),
        "funding_and_ownership": {"type": "string"},
        "leaning_evidence": reasons,
        "leaning": category(LEANING),
        "leaning_confidence": category(CONFIDENCE),
        "credibility_evidence": reasons,
        **{key: grade for key in CRITERIA},
        "credibility_confidence": category(CONFIDENCE),
        "bias_affects_credibility": category(IMPACT),
        "bias_affects_credibility_reason": {"type": "string"},
    }
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def validate(result, packet):
    properties = schema(packet["outlet_id"])["properties"]
    if not isinstance(result, dict) or set(result) != set(properties):
        raise ValueError("Response fields do not match Person 1's rubric")
    result = dict(result)
    for field, rule in properties.items():
        value = result[field]
        if field in CRITERIA:
            if value is not None and (type(value) is not int or not 1 <= value <= 5):
                raise ValueError(f"{field} must be an integer from 1 to 5 or null")
        elif rule["type"] == "array":
            if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
                raise ValueError(f"{field} must contain up to three nonempty evidence statements")
            if len(value) > 3:
                # Consolidate the excess reasons into the third entry. The ledger retains the original reply.
                result[field] = value[:2] + [" ".join(value[2:])]
        elif not isinstance(value, str) or not value.strip() or ("enum" in rule and value not in rule["enum"]):
            raise ValueError(f"{field} has an invalid value")

    evidence = {item["id"].casefold(): item["id"] for item in packet["evidence"]}
    citation_pattern = re.compile(r"[\w-]+-e\d{2,}", re.IGNORECASE)
    for axis, scored in (
        ("leaning", result["leaning"] != "insufficient_info"),
        ("credibility", any(result[criterion] is not None for criterion in CRITERIA)),
    ):
        reasoning = " ".join(result[f"{axis}_evidence"])
        citations = {citation.casefold() for citation in citation_pattern.findall(reasoning)}
        if citations - evidence.keys() or (scored and not citations):
            raise ValueError(f"{axis}_evidence must cite supplied evidence IDs")
        result[f"{axis}_evidence"] = [
            citation_pattern.sub(lambda match: evidence[match.group().casefold()], item)
            for item in result[f"{axis}_evidence"]
        ]
    return {key: result[key] for key in properties}


def scores(result, weights):
    credibility = None
    if all(result[key] is not None for key in CRITERIA):
        credibility = Decimal(sum(result[key] * weights[key] for key in CRITERIA)) / 100
    return {"leaning": LEANING[result["leaning"]], "credibility": credibility}


def category(value, axis):
    if value is None or value == "":
        return None
    return value if axis == "leaning" else int(Decimal(value).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def axis_summary(values, axis, expected_models, responses):
    numeric = [value for value in values if value is not None]
    freq = Counter(category(value, axis) for value in numeric)
    output = {
        "score": "", "agreement_pct": "", "rated_models": len(numeric),
        "abstentions": responses - len(numeric), "status": "pending", "votes": "",
        "spread": "", "review": "",
    }
    if axis == "credibility":
        output["display_band"] = ""
    if numeric:
        output["votes"] = "|".join(f"{grade}:{freq[grade]}" for grade in sorted(freq))
        output["spread"] = max(numeric) - min(numeric)
        output["review"] = "yes" if output["spread"] >= 2 else "no"
    if len(numeric) >= 2:
        output["agreement_pct"] = round(100 * max(freq.values()) / len(numeric), 2)
    if responses:
        output["status"] = "unrated" if (responses - len(numeric)) * 2 > expected_models else "partial"
    if responses == expected_models and len(numeric) * 2 >= expected_models and numeric:
        value = median(numeric)
        output.update(score=value, status="rated")
        if axis == "credibility":
            output["display_band"] = category(value, axis)
    return output


def fleiss_kappa(items, panel_size):
    if not items:
        return None
    totals = Counter()
    agreements = []
    for item in items:
        counts = Counter(item)
        totals.update(counts)
        agreements.append(sum(v * (v - 1) for v in counts.values()) / (panel_size * (panel_size - 1)))
    observed = sum(agreements) / len(agreements)
    expected = sum((n / (len(items) * panel_size)) ** 2 for n in totals.values())
    return round((observed - expected) / (1 - expected), 6) if expected < 1 else None


def cohen_kappa(pairs, penalty):
    if not pairs:
        return None
    left, right = map(Counter, zip(*pairs))
    expected = sum(penalty(x, y) * nx * ny for x, nx in left.items() for y, ny in right.items()) / len(pairs) ** 2
    observed = sum(penalty(x, y) for x, y in pairs) / len(pairs)
    return round(1 - observed / expected, 6) if expected else None


def write_agreement(path, per_model, models, packets, axes):
    ids = [model["id"] for model in models]
    report = {}
    for axis in axes:
        panels = [
            [category(per_model.get((packet["outlet_id"], model), {}).get(axis), axis) for model in ids]
            for packet in packets
        ]
        complete = [panel for panel in panels if None not in panel]
        pairwise = []
        for i, j in combinations(range(len(ids)), 2):
            pairs = [(panel[i], panel[j]) for panel in panels if panel[i] is not None and panel[j] is not None]
            pairwise.append({
                "models": [ids[i], ids[j]], "eligible_outlets": len(pairs),
                "cohen_kappa": cohen_kappa(pairs, lambda x, y: x != y),
                "quadratic_weighted_kappa": cohen_kappa(pairs, lambda x, y: (x - y) ** 2),
            })
        report[axis] = {"eligible_outlets": len(complete), "fleiss_kappa": fleiss_kappa(complete, len(ids)), "pairwise": pairwise}
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def write_model_scores(path, valid, per_model):
    fields = [
        "outlet_id", "model_id", "leaning", "leaning_score", "leaning_confidence",
        *CRITERIA, "credibility_score", "credibility_display_band", "credibility_confidence", "bias_affects_credibility",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for (outlet_id, model_id), result in sorted(valid.items()):
            scores = per_model[outlet_id, model_id]
            writer.writerow({
                "outlet_id": outlet_id, "model_id": model_id,
                "leaning_score": scores["leaning"], "credibility_score": scores["credibility"],
                "credibility_display_band": category(scores["credibility"], "credibility"),
                **{key: result[key] for key in fields if key in result},
            })
