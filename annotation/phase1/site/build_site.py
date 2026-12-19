"""Build the static site into site/dist from exported JSON. No API calls from the pages.

  python site/build_site.py [--run main]

Display part: index.html (report + charts), items.html (list + filters), item.html?id=..., summary.html.
Labeling part: label/index.html (blind 150 + arbitration of split items), its own data file, no links to Display.
Only files written here are deployed (never .env, api.txt, raw API files or the snapshot DB).
"""
import argparse, collections, csv, html, json, re, shutil, sys
from pathlib import Path

P1 = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P1 / "scripts"))
import annotate, analyze  # noqa: E402

SITE = P1 / "site"
DIST = SITE / "dist"
REPORTS = ["sample.md", "snapshot.md", "models.md", "pilot.md", "checks.md", "agreement.md"]
SECRET = re.compile(r"sk-or-[A-Za-z0-9-]{8,}")


def md(text):
    """Tiny markdown -> HTML (headings, tables, lists, paragraphs, bold, code)."""
    def inline(s):
        s = html.escape(s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre>" + html.escape("\n".join(lines[i + 1:j])) + "</pre>")
            i = j + 1
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        if m:
            n = min(len(m.group(1)) + 1, 5)
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[\s|:-]+\|?$", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            t = "<div class=tw><table>" + "".join(
                "<tr>" + "".join(f"<{'th' if k == 0 else 'td'}>{inline(c)}</{'th' if k == 0 else 'td'}>" for c in r) + "</tr>"
                for k, r in enumerate(rows)) + "</table></div>"
            out.append(t)
            continue
        elif re.match(r"^\s*[-*] ", ln):
            items = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                items.append("<li>" + inline(re.sub(r"^\s*[-*] ", "", lines[i])) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif ln.strip():
            out.append(f"<p>{inline(ln)}</p>")
        i += 1
    return "\n".join(out)


def export_outlet_inputs(source_dir, data_dir):
    registry_path = source_dir / "outlets.csv"
    evidence_path = source_dir / "evidence.jsonl"
    if not (registry_path.is_file() and evidence_path.is_file()):
        return

    with registry_path.open(encoding="utf-8-sig", newline="") as handle:
        outlets = list(csv.DictReader(handle))
    with evidence_path.open(encoding="utf-8") as handle:
        packets = {packet["outlet_id"]: packet["evidence"] for packet in map(json.loads, handle)}
    if {outlet["outlet_id"] for outlet in outlets} != packets.keys():
        raise ValueError("Outlet register and evidence packets have different outlet IDs.")

    fields = ("outlet_id", "outlet", "edition_language", "country_or_base",
              "operator_or_owner", "funding", "evidence_note")
    evidence_fields = ("id", "kind", "event", "date", "title", "url",
                       "additional_url", "text", "agency_credit", "provenance")
    rows = [
        {**{field: outlet[field] for field in fields},
         "evidence": [{field: item[field] for field in evidence_fields if field in item}
                      for item in packets[outlet["outlet_id"]]]}
        for outlet in outlets
    ]
    (data_dir / "person2_inputs.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="main")
    ap.add_argument("--public", action="store_true", help="build only the blind labeling page into public_label/dist")
    a = ap.parse_args()
    key = {r["id"]: r for r in csv.DictReader(open(P1 / "data/sample_key.csv"))}
    texts = {json.loads(l)["id"]: json.loads(l)["text"] for l in open(P1 / "data/sample_blind.jsonl", encoding="utf-8")}
    lab = {r["id"]: r for r in csv.DictReader(open(P1 / "data/labels_teachers.csv", encoding="utf-8"))}
    recs = {m: analyze.final_records(m, a.run, "v1") for m in analyze.TEACHERS}
    human = [l.strip() for l in open(P1 / "data/human_review_ids.txt") if l.strip()]
    hset = set(human)
    if a.public:
        write_models(human, lab)
        return build_public(human, texts)

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "data").mkdir(parents=True)
    (DIST / "label").mkdir()

    person2_dir = P1.parents[1] / "person2"
    export_outlet_inputs(person2_dir, DIST / "data")
    outlet_scores_path = person2_dir / "outlet_scores.csv"
    if outlet_scores_path.is_file():
        columns = (
            "outlet", "valid_responses", "leaning_score",
            "leaning_agreement_pct", "leaning_rated_models", "leaning_review",
            "credibility_score", "credibility_agreement_pct",
            "credibility_rated_models", "credibility_review",
        )
        with outlet_scores_path.open(encoding="utf-8-sig", newline="") as f:
            rows = [{column: row[column] for column in columns} for row in csv.DictReader(f)]
        (DIST / "data" / "person2_results.json").write_text(
            json.dumps(rows, ensure_ascii=False), encoding="utf-8"
        )

    # ---- Display data
    items = []
    for i, k in key.items():
        L = lab[i]
        models = {}
        for m in analyze.TEACHERS:
            r = recs[m].get(i)
            o = annotate.validate(r["raw_output"], "")[0] if r and r["valid"] else None
            models[m] = o or {"missing": True}
        items.append({"id": i, "source": k["source"], "date": k["date"], "url": k["url"], "type": k["type"],
                      "words": int(k["word_count"]), "human_review": i in hset,
                      "pattern": {q: L[f"{q}_pattern"] for q in analyze.Q} | {"q2_3class": L["q2_3class_pattern"]},
                      "opposite": {q: int(L[f"{q}_opposite"]) for q in analyze.Q},
                      "models": models})
    json.dump(items, open(DIST / "data/items.json", "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({i: texts[i] for i in key}, open(DIST / "data/texts.json", "w", encoding="utf-8"), ensure_ascii=False)
    reports = {r: md(SECRET.sub("sk-or-...", (P1 / "reports" / r).read_text(encoding="utf-8"))) for r in REPORTS}
    led = list(csv.DictReader(open(P1 / "reports/cost_ledger.csv")))
    cost = collections.defaultdict(float)
    for r in led:
        cost[f"{r['model']}|{r['run']}"] += float(r["cost"] or 0)
    shutil.copy(P1 / "prompt_v1.txt", DIST / "prompt_v1_en.txt")
    led_main = [r for r in led if r["run"] == a.run]
    ok = lambda r: str(r["valid"]) == "True"
    usage = {m: {"requests": sum(r["model"] == m for r in led_main), "valid_requests": sum(r["model"] == m and ok(r) for r in led_main),
                 "prompt_tokens": sum(int(r["prompt_tokens"] or 0) for r in led_main if r["model"] == m),
                 "completion_tokens": sum(int(r["completion_tokens"] or 0) for r in led_main if r["model"] == m)} for m in analyze.TEACHERS}
    json.dump({"reports": reports, "cost": cost, "stats": json.load(open(P1 / "reports/agreement_stats.json")), "usage": usage,
               "spent": annotate.spent(), "cap": annotate.HARD_SPEND, "teachers": analyze.TEACHERS,
               "labels": {q: v for q, v in analyze.Q.items()}},
              open(DIST / "data/report.json", "w", encoding="utf-8"), ensure_ascii=False)

    # ---- Labeling data (separate file: text only for the 150; text + proposed labels without model names for splits)
    arb = []
    for it in items:
        if it["human_review"] or it["id"] not in texts:
            continue
        split = {q: sorted({m.get(q) or "NA" for m in it["models"].values() if not m.get("missing")})
                 for q in analyze.Q if it["pattern"][q] != "unanimous"}
        if split:
            prio = 0 if any(it["opposite"].values()) else (1 if "2-vs-2" in it["pattern"].values() else 2)
            arb.append({"id": it["id"], "text": texts[it["id"]], "proposed": split, "prio": prio})
    arb.sort(key=lambda x: (x["prio"], x["id"]))
    sys_p, user_t = annotate.load_prompt("v1")
    guide = user_t.split("{article_text}")[0].strip()
    json.dump({"blind": [{"id": i, "text": texts[i]} for i in human], "arbitration": arb, "guide": guide,
               "labels": {q: v for q, v in analyze.Q.items()}, "conf": annotate.CONF},
              open(DIST / "label/data.json", "w", encoding="utf-8"), ensure_ascii=False)

    for f in SITE.glob("src/**/*"):
        if f.is_file():
            dst = DIST / f.relative_to(SITE / "src")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, dst)

    # safety: nothing secret in the built files
    for f in DIST.rglob("*"):
        if f.is_file() and SECRET.search(f.read_text(encoding="utf-8", errors="ignore")):
            sys.exit(f"secret-like string in {f}")
    print(f"built {sum(1 for f in DIST.rglob('*') if f.is_file())} files; items {len(items)}; blind {len(human)}; arbitration {len(arb)}")


PUB = P1 / "public_label"
PUBLIC_FILES = ["i18n.js", "login.css", "login.js", "prompt_v1_ar.txt", "robots.txt"]


def write_models(human, lab):
    """Model answers for the expert page. Read only by the API after an ID login; never written to dist."""
    short = {"q0": "q0_relevance", "q1": "q1_interest", "q2": "q2_framing"}
    clean = lambda v: "" if v in ("NA", "MISSING") else v
    json.dump({i: {m: {s: clean(lab[i][f"{m}_{q}"]) for s, q in short.items()} for m in analyze.TEACHERS} for i in human},
              open(PUB / "api/_models.json", "w", encoding="utf-8"), indent=1)


def build_public(human, texts):
    """Public labeling site: the blind 150 texts and guidelines only. No model labels, no arbitration, no Display pages."""
    dist = PUB / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)
    for f in PUBLIC_FILES:
        shutil.copy(SITE / "src" / f, dist / f)
    for f in (PUB / "src").iterdir():
        shutil.copy(f, dist / f.name)
    guide = annotate.load_prompt("v1")[1].split("{article_text}")[0].strip()
    labels = {q: v for q, v in analyze.Q.items()}
    json.dump({"blind": [{"id": i, "text": texts[i]} for i in human], "guide": guide, "labels": labels, "conf": annotate.CONF},
              open(dist / "data.json", "w", encoding="utf-8"), ensure_ascii=False)
    # the submit function validates against this (committed; rebuilt here so it never drifts)
    json.dump({"ids": human, "labels": labels, "conf": annotate.CONF},
              open(PUB / "api/_allowed.json", "w", encoding="utf-8"), indent=1)
    for f in dist.rglob("*"):
        if f.is_file() and SECRET.search(f.read_text(encoding="utf-8", errors="ignore")):
            sys.exit(f"secret-like string in {f}")
    print(f"public: built {sum(1 for f in dist.rglob('*') if f.is_file())} files; blind {len(human)}")


if __name__ == "__main__":
    main()
