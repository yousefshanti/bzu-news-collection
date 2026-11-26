"""Build the blind Phase 1 sample: 20 items per source, scrubbed, shuffled.

Usage: python build_sample.py --db <snapshot.db> [--out <data dir>] [--seed N]
Writes sample_blind.jsonl, sample_key.csv, and sample_stats.json (counts only).
Deterministic: same DB + seed -> same output, so rerunning is safe.
"""
import argparse, collections, csv, json, random, re, string, sys
from datetime import datetime, date
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
TZ = ZoneInfo("Asia/Jerusalem")
START, END = date(2023, 10, 7), date(2023, 11, 8)
PER_SOURCE, MIN_WORDS, MAX_WORDS = 20, 60, 3000
TIERS = [("news",), ("report", "analysis"), ("unknown", "live_blog", "interview")]  # opinion/video/press_release never
SRC = "[المصدر]"
EXCLUDE = {"aa"}  # aa body text is a schema.org stub in the DB (extractor bug); dropped for Phase 1

# Names that are also ordinary words: scrubbed only in credit contexts.
AMBIG_AR = ["الأيام", "القدس", "معا", "وطن", "سما", "قدس", "صفا", "شهاب", "فلسطين اليوم",
            "الجزيرة", "العربية", "الشرق الأوسط", "مكان", "كان", "الحياة"]
EXTRA_UNAMBIG = [
    # agencies and other credits
    "رويترز", "أسوشيتد برس", "اسوشيتد برس", "أسوشييتد برس", "الأناضول", "الاناضول", "فرانس برس",
    "وكالة الصحافة الفرنسية", "أ ف ب", "أ.ف.ب", "ا ف ب", "د ب أ", "د.ب.أ", "سبوتنيك", "شينخوا", "قدس برس",
    "وكالة الأنباء الفلسطينية", "وكالة الأنباء الألمانية", "وكالة الأنباء الفرنسية", "وكالة الأنباء الأردنية", "وكالة الأنباء القطرية", "وكالة الأنباء السعودية", "وكالة أنباء الشرق الأوسط", "وكالة الأنباء الكويتية", "وكالة أنباء الإمارات", "كان 11", "كان11", "وكالة الأنباء والمعلومات الفلسطينية", "بي بي سي عربي", "بي.بي.سي", "سكاي نيوز",
    "روسيا اليوم", "آر تي", "دويتشه فيله", "دويتشه فيله", "العربية.نت", "العربية نت", "الجزيرة نت",
    "الجزيرة مباشر", "الميادين نت", "الميادين", "عرب ٤٨", "قُدس الإخبارية", "قدس الإخبارية",
    "وكالة شهاب", "وكالة صفا", "وكالة معا", "وكالة سما", "وكالة وطن", "وطن للأنباء", "معا الإخبارية",
    "شبكة فلسطين اليوم", "وكالة فلسطين اليوم", "القدس دوت كوم", "صحيفة الأيام", "جريدة الأيام",
    "آي 24 نيوز", "i24", "يديعوت أحرونوت", "يديعوت احرونوت", "إسرائيل هيوم", "اسرائيل هيوم",
    "تايمز أوف إسرائيل", "جيروزاليم بوست", "هآرتس", "هارتس", "مكان الإخبارية", "قناة مكان", "قناة كان",
    "Agence France-Presse", "AFP", "Anadolu", "Thomson Reuters", "Associated Press", "Yedioth Ahronoth",
    "Yedioth", "Kan News", "Kan 11", "BBC", "Deutsche Welle", "France 24", "Sky News", "Al Jazeera",
    "Al-Jazeera", "Al Arabiya", "Al Mayadeen", "Asharq Al-Awsat", "Ma'an", "WAFA", "Wafa", "ILH Staff",
    "ToI Staff", "TOI Staff", "Times of Israel staff", "Jerusalem Post Staff", "JPost", "Walla", "WALLA!",
]
LATIN_CASE = {"AP", "RT", "DW", "Kan", "AA", "ILH", "ToI", "TOI"}  # case-sensitive, word-bounded
MEDIUM = r"(?:وكالة|وكالات|شبكة|موقع|صحيفة|جريدة|قناة|فضائية|إذاعة|اذاعة|تلفزيون|مراسل|مراسلة|مكتب|هيئة البث(?: الإسرائيلية)?)"
LI_MEDIUM = r"(?:ل|لـ)(?:وكالة|شبكة|موقع|صحيفة|جريدة|قناة|فضائية|إذاعة|تلفزيون|مراسل|مراسلة)"
Q_OPEN, Q_CLOSE = "«\"“'‘(", "»\"”'’)"

READMORE = re.compile(r"^\s*(?:[-•*]\s*)?(?:ا|إ|أ)قرأ (?:أيضا|أيضاً|ايضا|ايضاً|كذلك|المزيد)|^\s*(?:شاهد|طالع|تابع) (?:أيضا|أيضاً|ايضا)|"
                      r"^\s*(?:مواضيع |أخبار |مقالات )?ذات صلة|^\s*(?:read more|read also|also read|more stories|related(?: articles| stories)?|more on this|recommended)\b|^\s*loading\.\.\.\s*$",
                      re.I)
FOOTER = re.compile(r"©|جميع الحقوق محفوظة|حقوق النشر|حقوق الطبع|all rights reserved|copyright|our standards:|trust principles|"
                    r"المقالة تعبر فقط عن رأي|تابعونا على|تابعوا آخر|follow us on|sign up for|subscribe to|newsletter|"
                    r"download the app|click here|اضغط هنا|انقر هنا|join our|privacy policy|سياسة الخصوصية|الانتقال إلى المحتوى الرئيسي|skip to main content",
                    re.I)
BYLINE = re.compile(r"^\s*(?:by|written by|reporting by|editing by|writing by|additional reporting by|compiled by|edited by|"
                    r"بقلم|كتب|كتبت|إعداد|اعداد|تحرير|تقرير|ترجمة|متابعة|المحرر)\b\s*[:：]?", re.I)
CONTRIB = re.compile(r"^\s*(?:reporting|editing|writing|additional reporting|compiled|edited) by\b|contributed to this report|contributed reporting|ساهم في (?:إعداد )?(?:هذا )?التقرير", re.I)
INITIALS = re.compile(r"^\s*(?:[ء-ي]{1,2}\s?\.\s?[ء-ي]{1,2}\s*[/\\،,-]?\s*){1,6}(?:\(.*\))?\s*$")
URL = re.compile(r"https?://\S+|www\.\S+|\b(?:pic\.twitter\.com|t\.co|[\w-]+\.(?:com|net|org|ps|tv|il|uk|co|tr))/\S*|\((?:واس|أ ش أ|أ.ش.أ|بترا|قنا|كونا|وام|سانا)\)|\b[\w.+-]+@[\w-]+\.[\w.]+\b|\[email\s*protected\]", re.I)
HANDLE = re.compile(r"(?<![\w.])@[A-Za-z0-9_]{2,}")
SCHEMA = re.compile(r"\{\s*\"@context\".*?\}\}\s*(?=\S|$)", re.S)
CORRESP = re.compile(r"(?:ل|و|ف)?(?:مراسلنا|مراسلتنا|مراسلونا|مراسلينا|مندوبنا)|\bour (?:correspondent|reporter)s?\b", re.I)


def words(s):
    return re.findall(r"\S+", s)


def to_day(ts):
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(TZ).date()


def load_terms(conn):
    sources = json.load(open(ROOT / "sources.json", encoding="utf-8"))
    unambig, domains = set(EXTRA_UNAMBIG), set()
    for s in sources:
        for d in [s["domain"], *s.get("alt_domains", [])]:
            domains.add(d.split("/")[0])
        for t in [s["name"], *s.get("org_aliases", [])]:
            (unambig if t not in AMBIG_AR else set()).add(t)
    unambig -= set(AMBIG_AR)
    authors = set()
    for (a,) in conn.execute("select authors from articles where authors not in ('', '[]')"):
        try:
            for n in json.loads(a):
                n = n.strip()
                if len(n.split()) >= 2 and len(n) >= 6:
                    authors.add(n)
        except Exception:
            pass
    return sources, unambig, domains, authors


def build_patterns(unambig, domains, authors):
    case_sens = sorted({t for t in unambig if t in LATIN_CASE} | LATIN_CASE, key=len, reverse=True)
    rest = sorted(unambig - LATIN_CASE, key=len, reverse=True)
    alt = "|".join(re.escape(t) for t in rest)
    p = {
        "outlet_or_agency": re.compile(rf"(?<![\w؀-ۿ])(?P<pre>(?:و|ف)?(?:لـ|ل|ب)?)(?:{alt})(?![\wء-ي])", re.I),
        "outlet_or_agency_cs": re.compile(rf"(?<![\w؀-ۿ])(?:{'|'.join(map(re.escape, case_sens))})(?![\w])"),
        "domain": re.compile(rf"(?:www\.)?(?:{'|'.join(re.escape(d) for d in sorted(domains, key=len, reverse=True))})\S*", re.I),
    }
    amb = "|".join(re.escape(t) for t in sorted(AMBIG_AR, key=len, reverse=True))
    p["outlet_ambiguous"] = re.compile(
        rf"(?:{MEDIUM}|{LI_MEDIUM})\s*[{Q_OPEN}]?\s*(?:{amb})(?:\s*(?:نت|\.نت|الإخبارية|الاخبارية|للأنباء|الإخباري|دوت كوم))?\s*[{Q_CLOSE}]?"
        rf"|[{Q_OPEN}]\s*(?:{amb})\s*[{Q_CLOSE}](?:\s*دوت كوم)?"
        rf"|(?<![؀-ۿ])(?:{amb})\s*(?:نت|\.نت|الإخبارية|الاخبارية|للأنباء|دوت كوم)(?![؀-ۿ])"
        rf"|\(\s*(?:كان|مكان)\s*\)|(?<![؀-ۿ])للجزيرة(?![؀-ۿ])|لـ\s*(?:{amb})(?![؀-ۿ])")
    p["dateline_amb"] = re.compile(rf"^([^\n]{{0,30}}?[-–—/]\s*)(?:{amb})(\s*[-–—/:])", re.M)
    if authors:
        p["author"] = re.compile("|".join(re.escape(a) for a in sorted(authors, key=len, reverse=True)))
    return p


def scrub_line_level(text, counts, own_authors):
    out, skip = [], 0
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        n = len(words(ln))
        if skip and n <= 15:
            skip -= 1
            counts["read_more"] += 1
            continue
        skip = 0
        if READMORE.search(ln):
            counts["read_more"] += 1
            skip = 3
            continue
        if FOOTER.search(ln) and n <= 30:
            counts["copyright_footer"] += 1
            continue
        if (BYLINE.search(ln) and n <= 12) or (CONTRIB.search(ln) and n <= 60):
            counts["byline"] += 1
            continue
        if ln.strip() and INITIALS.match(ln):
            counts["byline"] += 1
            continue
        if own_authors and n <= 8 and any(a and a in ln for a in own_authors):
            counts["byline"] += 1
            continue
        out.append(ln)
    return "\n".join(out)


def sub_count(pat, text, counts, key, line_mode):
    """Replace matches: drop them in datelines/credit fragments, else put [المصدر]."""
    def rep(m):
        counts[key] += 1
        pre = m.groupdict().get("pre") or ""
        s, e = m.start(), m.end()
        ls = text.rfind("\n", 0, s) + 1
        le = text.find("\n", e)
        le = len(text) if le == -1 else le
        before, after = text[ls:s], text[e:le]
        # credit in parentheses, dateline "X - NAME -", or a short credit-only line -> remove
        if re.search(r"[(\[]\s*$", before) or re.match(r"^\s*[-–—:/|]", after) or re.search(r"[-–—:/|]\s*$", before[-6:] if before else "") \
                or len(words(before + after)) <= 3:
            return pre
        return pre + SRC
    return pat.sub(rep, text)


def tidy(t):
    t = re.sub(r"\(\s*[،,/\s]*\)|\[\s*\]|«\s*»|\"\s*\"|“\s*”", "", t)
    t = re.sub(r"(?:\[المصدر\][\s،,/و-]*){2,}", SRC + " ", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"^[ \t]*[-–—:/|،,]+[ \t]*", "", t, flags=re.M)
    t = re.sub(r"[ \t]*[-–—/|]{1,2}[ \t]*[-–—/|]+[ \t]*", " - ", t)
    t = "\n".join(l.rstrip() for l in t.split("\n") if l.strip() not in {"-", ":", "–", "—", "|", "/", "،"})
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def scrub(text, pats, counts, own_authors):
    text = SCHEMA.sub("", text)
    text = scrub_line_level(text, counts, own_authors)
    n0 = len(URL.findall(text))
    text = URL.sub("", text)
    counts["url_or_email"] += n0
    n1 = len(HANDLE.findall(text))
    text = HANDLE.sub("", text)
    counts["handle"] += n1
    for key, pat in (("domain", pats["domain"]), ("author", pats.get("author")),
                     ("outlet_or_agency", pats["outlet_or_agency"]), ("outlet_or_agency", pats["outlet_or_agency_cs"]),
                     ("outlet_ambiguous", pats["outlet_ambiguous"])):
        if pat is not None:
            text = sub_count(pat, text, counts, key, True)
    text = pats["dateline_amb"].sub(lambda m: (counts.__setitem__("outlet_ambiguous", counts["outlet_ambiguous"] + 1) or m.group(1) + m.group(2)), text)
    text = CORRESP.sub(lambda m: (counts.__setitem__("correspondent", counts["correspondent"] + 1) or SRC), text)
    return tidy(residual_cues(tidy(text), counts))


SIGNED_NAME = re.compile(r"((?:مراسل|مراسلة|مدير|مديرة|محرر|محررة)\s*#?\[المصدر\](?:\s*أونلاين)?)((?:\s+[^\s#،,.:؛\n\"«»()]+){1,3})")
NAME_STOP = {"في", "من", "أن", "إن", "ان", "عن", "إلى", "الى", "على", "بأن", "قال", "أفاد", "حول", "خلال", "بعد", "مع"}
EN_DATE_LINE = re.compile(r"^[^\n]{0,40}\[المصدر\]\s+(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}\s*$", re.M)
MEMBERSHIP = re.compile(r"^[^\n]*(?:relying on|rely on) \[المصدر\][\s\S]*", re.M)


def residual_cues(text, counts):
    """Cues left next to [المصدر]: membership footers, video-embed date lines, hashtag signature lines, staff names."""
    text, n = MEMBERSHIP.subn("", text)
    counts["membership_footer"] += n
    text, n = EN_DATE_LINE.subn("", text)
    counts["embed_date_line"] += n
    lines = []
    for ln in text.split("\n"):
        if "[المصدر]" in ln and "#" in ln and len(words(ln)) <= 15:
            counts["signature_line"] += 1
            continue
        lines.append(ln)

    def name(m):
        toks = m.group(2).split()
        k = 0
        while k < len(toks) and toks[k] not in NAME_STOP:
            k += 1
        if k == 0:
            return m.group(0)
        counts["staff_name"] += 1
        return m.group(1) + (" " + " ".join(toks[k:]) if toks[k:] else "")
    return SIGNED_NAME.sub(name, "\n".join(lines))


def leak_hits(text, pats):
    hits = collections.Counter()
    for key in ("domain", "author", "outlet_or_agency", "outlet_or_agency_cs", "outlet_ambiguous", "dateline_amb"):
        if key in pats:
            for m in pats[key].finditer(text):
                hits[(key, m.group(0))] += 1
    for m in URL.finditer(text):
        hits[("url", m.group(0))] += 1
    for m in HANDLE.finditer(text):
        hits[("handle", m.group(0))] += 1
    hits[("copyright_sign", "©")] += text.count("©")
    for m in CORRESP.finditer(text):
        hits[("correspondent", m.group(0))] += 1
    return hits


def rand_id(rng, used):
    while True:
        i = "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        if i not in used and not i.isdigit():
            used.add(i)
            return i


def pick(pool, k, rng):
    """Spread across days: round-robin over days in random order, random item within day."""
    by_day = collections.defaultdict(list)
    for r in pool:
        by_day[r["day"]].append(r)
    for v in by_day.values():
        rng.shuffle(v)
    days = sorted(by_day)
    rng.shuffle(days)
    out = []
    while len(out) < k and any(by_day.values()):
        for d in days:
            if by_day[d] and len(out) < k:
                out.append(by_day[d].pop())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default=str(ROOT / "annotation/phase1/data"))
    ap.add_argument("--seed", type=int, default=20231007)
    a = ap.parse_args()
    import sqlite3
    conn = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    sources, unambig, domains, authors = load_terms(conn)
    pats = build_patterns(unambig, domains, authors)
    rng = random.Random(a.seed)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    counts, stats, items = collections.Counter(), {}, []
    for s in sources:
        sid = s["id"]
        if sid in EXCLUDE:
            stats[sid] = {"excluded": "no body text (extractor bug)"}
            continue
        rows = conn.execute("select id, url, title, text, published_at, content_type, authors from articles "
                            "where source_id=? order by id", (sid,)).fetchall()
        by_tier, st = [[] for _ in TIERS], collections.Counter()
        for rid, url, title, body, ts, ctype, auth in rows:
            day = to_day(ts or "")
            if not day or not (START <= day <= END):
                st["out_of_window"] += 1
                continue
            if re.search(r"-\s*(?:آراء|مقالات)\s*$", title or ""):
                st["excluded_opinion_title"] += 1
                continue
            tier = next((i for i, t in enumerate(TIERS) if (ctype or "unknown") in t), None)
            if tier is None:
                st[f"excluded_{ctype}"] += 1
                continue
            by_tier[tier].append(dict(rid=rid, url=url, title=title or "", body=body or "", day=day,
                                      ctype=ctype or "unknown", auth=auth))
        chosen = []
        for tier, pool in enumerate(by_tier):
            # scrub lazily: pick, then drop short ones and refill from the same pool
            remaining = sorted(pool, key=lambda r: r["rid"])
            while len(chosen) < PER_SOURCE and remaining:
                batch = pick(remaining, PER_SOURCE - len(chosen), rng)
                ids = {r["rid"] for r in batch}
                remaining = [r for r in remaining if r["rid"] not in ids]
                for r in batch:
                    c = collections.Counter()
                    try:
                        own = [x for x in json.loads(r["auth"] or "[]") if x]
                    except Exception:
                        own = []
                    t = scrub(r["title"], pats, c, own)
                    b = scrub(r["body"], pats, c, own)
                    if len(words(b)) < MIN_WORDS:
                        st["short_after_scrub"] += 1
                        continue
                    r.update(title_s=t, body_s=b, edits=c, tier=tier)
                    chosen.append(r)
        st["chosen"] = len(chosen)
        st["eligible_by_tier"] = [len(p) for p in by_tier]
        st["chosen_by_tier"] = [sum(1 for r in chosen if r["tier"] == i) for i in range(len(TIERS))]
        st["days_covered"] = len({r["day"] for r in chosen})
        stats[sid] = dict(st)
        for r in chosen:
            counts.update(r["edits"])
            items.append(dict(source=sid, **r))
    used = set()
    for it in items:
        it["id"] = rand_id(rng, used)
        bw = words(it["body_s"])
        it["truncated"] = len(bw) > MAX_WORDS
        if it["truncated"]:
            cut = [m.end() for m in re.finditer(r"\S+", it["body_s"])][MAX_WORDS - 1]
            it["body_s"] = it["body_s"][:cut]
        it["text"] = (it["title_s"] + "\n\n" + it["body_s"]).strip()
        it["word_count"] = len(words(it["body_s"]))
    rng.shuffle(items)
    # leak check on final texts
    leaks = collections.Counter()
    leak_detail = []
    for it in items:
        h = leak_hits(it["text"], pats)
        for (k, v), n in h.items():
            leaks[k] += n
            leak_detail.append((it["id"], k, v, n))
    with open(out / "sample_blind.jsonl", "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps({"id": it["id"], "text": it["text"]}, ensure_ascii=False) + "\n")
    with open(out / "sample_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "source", "url", "date", "type", "word_count", "truncated", "db_id"])
        for it in items:
            w.writerow([it["id"], it["source"], it["url"], it["day"].isoformat(), it["ctype"],
                        it["word_count"], int(it["truncated"]), it["rid"]])
    json.dump({"seed": a.seed, "db": str(a.db), "n_items": len(items), "edits": dict(counts),
               "leaks": dict(leaks), "per_source": stats, "truncated": sum(i["truncated"] for i in items)},
              open(out / "sample_stats.json", "w"), ensure_ascii=False, indent=1, default=str)
    # leak detail stays local (key-side file, never sent to models)
    with open(out / "leak_check_detail.tsv", "w", encoding="utf-8") as f:
        for row in leak_detail:
            f.write("\t".join(map(str, row)) + "\n")
    print(f"items={len(items)} edits={dict(counts)} leaks={dict(leaks)} truncated={sum(i['truncated'] for i in items)}")
    short = {k: v.get("chosen", 0) for k, v in stats.items() if v.get("chosen", 0) < PER_SOURCE}
    print("sources under 20:", short or "none")


if __name__ == "__main__":
    sys.exit(main())
