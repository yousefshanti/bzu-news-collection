"""Build the outlet register and evidence packets from the pinned project snapshot."""

import argparse
import csv
import hashlib
import html
import json
import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
SNAPSHOT = "66a2307f5e94091d885354b17dedc601d20d4a6e"
PILOT = {"reuters", "aljazeera", "toi", "skynewsarabia"}
Q2_VALUES = {
    "strong_israeli": -2, "lean_israeli": -1, "neutral": 0,
    "lean_palestinian": 1, "strong_palestinian": 2,
}

# Short event windows share a time basis with the Phase 1 material.
EVENTS = {
    "oct7": ("2023-10-07", "2023-10-08", r"طوفان الأقصى|القسام|حماس|غلاف غزة|رشقات صاروخية|Hamas|(?:rocket|militant).{0,35}attack"),
    "jabalia_oct9": ("2023-10-09", "2023-10-10", r"جبالي[اةه]|jabali?y?ah?|jabaliya"),
    "al_ahli": ("2023-10-17", "2023-10-19", r"المعمداني|المستشفى الأهلي|al[ -]ahli|baptist hospital|(?:gaza )?hospital (?:blast|strike|explosion)"),
    "jabalia": ("2023-10-31", "2023-11-02", r"جبالي[اةه]|jabali?y?ah?|jabaliya"),
    "rafah": ("2023-11-01", "2023-11-03", r"معبر رفح|رفح.{0,30}(?:معبر|مصر|مغادرة)|rafah.{0,25}(?:crossing|border)|(?:crossing|border).{0,25}rafah"),
}
UNRELATED_OPENING = re.compile(
    r"^(?:read more|related (?:stories|articles)|advertisement|skip to|"
    r"الانتقال إلى المحتوى|تخطي إلى المحتوى|إعلان|الرئيسية »|اقرأ (?:أيضا|أيضاً|المزيد))",
    re.IGNORECASE,
)
TYPE_PRIORITY = {"news": 0, "report": 1, "unknown": 2}
NON_ARTICLE_TITLE = re.compile(
    r"^(?:بالفيديو|بالصور|شاهد[:：]|فيديو[:：]|صور[:：]|"
    r"(?:battle scene )?photos\b|photo gallery|video[:：]|live updates\b|news feed$)"
    r"|[-–]\s*(?:آراء|مقالات)\s*$",
    re.IGNORECASE,
)


def read_csv(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def url_key(url):
    parts = urlsplit(url or "")
    host = (parts.hostname or "").removeprefix("www.")
    path = unquote(parts.path).rstrip("/")
    if host == "apnews.com":
        stable_id = re.search(r"[a-f0-9]{32}$", path)
        if stable_id:
            return (host, stable_id.group(), "")
    return (host, path, parts.query)


def date_key(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        # Israel/Palestine moved from UTC+3 to UTC+2 on October 29, 2023.
        utc = dt.astimezone(timezone.utc)
        change = datetime(2023, 10, 28, 23, tzinfo=timezone.utc)
        dt = utc + timedelta(hours=3 if utc < change else 2)
    return dt.date().isoformat()


def excerpt(text):
    lines = (line.strip() for line in text.splitlines())
    body = " ".join(html.unescape(line) for line in lines if line and not UNRELATED_OPENING.match(line))
    body = " ".join(body.split())
    if len(body) <= 820:
        return body
    return body[:820].rsplit(" ", 1)[0] + " […]"


def sample_articles(db_path, phase1_key):
    phase_ids = {int(row["db_id"]) for row in phase1_key}
    phase_urls = {url_key(row["url"]) for row in phase1_key}
    ranked = defaultdict(list)
    with sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        snapshot_rows = db.execute("SELECT count(*) FROM articles").fetchone()[0]
        if snapshot_rows != 52670:
            raise ValueError(f"Unexpected snapshot size: {snapshot_rows}")
        placeholders = ",".join("?" for _ in phase_ids)
        found = db.execute(f"SELECT id, text_hash FROM articles WHERE id IN ({placeholders})", sorted(phase_ids)).fetchall()
        if len(found) != len(phase_ids):
            raise ValueError("Phase 1 article IDs do not match the corpus")
        phase_hashes = {row["text_hash"] for row in found if row["text_hash"]}
        rows = db.execute(
            """
            SELECT id, source_id, url, canonical_url, title, text, published_at,
                   content_type, agency_credit, text_hash, is_truncated
            FROM articles
            WHERE source_id != 'aa' AND word_count >= 60
              AND content_type IN ('news', 'report', 'unknown')
              AND published_at IS NOT NULL
            """
        )
        for row in rows:
            if row["id"] in phase_ids or row["text_hash"] in phase_hashes:
                continue
            if any(url_key(row[key]) in phase_urls for key in ("url", "canonical_url") if row[key]):
                continue
            day = date_key(row["published_at"])
            title = " ".join(html.unescape(row["title"] or "").split())
            body = excerpt(row["text"] or "")
            if not title or NON_ARTICLE_TITLE.search(title) or len(body.split()) < 40:
                continue
            for event, (start, end, pattern) in EVENTS.items():
                if not start <= day <= end:
                    continue
                in_title = re.search(pattern, title, flags=re.IGNORECASE)
                if not in_title and not re.search(pattern, body[:470], flags=re.IGNORECASE):
                    continue
                order = (
                    0 if in_title else 1,
                    TYPE_PRIORITY[row["content_type"]],
                    bool(row["is_truncated"]),
                    day,
                    hashlib.sha256(f"outlet-v1:{row['id']}".encode()).hexdigest(),
                )
                item = {
                    "kind": "article",
                    "event": event,
                    "date": day,
                    "title": title,
                    "url": row["url"],
                    "text": body,
                    "content_type": row["content_type"],
                    "agency_credit": row["agency_credit"] or None,
                    "corpus_text_truncated": bool(row["is_truncated"]),
                    "corpus_id": row["id"],
                    "provenance": "project corpus, opening excerpt",
                }
                ranked[row["source_id"], event].append((order, item))

    selected = defaultdict(list)
    for outlet_id, event in sorted(ranked):
        candidates = sorted(ranked[outlet_id, event], key=lambda candidate: candidate[0])
        first_unused = next(
            (item for _, item in candidates if all(old["corpus_id"] != item["corpus_id"] for old in selected[outlet_id])),
            None,
        )
        if first_unused is not None:
            selected[outlet_id].append(first_unused)
    return selected


def write_csv(path, records):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def write_phase1_reference(label_path, phase1_key, outlets):
    labels = read_csv(label_path)
    articles = {row["id"]: row["source"] for row in phase1_key}
    if len(labels) != len(articles) or {row["id"] for row in labels} != set(articles):
        raise ValueError("Phase 1 labels must match all 700 article keys")
    scores = defaultdict(list)
    rated_articles = defaultdict(int)
    for label in labels:
        outlet_id = articles[label["id"]]
        votes = [label[f"{model}_q2_framing"] for model in ("luna", "gemini", "deepseek", "haiku")]
        numeric = [Q2_VALUES[value] for value in votes if value in Q2_VALUES]
        scores[outlet_id].extend(numeric)
        rated_articles[outlet_id] += bool(numeric)
    rows = []
    for outlet in outlets:
        outlet_id = outlet["outlet_id"]
        votes = scores[outlet_id]
        rows.append({
            "outlet_id": outlet_id,
            "phase1_articles": sum(source == outlet_id for source in articles.values()),
            "phase1_articles_with_q2": rated_articles[outlet_id],
            "phase1_q2_votes": len(votes),
            "phase1_mean_q2": round(sum(votes) / len(votes), 6) if votes else "",
        })
    write_csv(ROOT / "phase1_q2_reference.csv", rows)


def build(db, phase1_key_path, label_path=None):
    registry = json.loads((ROOT / "source_registry.json").read_text(encoding="utf-8-sig"))
    research_rows = read_csv(ROOT / "outlet_research.tsv", delimiter="\t")
    research = {item["outlet_id"]: item for item in research_rows}
    refs = json.loads((ROOT / "reference_evidence.json").read_text(encoding="utf-8"))
    phase1_key = read_csv(phase1_key_path)
    articles = sample_articles(db, phase1_key)
    if len(registry) != 36 or len(research) != len(research_rows) or set(research) != {item["id"] for item in registry}:
        raise ValueError("The register and research must have the same 36 unique source IDs")
    if len(phase1_key) != 700 or len({row["db_id"] for row in phase1_key}) != 700:
        raise ValueError("Expected the 700 Phase 1 article IDs")
    phase1_sources = {row["source"] for row in phase1_key}
    phase1_url_keys = {url_key(row["url"]) for row in phase1_key}

    packets = []
    outlets = []
    for source in registry:
        outlet_id = source["id"]
        row = research[outlet_id]
        source_items = [
            {
                "kind": "organization",
                "title": "Operator, base and funding",
                "url": row["source_url"],
                "additional_url": row["other_source_url"] or None,
                "text": f"Base: {row['country_or_base']}. Operator: {row['operator_or_owner']}. "
                        f"Funding: {row['funding']} Evidence scope: {row['evidence_note']}",
            }
        ]
        source_items.extend(articles[outlet_id])
        for item in refs:
            if item.get("outlet_id") != outlet_id:
                continue
            if item["kind"] == "article":
                if url_key(item["url"]) in phase1_url_keys:
                    raise ValueError(f"Publisher supplement appears in the Phase 1 sample: {item['url']}")
                if any(existing.get("event") == item["event"] for existing in source_items):
                    continue
            source_items.append({key: value for key, value in item.items() if key != "outlet_id"})
        events = {item["event"] for item in source_items if item["kind"] == "article"}
        source_items.extend(item for item in refs if item["kind"] == "reference" and item["event"] in events)
        evidence = [{"id": f"{outlet_id}-e{index:02d}", **item} for index, item in enumerate(source_items, 1)]
        outlets.append({
            "outlet_id": outlet_id,
            "outlet": source["name"],
            "edition_language": source["language"],
            "domain": source["domain"],
            "source_group": source["category"],
            **{key: value for key, value in row.items() if key != "outlet_id"},
            "phase1_overlap": "yes" if outlet_id in phase1_sources else "no",
            "pilot": "yes" if outlet_id in PILOT else "no",
            "article_evidence_count": sum(item["kind"] == "article" for item in evidence),
            "events_sampled": "|".join(event for event in EVENTS if event in events),
        })
        packets.append({
            "outlet_id": outlet_id,
            "outlet": source["name"],
            "edition_language": source["language"],
            "domain": source["domain"],
            "period": ["2023-10-07", "2023-11-08"],
            "pilot": outlet_id in PILOT,
            "corpus_commit": SNAPSHOT,
            "evidence": evidence,
        })

    write_csv(ROOT / "outlets.csv", outlets)
    with (ROOT / "evidence.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for packet in packets:
            handle.write(json.dumps(packet, ensure_ascii=False) + "\n")
    if label_path is not None:
        write_phase1_reference(label_path, phase1_key, outlets)
    print(f"Prepared {len(outlets)} outlets and {sum(row['article_evidence_count'] for row in outlets)} article evidence items.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db", required=True, type=Path)
    cli.add_argument("--phase1-key", required=True, type=Path)
    cli.add_argument("--phase1-labels", type=Path, help="Also generate the historical Q2 handoff reference")
    options = cli.parse_args()
    build(options.db, options.phase1_key, options.phase1_labels)
