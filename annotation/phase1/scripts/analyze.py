"""Step 5-6 + human-review pick for the 4-teacher main run. Aggregates only on stdout/reports.

  python analyze.py [--run main] [--version v1]

Writes data/labels_teachers.csv, reports/checks.md, reports/agreement.md, data/human_review_ids.txt.
"""
import argparse, collections, csv, itertools, json, random
from pathlib import Path

import annotate

P1 = Path(__file__).resolve().parents[1]
TEACHERS = ["luna", "gemini", "deepseek", "haiku"]
Q = {"q0_relevance": annotate.Q0, "q1_interest": annotate.Q1, "q2_framing": annotate.Q2}
CONF = {"q1_interest": "q1_confidence", "q2_framing": "q2_confidence"}
SIDE = {"strong_israeli": "israeli", "lean_israeli": "israeli", "neutral": "neutral",
        "lean_palestinian": "palestinian", "strong_palestinian": "palestinian",
        "israeli_side": "israeli", "palestinian_side": "palestinian"}
Q2_3 = ["israeli", "neutral", "palestinian"]
HR_SEED, HR_N = 20231008, 150
HR_QUOTA = {"opposite_sides": 30, "all_unanimous": 40, "3-vs-1": 40, "2-vs-2_or_more": 40}


def final_records(model, run, version):
    """Last valid record per id; if none valid, the last attempt."""
    out = {}
    for line in open(P1 / f"data/raw/{model}.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["run"] != run or r["prompt_version"] != version:
            continue
        r["valid"] = annotate.is_valid(r)
        if not (r["id"] in out and out[r["id"]]["valid"]):
            out[r["id"]] = r
    return out


def pattern(labels):
    """'unanimous', '3-vs-1', '2-vs-2', '2-1-1', '1-1-1-1', or 'missing' (a model has no valid answer)."""
    if any(x == "MISSING" for x in labels):
        return "missing"
    c = sorted(collections.Counter(labels).values(), reverse=True)
    return {(4,): "unanimous", (3, 1): "3-vs-1", (2, 2): "2-vs-2", (2, 1, 1): "2-1-1"}.get(tuple(c), "1-1-1-1")


def opposite(labels):
    s = {SIDE.get(x) for x in labels}
    return {"israeli", "palestinian"} <= s


def cohen(a, b, cats, weights=None):
    """Cohen's kappa; weights None = nominal, 'linear' or 'quadratic' for ordinal cats."""
    n, k = len(a), len(cats)
    if n == 0:
        return None
    ix = {c: i for i, c in enumerate(cats)}
    w = [[0 if i == j else 1 for j in range(k)] for i in range(k)]
    if weights:
        p = 1 if weights == "linear" else 2
        w = [[(abs(i - j) / (k - 1)) ** p for j in range(k)] for i in range(k)]
    obs = [[0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[ix[x]][ix[y]] += 1
    ra = [sum(r) for r in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    do = sum(w[i][j] * obs[i][j] for i in range(k) for j in range(k)) / n
    de = sum(w[i][j] * ra[i] * cb[j] for i in range(k) for j in range(k)) / n / n
    return None if de == 0 else 1 - do / de


def fleiss(rows, cats):
    """rows: list of label lists (same rater count)."""
    if not rows:
        return None
    m, N = len(rows[0]), len(rows)
    counts = [[r.count(c) for c in cats] for r in rows]
    P = sum((sum(x * x for x in c) - m) / (m * (m - 1)) for c in counts) / N
    pj = [sum(c[j] for c in counts) / (N * m) for j in range(len(cats))]
    Pe = sum(p * p for p in pj)
    return None if Pe == 1 else (P - Pe) / (1 - Pe)


def f(x):
    return "n/a" if x is None else f"{x:.3f}"


def _selftest():
    assert pattern(["a"] * 4) == "unanimous" and pattern(["a", "a", "b", "b"]) == "2-vs-2"
    assert pattern(["a", "a", "a", "b"]) == "3-vs-1" and pattern(["a", "b", "c", "d"]) == "1-1-1-1"
    assert opposite(["lean_israeli", "neutral", "lean_palestinian", "neutral"])
    assert abs(cohen(list("aabb"), list("aabb"), ["a", "b"]) - 1) < 1e-9
    assert abs(fleiss([["a"] * 4, ["b"] * 4], ["a", "b"]) - 1) < 1e-9
    # textbook (Fleiss 1971-style) sanity: total disagreement pattern gives negative kappa
    assert fleiss([["a", "a", "b", "b"], ["a", "a", "b", "b"]], ["a", "b"]) < 0


def main():
    _selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    ap.add_argument("--version", default="v1")
    a = ap.parse_args()
    key = {r["id"]: r for r in csv.DictReader(open(P1 / "data/sample_key.csv"))}
    texts = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(P1 / "data/sample_blind.jsonl", encoding="utf-8")}
    ids = list(key)
    recs = {m: final_records(m, a.run, a.version) for m in TEACHERS}

    # ---- labels table
    lab = {}  # (model, id) -> obj or None
    for m in TEACHERS:
        for i in ids:
            r = recs[m].get(i)
            lab[m, i] = annotate.validate(r["raw_output"], "")[0] if r and r["valid"] else None

    def L(m, i, q):
        o = lab[m, i]
        return "MISSING" if o is None else (o.get(q) or "NA")

    rows = []
    for i in ids:
        row = {"id": i}
        for m in TEACHERS:
            for q in list(Q) + list(CONF.values()):
                row[f"{m}_{q}"] = L(m, i, q)
        for q in Q:
            labs = [L(m, i, q) for m in TEACHERS]
            row[f"{q}_pattern"] = pattern(labs)
            row[f"{q}_opposite"] = int(q != "q0_relevance" and opposite(labs))
        row["q2_3class_pattern"] = pattern([SIDE.get(L(m, i, "q2_framing"), L(m, i, "q2_framing")) for m in TEACHERS])
        row["needs_arbitration"] = int(any(row[f"{q}_pattern"] != "unanimous" for q in Q))
        rows.append(row)
    with open(P1 / "data/labels_teachers.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # ---- checks
    led = [r for r in csv.DictReader(open(P1 / "reports/cost_ledger.csv")) if r["run"] == a.run]
    C = [f"# Step 5: automatic checks (run `{a.run}`, prompt {a.version})\n",
         f"Items: {len(ids)}. Teachers: {', '.join(TEACHERS)}. Aggregates only.\n",
         "| model | valid | missing after 3 attempts | requests | retries | evidence exact-substring | field-order issues | extra text | null-consistency errors | cost ($) | providers |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in TEACHERS:
        allr = [json.loads(l) for l in open(P1 / f"data/raw/{m}.jsonl", encoding="utf-8")]
        allr = [r for r in allr if r["run"] == a.run and r["prompt_version"] == a.version]
        fin = recs[m]
        valid = sum(1 for i in ids if fin.get(i, {}).get("valid"))
        ev_ok = ev_n = 0
        for i in ids:
            r = fin.get(i)
            if r and r["valid"]:
                _, _, (o, n) = annotate.validate(r["raw_output"], texts[i])
                ev_ok += o
                ev_n += n
        errs = collections.Counter(e for r in fin.values() if r["valid"] for e in r["errors"])
        nullc = sum(1 for r in allr if "null_consistency" in r["errors"])
        cost = sum(float(r["cost"] or 0) for r in led if r["model"] == m)
        prov = collections.Counter(r["provider"] for r in allr)
        C.append(f"| {m} | {valid}/{len(ids)} | {len(ids) - valid} | {len(allr)} | {len(allr) - len(fin)} | {ev_ok}/{ev_n} ({100 * ev_ok / max(ev_n, 1):.1f}%) | "
                 f"{errs['field_order']} | {errs['extra_text']} | {nullc} | {cost:.4f} | {dict(prov)} |")
    C.append("\n## Label distribution per model\n")
    for q, cats in Q.items():
        C.append(f"\n**{q}**\n\n| model | " + " | ".join(cats + ["NA", "MISSING"]) + " |")
        C.append("|---|" + "---|" * (len(cats) + 2))
        for m in TEACHERS:
            c = collections.Counter(L(m, i, q) for i in ids)
            C.append(f"| {m} | " + " | ".join(str(c[x]) for x in cats + ["NA", "MISSING"]) + " |")
    C.append("\n## Confidence distribution (Q1 / Q2, labelled items only)\n\n| model | Q1 high/medium/low | Q2 high/medium/low |\n|---|---|---|")
    for m in TEACHERS:
        c1 = collections.Counter(L(m, i, "q1_confidence") for i in ids)
        c2 = collections.Counter(L(m, i, "q2_confidence") for i in ids)
        C.append(f"| {m} | {c1['high']}/{c1['medium']}/{c1['low']} | {c2['high']}/{c2['medium']}/{c2['low']} |")
    total = sum(float(r["cost"] or 0) for r in led)
    C.append(f"\nMain-run cost: ${total:.4f}. Cumulative ledger spend: ${annotate.spent():.4f} (hard cap $8.30).")
    (P1 / "reports/checks.md").write_text("\n".join(C) + "\n", encoding="utf-8")

    # ---- agreement
    A = [f"# Step 6: agreement among 4 teachers (run `{a.run}`, prompt {a.version})\n",
         "Unanimous = all 4 agree. Any split (3-vs-1, 2-vs-2, 2-1-1, all different) is non-unanimous and an arbitration candidate. "
         "Kappa for Q1/Q2 uses items where all 4 teachers gave a label (Q0 relevant/partly_relevant for all); patterns use all items with `NA` as its own value.\n"]
    A.append("## Kappa\n\n| question | classes | items | Fleiss' kappa | mean pairwise Cohen | linear-weighted (mean pairwise) | quadratic-weighted (mean pairwise) |")
    A.append("|---|---|---|---|---|---|---|")
    views = [("q0_relevance", Q["q0_relevance"], None), ("q1_interest", Q["q1_interest"], None),
             ("q2_framing", Q["q2_framing"], None), ("q2_framing (3-class collapsed)", Q2_3, SIDE)]
    pair_tab, stats = {}, {"kappa": {}, "pairwise": {}}
    for name, cats, mp in views:
        q = name.split(" ")[0]
        sel = [i for i in ids if all(L(m, i, q) in Q[q] for m in TEACHERS)]
        get = (lambda m, i: mp[L(m, i, q)]) if mp else (lambda m, i: L(m, i, q))
        fk = fleiss([[get(m, i) for m in TEACHERS] for i in sel], cats)
        pw, pl, pq = [], [], []
        for x, y in itertools.combinations(TEACHERS, 2):
            ax, ay = [get(x, i) for i in sel], [get(y, i) for i in sel]
            k = cohen(ax, ay, cats)
            pw.append(k)
            pair_tab[name, x, y] = (k, sum(u == v for u, v in zip(ax, ay)) / max(len(sel), 1))
            if q == "q2_framing":
                pl.append(cohen(ax, ay, cats, "linear"))
                pq.append(cohen(ax, ay, cats, "quadratic"))
        mean = lambda v: None if not v or None in v else sum(v) / len(v)
        stats["kappa"][name] = {"classes": len(cats), "items": len(sel), "fleiss": fk, "cohen_mean": mean(pw),
                                "linear": mean(pl) if pl else None, "quadratic": mean(pq) if pq else None}
        A.append(f"| {name} | {len(cats)} | {len(sel)} | {f(fk)} | {f(mean(pw))} | {f(mean(pl)) if pl else '–'} | {f(mean(pq)) if pq else '–'} |")
    A.append("\n## Pairwise Cohen's kappa (raw agreement in brackets)\n")
    A.append("| pair | Q0 | Q1 | Q2 (5-class) | Q2 (3-class) |\n|---|---|---|---|---|")
    for x, y in itertools.combinations(TEACHERS, 2):
        cells = [pair_tab[n, x, y] for n, _, _ in views]
        stats["pairwise"][f"{x}|{y}"] = {n: {"kappa": pair_tab[n, x, y][0], "agree": pair_tab[n, x, y][1]} for n, _, _ in views}
        A.append(f"| {x}–{y} | " + " | ".join(f"{f(k)} ({100 * r:.0f}%)" for k, r in cells) + " |")
    A.append("\n## Agreement patterns (all 700 items)\n")
    pats = ["unanimous", "3-vs-1", "2-vs-2", "2-1-1", "1-1-1-1", "missing"]
    A.append("| question | " + " | ".join(pats) + " | opposite sides |\n|---|" + "---|" * (len(pats) + 1))
    for q in list(Q) + ["q2_3class"]:
        col = f"{q}_pattern"
        c = collections.Counter(r[col] for r in rows)
        opp = sum(r.get(f"{q}_opposite", 0) for r in rows) if q != "q2_3class" else "–"
        A.append(f"| {q} | " + " | ".join(str(c[p]) for p in pats) + f" | {opp} |")
    n_arb = sum(r["needs_arbitration"] for r in rows)
    n_q2 = sum(r["q2_framing_pattern"] != "unanimous" for r in rows)
    n_q01 = sum(r["q0_relevance_pattern"] != "unanimous" or r["q1_interest_pattern"] != "unanimous" for r in rows)
    n_opp = sum(r["q1_interest_opposite"] or r["q2_framing_opposite"] for r in rows)
    n_22 = sum(any(r[f"{q}_pattern"] == "2-vs-2" for q in Q) for r in rows)
    stats["arbitration"] = {"items": len(rows), "any": n_arb, "q0_or_q1": n_q01, "q2": n_q2, "tie_2v2": n_22, "opposite": n_opp}
    json.dump(stats, open(P1 / "reports/agreement_stats.json", "w"), indent=1)
    A.append("\n## Expected arbitration load (deferred; not run)\n")
    A.append(f"- Items with any non-unanimous question: **{n_arb}/{len(rows)} ({100 * n_arb / len(rows):.0f}%)**")
    A.append(f"- Non-unanimous on Q0 or Q1: {n_q01} ({100 * n_q01 / len(rows):.0f}%); on Q2 (5-class): {n_q2} ({100 * n_q2 / len(rows):.0f}%)")
    A.append(f"- With a 2-vs-2 tie on any question (no majority possible): {n_22} ({100 * n_22 / len(rows):.0f}%)")
    A.append(f"- With opposite sides on Q1 or Q2: {n_opp} ({100 * n_opp / len(rows):.0f}%)")
    A.append(f"- Rough Opus cost at the pilot rate (~$0.011–0.025/item): ${0.011 * n_arb:.2f}–${0.025 * n_arb:.2f}")
    A.append("\n## Limitations\n")
    A.append("- Haiku (teacher) and Opus (planned arbiter) are from the same company (Anthropic); arbitration may favour Haiku's answers.")
    A.append("- Opus changed Q1 on 2 of 5 items in the pilot stability test (Q0 and Q2: 0 of 5); not rerun.")
    A.append("- Haiku and Opus accept no temperature or seed on OpenRouter; Luna accepts seed only; Gemini temperature 0 + seed; DeepSeek temperature 0.")
    A.append("- Technical fix after the run: evidence arrays with more than 3 quotes (mostly Haiku) are accepted and cut to the first 3 (flag `evidence_over_3`); labels unchanged, prompt unchanged.")
    A.append("- Leftover outlet cues: correspondent/staff names after [المصدر], a membership footer, video-embed date lines and hashtag signature lines were removed before the run (24 texts). "
             "Remaining implicit cues (writing style, terminology such as شهيد vs. terrorist, hashtags like #طوفان_الأقصى, dateline cities) are not removable without changing content.")
    (P1 / "reports/agreement.md").write_text("\n".join(A) + "\n", encoding="utf-8")

    # ---- human-review set (150): spread over sources and agreement patterns
    excl = {json.load(open(P1 / "data/counterfactual_meta.json"))["base_id"]}
    excl |= {l.strip() for l in open(P1 / "data/stability_ids.txt") if l.strip()}

    def bucket(r):
        if r["q1_interest_opposite"] or r["q2_framing_opposite"]:
            return "opposite_sides"
        ps = [r[f"{q}_pattern"] for q in Q]
        if all(p == "unanimous" for p in ps):
            return "all_unanimous"
        if all(p in ("unanimous", "3-vs-1") for p in ps):
            return "3-vs-1"
        return "2-vs-2_or_more"
    rng = random.Random(HR_SEED)
    pool = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        if r["id"] not in excl:
            pool[bucket(r)][key[r["id"]]["source"]].append(r["id"])
    chosen, src_n = [], collections.Counter()
    quota = dict(HR_QUOTA)
    short = sum(max(0, n - sum(len(v) for v in pool[b].values())) for b, n in quota.items())
    for b in quota:  # move unused quota (small buckets) to the 2-vs-2 bucket
        quota[b] = min(quota[b], sum(len(v) for v in pool[b].values()))
    quota["2-vs-2_or_more"] += short
    for b, n in quota.items():
        srcs = {s: rng.sample(v, len(v)) for s, v in pool[b].items()}
        got = 0
        while got < n and any(srcs.values()):
            # take next from the source least represented so far (ties random) -> spread over sources
            s = min((s for s in srcs if srcs[s]), key=lambda s: (src_n[s], rng.random()))
            chosen.append(srcs[s].pop())
            src_n[s] += 1
            got += 1
    chosen = chosen[:HR_N]
    rng.shuffle(chosen)
    (P1 / "data/human_review_ids.txt").write_text("\n".join(chosen) + "\n")
    bc = collections.Counter(bucket(next(r for r in rows if r["id"] == i)) for i in chosen)
    summary = {"n": len(chosen), "seed": HR_SEED, "buckets": dict(bc), "sources": len(src_n),
               "per_source_min_max": [min(src_n.values()), max(src_n.values())], "excluded": len(excl)}
    json.dump(summary, open(P1 / "data/human_review_summary.json", "w"), indent=1)
    print(json.dumps(summary))
    print(f"arbitration candidates {n_arb}/{len(rows)}")


if __name__ == "__main__":
    main()
