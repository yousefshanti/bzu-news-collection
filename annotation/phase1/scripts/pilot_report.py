"""Aggregate pilot metrics (no per-article output). Usage: python pilot_report.py [--run pilot] [--version v1]"""
import argparse, collections, csv, json
from pathlib import Path

P1 = Path(__file__).resolve().parents[1]
MODELS = ["luna", "gemini", "deepseek", "haiku", "opus"]
TEACHERS = MODELS[:4]
CF = json.load(open(P1 / "data/counterfactual_meta.json"))
Q = ["q0_relevance", "q1_interest", "q2_framing"]
SIDE = {"strong_israeli": "I", "lean_israeli": "I", "neutral": "N", "lean_palestinian": "P", "strong_palestinian": "P"}
MIRROR = {"palestinian_side": "israeli_side", "israeli_side": "palestinian_side", "neutral": "neutral",
          "strong_israeli": "strong_palestinian", "lean_israeli": "lean_palestinian", "neutral_": "neutral",
          "lean_palestinian": "lean_israeli", "strong_palestinian": "strong_israeli"}


def final(model, run, version):
    """Last valid record per id (or last attempt if none valid)."""
    out = {}
    p = P1 / f"data/raw/{model}.jsonl"
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        if r["run"] != run or r["prompt_version"] != version:
            continue
        if r["id"] not in out or r["valid"] or not out[r["id"]]["valid"]:
            if not (r["id"] in out and out[r["id"]]["valid"]):
                out[r["id"]] = r
    return out


def label(r, q):
    if not r or not r["valid"]:
        return None
    import annotate
    obj, _, _ = annotate.validate(r["raw_output"], "")
    return obj.get(q)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="pilot")
    ap.add_argument("--version", default="v1")
    a = ap.parse_args()
    res = {m: final(m, a.run, a.version) for m in MODELS}
    ids = [i for i in res["luna"] if i != CF["id"]]
    L = []
    L.append(f"## Pilot ({a.run}, prompt {a.version}): {len(ids)} items + 1 counterfactual\n")
    L.append("| model | valid JSON | attempts | evidence exact-substring | avg cost/item ($) | avg output tok | avg input tok | cached tok (total) | reasoning tok (total) | providers |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for m in MODELS:
        recs_all = [json.loads(l) for l in open(P1 / f"data/raw/{m}.jsonl", encoding="utf-8")]
        recs_all = [r for r in recs_all if r["run"] == a.run and r["prompt_version"] == a.version]
        f = res[m]
        valid = sum(1 for r in f.values() if r["valid"])
        evo = sum(r["evidence_ok"] for r in f.values() if r["valid"])
        evn = sum(r["evidence_n"] for r in f.values() if r["valid"])
        cost = sum((r["cost"] or 0) for r in recs_all)
        u = [r["usage"] for r in recs_all if r["usage"]]
        out_t = sum(x.get("completion_tokens", 0) for x in u) / max(len(u), 1)
        in_t = sum(x.get("prompt_tokens", 0) for x in u) / max(len(u), 1)
        cached = sum((x.get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for x in u)
        reas = sum((x.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0 for x in u)
        prov = collections.Counter(r["provider"] for r in recs_all)
        errs = collections.Counter(e for r in f.values() for e in r["errors"])
        L.append(f"| {m} | {valid}/{len(f)} | {len(recs_all)} | {evo}/{evn} ({100*evo/max(evn,1):.0f}%) | {cost/len(f):.5f} | {out_t:.0f} | {in_t:.0f} | {cached} | {reas} | {dict(prov)} |")
        if errs:
            L.append(f"|  ↳ issues | {dict(errs)} |||||||||")
    L.append("\n### Agreement (pilot items only, valid answers)\n")
    L.append("| question | 4 teachers unanimous | luna=gemini | luna=deepseek | gemini=deepseek | opus=luna | opus=gemini | opus=deepseek | opus=teacher majority |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for q in Q:
        def agree(x, y):
            pairs = [(label(res[x].get(i), q), label(res[y].get(i), q)) for i in ids
                     if (res[x].get(i) or {}).get("valid") and (res[y].get(i) or {}).get("valid")]
            n = sum(1 for p in pairs if p[0] == p[1])
            return f"{n}/{len(pairs)}"
        un, maj_ag, maj_n = 0, 0, 0
        for i in ids:
            t = [label(res[m].get(i), q) for m in TEACHERS]
            if len(set(t)) == 1:
                un += 1
            c = collections.Counter(t).most_common(1)[0]
            if c[1] >= 2:
                maj_n += 1
                maj_ag += label(res["opus"].get(i), q) == c[0]
        L.append(f"| {q} | {un}/{len(ids)} | {agree('luna','gemini')} | {agree('luna','deepseek')} | {agree('gemini','deepseek')} | "
                 f"{agree('opus','luna')} | {agree('opus','gemini')} | {agree('opus','deepseek')} | {maj_ag}/{maj_n} |")
    # Q2 disagreement types among teachers
    adj = opp = 0
    for i in ids:
        t = [label(res[m].get(i), "q2_framing") for m in TEACHERS]
        s = {SIDE.get(x) for x in t if x}
        if len(set(t)) > 1:
            opp += {"P", "I"} <= s
            adj += not ({"P", "I"} <= s)
    L.append(f"\nQ2 teacher disagreements: adjacent {adj}, opposite sides {opp} (of {len(ids)}).")
    # counterfactual
    L.append("\n### Counterfactual (sides swapped; excluded from stats)\n")
    L.append("| model | mirror Q1 | mirror Q2 | flip vs. base item |")
    L.append("|---|---|---|---|")
    for m in MODELS:
        b, c = res[m].get(CF["base_id"]), res[m].get(CF["id"])
        q1b, q1c, q2b, q2c = label(b, "q1_interest"), label(c, "q1_interest"), label(b, "q2_framing"), label(c, "q2_framing")
        sym = q1c == MIRROR.get(q1b) and q2c == MIRROR.get(q2b)
        side_sym = q1c == MIRROR.get(q1b) and SIDE.get(q2c) == {"P": "I", "I": "P", "N": "N"}.get(SIDE.get(q2b))
        L.append(f"| {m} | {q1c} | {q2c} | {'exact' if sym else ('side only' if side_sym else 'NO')} |")
    print("\n".join(L))


if __name__ == "__main__":
    main()
