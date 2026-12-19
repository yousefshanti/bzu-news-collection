# PLAN — Arabic news collection (BZU graduation project)

## Phase 1 annotation run (spec: `claude_code_annotation_run.md`; work in `annotation/phase1/`)
Status 2026-11-22 ~19:15: **4-teacher main run, checks, agreement and human-review set done. STOP. Opus arbitration and the theme task are DEFERRED until the user has analyzed the teachers' results.** Spent $2.93 total (ledger); credit about $6.06. Site live: https://bzu-phase1.vercel.app (Display) and https://bzu-phase1.vercel.app/label/ (Labeling). English/Arabic toggle on every page (`site/src/i18n.js`; `?lang=ar`); CSV keeps English label codes. Pages: dashboard.html (KPIs, kappa, heatmap), prompt.html (prompt v1 English + Arabic reference translation `site/src/prompt_v1_ar.txt`, never sent to models), improved item page (comparison table, evidence highlighting, arrow-key nav). Stats for the dashboard: `reports/agreement_stats.json` (written by analyze.py).
- Key: `OPENROUTER_API_KEY` in `.env` (from `api.txt`, which is now git-ignored). Never print it.
- Step 0: models verified → `reports/models.md`; prompts `prompt_v1.txt`, `theme_prompt_v1.txt` (verbatim). Reasoning settings → `reports/reasoning_probe.json`.
- Step 1: snapshot of the laptop DB (user decision) → `snapshots/v2_sample_source_20261122.db`, `reports/snapshot.md`.
- Step 2: `scripts/build_sample.py` (seed 20231007) → `data/sample_blind.jsonl` (700), `data/sample_key.csv` (+ `pilot` column), `reports/sample.md`. Self-check `scripts/test_build_sample.py`.
  - **aa dropped**: all aa rows hold a schema.org JSON stub, not article text (the GitHub export too). **Must fix before training:** the aa extractor fails on the raw HTML, and the laptop has raw HTML for only 196 aa items (the tablet may have the rest).
  - alhaya/alayyam: content type unknown for every row; random day-spread pick from all items; alayyam "- آراء" titles excluded as opinion.
- Step 3: pilot = 20 items (`data/pilot_ids.txt`) + counterfactual `ZQ8CFX` (`data/counterfactual_meta.json`, base MQH0PI; exclude both from human review and stats). Runner `scripts/annotate.py` (resumable; raw → `data/raw/<model>.jsonl`). Final pilot run tag `pilot_b`; stability runs `stab1`, `stab2`. Report → `reports/pilot.md` (`scripts/pilot_report.py`).
  - Technical fixes (prompt unchanged): anyOf schema for Opus, Baidu excluded for DeepSeek (alphabetical keys), first-JSON-object parser, cacheable prefix block.
- Plan change (user, 2026-11-22): no A/B/C; Claude Haiku 5.5 added as a 4th teacher with full vote (`anthropic/claude-haiku-5.5`, $0.10/$0.50, no temperature/seed, reasoning effort none). Unanimous = all 4 agree; any split (incl. 2-vs-2) = arbitration candidate.
- Leftover cues fixed before the run (`residual_cues` in build_sample.py): staff names after [المصدر] (11), ToI membership footer (7), video-embed date lines (19), hashtag signature lines (8); 24 texts changed, same 700 IDs.
- Step 4: Haiku on pilot (`pilot_b`, 21/21 valid); main run tag `main`, 4 teachers × 700. Valid: Luna 700, Gemini 700, DeepSeek 700, Haiku 699. Technical fix after run: >3 evidence quotes accepted and cut to 3 (`evidence_over_3`).
- Steps 5–6: `scripts/analyze.py` → `data/labels_teachers.csv`, `reports/checks.md`, `reports/agreement.md`. Fleiss κ: Q0 0.51, Q1 0.73, Q2 0.55 (5-class) / 0.66 (3-class). Arbitration candidates 484/700 (69%).
- Step 10 (partial): human-review set 150 (`data/human_review_ids.txt`, seed 20231008; 30 opposite-sides / 40 unanimous / 40 3-vs-1 / 40 2-vs-2-or-more; 35 sources; MQH0PI + 5 stability items excluded). Never show their labels/texts in chat.
- Site: `site/build_site.py` → `site/dist` (Display: index/items/item/summary; Labeling: `label/`, localStorage + CSV export; noindex meta + robots.txt + X-Robots-Tag).

### Site deploy (Git-connected since 2026-11-28)
- **Deploy = push to `main`** of `github.com/yousefshanti/bzu-news-collection`. Vercel project `bzu-phase1` (team `sakan-s-projects2`) builds it in ~15 s; production at https://bzu-phase1.vercel.app. Pushes to other branches make preview deployments (also public URLs). No Vercel account needed to deploy; GitHub write access is enough.
- Vercel settings: Root Directory `annotation/phase1/site` (set in the dashboard/API, not in a file). Build command, output dir (`dist`), empty install command and the X-Robots-Tag header live in `annotation/phase1/site/vercel.json`. Keep `vercel.json` there: Vercel reads it from the root directory, so a copy in `src/` or `dist/` does nothing.
- Before pushing, build locally: `python3 annotation/phase1/site/build_site.py` must end with `built 18 files; items 700; blind 150; arbitration 374` (counts change only if the data changes on purpose). A failed build on Vercel leaves the old site live; check with `vercel ls bzu-phase1`.
- Build inputs must be committed, or the Vercel build fails: `data/sample_key.csv`, `data/sample_blind.jsonl`, `data/labels_teachers.csv`, `data/human_review_ids.txt`, `data/raw/*.jsonl` (un-ignored in `.gitignore` for this; no keys inside), `reports/*.md`, `reports/cost_ledger.csv`, `reports/agreement_stats.json`, `prompt_v1.txt`, `scripts/annotate.py`, `scripts/analyze.py`. After a new annotation run, commit the new raw/report files with the code change.
- Build uses the Python standard library only (no install step). Do not add third-party imports to `build_site.py`, `annotate.py` or `analyze.py` without adding a `requirements.txt` and an install command.
- `site/dist/` is git-ignored: never commit it. Never `vercel deploy` from the repo root (uploads the whole ~650 MB repo), and manual CLI deploys are overwritten by the next push anyway.
- `vercel link` writes `.env.local` with a `VERCEL_OIDC_TOKEN` and edits `.gitignore`: delete the file and revert the edit; the static site needs no env vars.
- Labeling page keeps work only in each labeler's browser (localStorage key `bzu_phase1_labels_v1`, answers keyed by item id). Redeploys keep it. Changing that key hides all saved progress, and items removed from `human_review_ids.txt` keep stale answers in the store, so labelers export the CSV before such a change. Clearing browser data loses unexported labels.
- Public labeling site: https://bzu-label.vercel.app — Vercel project `bzu-label` (root `annotation/phase1/public_label`, build `python3 ../site/build_site.py --public`, Git-connected: push to main deploys). Own page `public_label/src/index.html`: Arabic by default (`?lang=en` for English), one article at a time, Q1/Q2 shown only when Q0 is relevant/partly_relevant, confidence optional; no name, note, item ids or CSV export. Fonts: IBM Plex Sans Arabic (UI) + Noto Naskh Arabic (article text) from Google Fonts (labelers' browsers contact Google; self-host if that matters). Phone layout at <=600px: no inner article scroll, 2-column Q0 grid, Q1/Q2 stacked, full-width footer buttons, 46px targets, safe-area padding. Article order: each browser shuffles the 150 once (Fisher–Yates, kept in localStorage `bzu_public_labels_v1` with answers and the random labeler id); header shows answered count. Partial work is fine: each article is sent on "Save and next"; unsaved/unsent ones retry on the next save or page load. Blind 150 texts + guidelines only; no model labels, no arbitration, no Display pages. Each saved answer is POSTed to `api/submit.js` (validated against `api/_allowed.json`, rebuilt by the build) and stored in private Blob store `bzu-labels` as `submissions/<labeler_id>/<item_id>.json` (re-save overwrites). Pull all answers: `cd annotation/phase1/public_label && vercel env pull .env.local && node --env-file=.env.local export.mjs` -> `labels_public.csv`. Tests: `npm test` there. No rate limit or login: anyone with the link can submit; screen junk by labeler_id at analysis time.
- Expert review page: https://bzu-label.vercel.app/expert.html (`public_label/src/expert.html`). Shows each article that has at least one human answer (143 on 2026-12-19) with the 3 questions; every option carries "human ×n" / "model ×n" badges (4 teachers), and the expert picks the most accurate label, or another label if nobody was right. Progress lives on the server; each expert has a fixed random article order.
  - Decisions: separate page, because showing model answers on the public form would contaminate the blind labels; picking a label (not "human" or "model") gives an expert label and also shows who was right. Model names are not shown. Known bias: experts see which answers are human.
  - API `public_label/api/expert.js`; model answers in `api/_models.json` (rebuilt by the public build, never in `dist`). Verdicts in Blob store `bzu-labels`: `expert_reviews/<account id>/<item_id>.json`, including the human answers as they were at that moment.
- **Accounts and admin page: live since 2026-12-19.** The rest of the dashboard is open to anyone with the link (user decision; a full lock was live for about an hour and then removed). Email + password and Google; anyone can sign up and is an `expert` at once (expert page; user decision, no approval step); an admin can make someone `admin` (expert page + admin page) or `blocked` (no access, reviews left out of the results).
  - `accounts/` = small Node service (Better Auth 1.7, SQLite file) for the user's own server, listening on 127.0.0.1 only and published with Tailscale Funnel. Both Vercel sites forward `/api/auth/*` and `/api/accounts/*` to it (`api/accounts.js`, `api/_accounts.js`) with a shared key; without the key it answers 403. If the server is off, nobody can sign in; the public form and the dashboard keep working and saved verdicts are safe.
  - Why not others: Clerk production needs an owned domain (we use vercel.app); Neon was the alternative, the user chose the own server.
  - No email is sent: addresses of password accounts are unverified (check who it is before making someone admin) and password resets are links an admin creates. Google and password accounts with the same email are never joined automatically.
  - `site/src/admin.html` has its own sign-in (it shows emails and can block accounts), and `api/reviews.js` + `/api/accounts/*` check the admin role on the server: accounts, progress per expert, agreement of humans and each model with the experts, `labels_expert.csv` download. Files `_accounts.js`, `_blob.js`, `accounts.js` are copies in both `api/` folders (a test checks they are equal).
  - Env. Service `.env`: `ACCOUNTS_KEY`, `BETTER_AUTH_SECRET`, `SITES=bzu-label.vercel.app,bzu-phase1.vercel.app`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` (Google button is hidden without them). Both Vercel projects: `ACCOUNTS_URL`, `ACCOUNTS_KEY`.
  - Google redirect URIs: `https://bzu-label.vercel.app/api/auth/callback/google` and `https://bzu-phase1.vercel.app/api/auth/callback/google`.
  - First admin: sign up, then on the server `node --env-file=.env make-admin.js <email>`.
  - Tests: `npm test` in `accounts/`, `public_label/` (after the public build) and `site/`.
  - On the server: `~/projects/bzu-accounts`, user services `bzu-accounts` and `bzu-accounts-backup.timer` (daily copy in `backups/`, 14 kept; verdicts are tied to account ids, so do not lose the database). Update: rsync `accounts/` there (never `.env`, `*.sqlite*`), then `systemctl --user restart bzu-accounts`. Logs: `journalctl --user -u bzu-accounts`. Public address off: `sudo tailscale funnel --https=443 off`. If `npm ci` fails with EAI_AGAIN, the server's `nextdns` service is stopped: start it.
  - Status 2026-12-19 evening: first admin exists (the user); real sign-up works live. Checked on the live store: **0 expert reviews saved so far**, so saving a review on the live site is still unconfirmed.
  - Next: (1) submit one review on the live expert page and see it on the admin page; (2) ask the supervisor whether experts should see which answers are human and which are from a model, before they start; (3) send the experts the expert page link; (4) optional: Google client (redirect URIs above, secrets go in the server's `.env`); (5) decide whether the test review stays in the results.
  - The GitHub repo is public, like the dashboard: model answers, labels and texts can be read by anyone.
- Form answers page: https://bzu-phase1.vercel.app/answers.html (nav "Form answers"). Reads the public-form answers live from `/api/answers` (`site/api/answers.js`, `@vercel/blob` list+get, no cache), shows counts, Q0/Q1/Q2 distributions, per-article majority, per-labeler counts and every answer, plus a "Download CSV" button (same columns as `export.mjs`, built in the browser). Clicking a row in "Per article" or "All answers" opens `item.html?id=<id>&from=answers&lab=<labeler>`: the normal item page plus a "Human answers (form)" table on top (clicked labeler highlighted), back link to the answers page; Previous/Next (and arrow keys) step through the answered articles only, newest answer first (same order as "All answers"), with an "n / total" counter. Without `from=answers` the item page is unchanged and does not call the API. Needs `BLOB_READ_WRITE_TOKEN` of store `bzu-labels` in project `bzu-phase1` env; `site/package.json` + `installCommand: npm install` exist only for this function. Anyone with the bzu-phase1 link can read all answers.
- Randomness check (2026-11-28, live shuffle code, 300k runs): every article equally likely in every position (chi2 22302 vs 22201 expected, z=0.48); two labelers' first 10 overlap 0.68 (chance 0.67). Coverage sim: 30 people x 10 each -> 18 articles get 0 answers (fixed order: 140); 50 x 20 -> all covered, 2–11 each; 100 x 15 -> all covered, 3–21 each. If every article needs a minimum count, add server-side least-answered assignment (not built).
- Anyone with write access changes the live site with no review. Use the git CLI, not GitHub's "Add files via upload": the web upload ignores `.gitignore` (commit `25e7f41` added `person2/__pycache__/*.pyc` and `person2/Wallpaper Engine.url`). Optional: branch protection on `main` so edits go through pull requests.
- DEFERRED: Step 7 Opus arbitration, Step 8 theme task, Step 9 final report, `human_agreement.py`. Next: user analyzes teacher results → decides arbitration.

## Goal
Collect all coverage published 2023-10-07 .. 2023-11-08 (Asia/Jerusalem) on Palestine/Israel from 36 outlets (Palestinian, Arab, international, Israeli) into `articles.db`: full text, dates, authors, agency credits and content type. This step is collection only; there is no translation or classification yet. Spec: `برومبت_سكربت_السحب.md`.

## Current status (updated 2026-11-11 laptop time)
- **2026-11-11 12:52 (tablet clock): the tablet run FINISHED.** `tablet_runner.log` ends `DONE` 06:46. Phase 1 ended 01:40, then reuters+ap, then the report. The tablet did not reboot (uptime 12 days); only Termux `sshd` had died, and the user restarted it. **Tablet DB: 52,670 articles.** The merge to the laptop has NOT been done yet.
  - articles (candidates): ynet 830 (959 URLs, 126 dup_url), toi 1,416 (5,106 URLs; 3,066 sampled out, 285 Wayback 403s), bbcarabic 382 (2,121 URLs; 836 out of range, 839 dup_url), skynewsarabia 1,521 (28k URLs; 23k sampled out), alqudsalarabi 811, alaraby 55, israelhayom 134 (87 Wayback 200s that failed extraction, 241 no_date), i24ar 129 (132 JS shells), dw 304, alarabiya 588 (985 Wayback 404s), reuters 366, ap 107, alayyam 155.
  - toi and bbcarabic discovery both worked (archived sitemaps + GDELT; bbcarabic CDX 94 ok / 8 failed).
  - **CDX holes** (failed after 4 tries + never tried): alaraby 13+153, reuters 15+41, toi 10+24, ynet 10+24, alqudsalarabi 10+24, dw 10+24, i24ar 11+20, bbcarabic 8+0. Fully ok: skynewsarabia, israelhayom, alayyam. "Never tried" rows exist because a pass stops after 5 failures in a row, and all 6 passes ran out on the same first days. A rerun resumes them (`tries` < 4).
- **ynet checked from the laptop (2026-11-11):** 959 is the API's real total, not a cut. `/api/google_site_map_by_period/{AGO}/{N}` returns at most **500** URLs per call (one 37-day call gave exactly 500). Per-day calls are fine under that cap, but the day window drifts by 1–2 days, so `/1` calls alone gave 785 unique URLs. Overlapping `/3` calls over 2023-10-05..11-10 gave **965 unique**, about 20–30 per day for ynetnews.com (English). The expected 50–150 per day probably counts Hebrew ynet.co.il or live-blog updates, which this API does not list. Also, a failed day in `sitemap_template` only logs a warning; it is not recorded.
- **Media Cloud key** goes in `.env` (`MEDIACLOUD_API_KEY=`, chmod 600, laptop only). Never copy it into PLAN.md, reports or logs, and never send `.env` to the tablet.

## Status as of 2026-11-10 20:10 laptop time
- **The collection runs on the TABLET** (Termux, `~/bzu`), detached with `nohup setsid` and `termux-wake-lock`. The laptop can be closed.
  - Restarted 2026-11-10 20:02 laptop time (19:02 on the tablet clock, which is CET) with the CDX-as-supplement code.
  - Runner: `run_tablet.sh` runs `pull` for every source except reuters/ap, then `pull --sources reuters,ap`, then `report`.
  - The tablet reaches Wayback directly (no tunnel). The user's site (`~/channels/server.py`, port 8080) and the crontab are untouched.
- **The laptop is idle.** Its `articles.db` is the 2026-11-09 23:20 snapshot (41,376 items); the tablet had 47,153 items at the restart. `collect.py`, `sources.json` and `test_collect.py` are identical on both. **Do not write to the laptop DB** until the merge below.
- Check from the laptop:
  - `ssh tablet 'cd ~/bzu && cat logs/tablet_runner.log; tail -5 logs/pull.log'`
  - `ssh tablet 'cd ~/bzu && python3 -c "import sqlite3;d=sqlite3.connect(\"articles.db\");print(d.execute(\"select count(*) from articles\").fetchone());[print(r) for r in d.execute(\"select source_id,status,count(*) from candidates where status in (\x27pending\x27,\x27done\x27) group by 1,2\")]"'`
  - Running? `ssh tablet 'pgrep -af "[c]ollect.py"'`. Finished when `logs/tablet_runner.log` ends with `DONE`.
  - CDX holes: `ssh tablet 'cd ~/bzu && python3 -c "import sqlite3;[print(r) for r in sqlite3.connect(\"articles.db\").execute(\"select source_id,status,count(*),max(tries) from cdx_days group by 1,2\")]"'`
- **How discovery works now:** each source first stores the URLs from its primary routes (sitemap, API, ID walk, plus GDELT where those are thin) and fetches them at once. Wayback CDX runs afterwards as a supplement: one light query per prefix per day, every outcome recorded in the `cdx_days` table, failed queries retried in later passes (up to 4 tries each, 6 passes per run, 30 min apart; 5 failures in a row end the pass for that source). `collect.py report` lists the queries that never succeeded.

## Per-source status
| source | route | status | known issues |
|---|---|---|---|
| wafa, pbc, alquds, sama, arab48, safa, paltoday, aljazeera, aawsat, alqaheranews, france24, rtarabic, makan, haaretz, jpost | live sitemaps | done (items in quality_report.md) | aawsat/rtarabic/bbc/i24 text fixed by re-extraction; rtarabic lost ~2.7k false scope matches |
| maan, alhaya, alwatanvoice, qudsn, shehab | live ID walk | done | maan: ID gaps (404) are normal |
| wattan | live ID walk | done (3,448) | day/month bug fixed |
| alayyam | Wayback CDX | partial (155); CDX days are retried | dates are htmldate guesses (see date_check.md) |
| aa | live ID walk + Arabic filter | done (3,243 of 35,736 IDs) | ~85% of IDs are other languages |
| alarabiya | archived monthly sitemaps → Wayback pages | done (588), ≤60/day | |
| almayadeen | archived monthly sitemaps → Wayback pages | done (1,623), ≤60/day | Cloudflare, even in a browser |
| toi | archived Yoast sitemaps + GDELT first, CDX supplement → Wayback | running, ≤60/day | post sitemaps not archived; live-blog ones are. CDX has no narrow prefix (slugs sit at the site root) |
| israelhayom | archived post sitemaps / per-day CDX → Wayback | 105 so far; per-day CDX is the one query shape that answers reliably | Akamai block, even in a browser |
| skynewsarabia | archived rolling sitemap + GDELT first (1,065 URLs), CDX by section + article-ID range as supplement → Wayback | running, ≤60/day | **now blocked live (Radware bot check)**; not bypassed |
| alaraby | GDELT first (only 52 URLs), CDX per section as supplement → Wayback | running, ≤30/day | **weakest source**: no sitemap/API/ID route works; depends on CDX recovering or on Media Cloud |
| alqudsalarabi | GDELT first (1,635 URLs), CDX supplement → Wayback | running, ≤30/day | no better free route; CDX has no narrow prefix |
| ynet | live per-day sitemap API + GDELT first (959 URLs), CDX on `/article/` as supplement | running, full | |
| bbcarabic | archived news sitemaps + GDELT first, CDX on article sections as supplement → live | running, full | |
| dw | archived news sitemaps + GDELT + CDX → live | 304 done; CDX days are retried | |
| i24ar | CDX + GDELT → live | 129 done; CDX days are retried | some Wayback copies are JS shells |
| reuters, ap | GDELT (ap: archived monthly sitemaps) first, CDX supplement → Wayback | **queued last**, ≤30/day | |

## Done
- 2026-11-09 Built `collect.py` (probe/pull/report/reextract) and `sources.json` (36 sources); 9 tests in `test_collect.py`.
- 2026-11-09 Probe → `probe_report.md`. Full pull of 22 live sources.
- 2026-11-09 Access research for the missing sources → `access_options.md` (CC-NEWS, Common Crawl, Media Cloud, LSEG, datasets, archive.today, archived sitemaps, browser inspection).
- 2026-11-09 Extraction fixes (aawsat, rtarabic, bbcarabic, i24ar). Dedup now per source + `cross_source_duplicates` view (151 cross-outlet copies restored). Authors are persons only, with orgs in `author_orgs`.
- 2026-11-09 Day-first date fix + date check → `date_check.md` (no swaps remain).
- 2026-11-09 Re-extraction from raw HTML: 40,206 updated, 89 re-dated out of the window, 3,229 removed as out of scope.
- 2026-11-09 almayadeen: archived monthly sitemaps found. alqudsalarabi: every remaining route tried, none better.
- 2026-11-09 23:20 Collection moved to the tablet and verified running after the SSH disconnect.

- 2026-11-10 Tablet run stopped after 17 h: aa and wattan finished, but six sources sat at zero candidates because discovery waited for Wayback CDX and every CDX query failed (117 × 504, 32 × 503). Fixed: primary routes are stored and fetched first; CDX is a recorded, retried supplement with light queries (`cdx_days` table, 10 tests). Restarted on the tablet.

## Next steps
- [ ] (tablet, automatic) Finish the pull of the remaining sources, then reuters+ap, then the report.
- [ ] When `logs/tablet_runner.log` says DONE: **merge** (see below) on the laptop.
- [ ] On the laptop: `collect.py report`; rerun the date check; update `access_options.md`, `quality_report.md` and this file; send them for review.

## Decisions made
- **No block bypass.** No CAPTCHA/Cloudflare/Radware solving and no browser-based bulk collection. The browser (Claude in Chrome; not ego lite) was used for inspection only.
- **Wayback via the tablet.** On the laptop it goes through `ssh -D 1080 tablet` because `/etc/hosts` blocks archive.org; on the tablet it is direct. Port 8080 on the tablet is never touched.
- **Sampling for Wayback-only sources**, random within each day: up to 60/day (ynet, toi, israelhayom, i24ar, almayadeen, alarabiya, skynewsarabia), up to 30/day (bbcarabic, alaraby, alqudsalarabi, dw, aa), reuters and ap last at 30/day. Where a live route gives full coverage, take it instead (ynet, aa, bbc, dw, i24 are live, so full).
- **Cross-outlet duplicates are kept** (syndication is data); dedup is within a source only.
- **Authors are persons only**; organizations go to `author_orgs`.
- **Non-ISO dates are parsed day-first.**
- **CDX is a supplement, never a gate.** A source is fetched from its sitemap/API/ID/GDELT URLs first. CDX queries are narrow (article path, section, date path or article-ID range), with no collapse and no server-side filters.
- **Sampling quota counts earlier rounds**: URLs added later by CDX only fill what is left of a day's 60 or 30.
- **No paid sources** without approval.
- newspaper4k is not installed on the tablet (it is only a fallback extractor; trafilatura + site body selectors are used).

## Open items
- **You:** ask the BZU library about Factiva/ProQuest/LSEG access for Reuters/AP full text.
- **Media Cloud:** approved. The user registers and puts the key in `.env`. Create a free account and test URL discovery for the missing sources (alaraby first, then alqudsalarabi, toi, skynewsarabia, bbcarabic, reuters, ap); report what it covers.
- alaraby had no log lines in the first tablet run: the old code logged nothing until discovery ended and wrote no state row for a source without a sitemap, so its position inside the stuck CDX stage was invisible. The new code logs discovery at once and records every CDX query.

## How to resume
- **Tablet** (restart after a reboot or a kill; resumable, it skips finished work):
  `ssh tablet 'cd ~/bzu && nohup setsid bash run_tablet.sh >/dev/null 2>&1 < /dev/null &'`
  Stop: `ssh tablet 'pkill -f run_tablet.sh; pkill -f collect.py'`
- **Merge back to the laptop** (only after DONE, or after stopping the tablet):
  ```
  cd ~/Desktop/bzu/BZU_project
  cp articles.db articles.laptop-backup.db
  rsync -az tablet:bzu/articles.db ./articles.db      # the tablet DB is a superset of the laptop snapshot
  rsync -az tablet:bzu/raw/ ./raw/                    # new raw HTML (new article ids)
  mkdir -p logs/tablet && rsync -az tablet:bzu/logs/ ./logs/tablet/
  .venv/bin/python collect.py report
  ```
- **Laptop only** (if ever needed): `ssh -N -D 1080 tablet & export ARCHIVE_PROXY=socks5h://localhost:1080 && .venv/bin/python -W ignore collect.py pull --sources <ids>`.

## Files
`collect.py`, `sources.json`, `test_collect.py`, `run_tablet.sh`, `README.md`, `access_options.md`, `date_check.md`, `probe_report.md`, `quality_report.md`, `logs/`, `articles.db`, `raw/`.

## Log
- 2026-11-09 ~20:00–21:04: the tablet tunnel dropped and reconnected; Wayback lookups from that hour were retried.
- 2026-11-09 23:15: Sky started redirecting to a Radware bot check (`validate.perfdrive.com`) from our IP (laptop and tablet share 46.43.113.184). Switched it to Wayback-only.
- 2026-11-09 23:20: rsync of the code + articles.db (358 MB) to the tablet; tests pass there (Python 3.14).
- 2026-11-10 16:15–20:00: CDX tested by hand from the tablet. Whole-domain and section prefixes time out (504 after 60 s); narrow queries often get a 503 page saying "Internet Archive services are temporarily offline"; only date-path prefixes (israelhayom) answered reliably. The CDX trouble is on the Internet Archive side; Wayback page fetches work.
- 2026-11-10 16:18: tablet DB snapshot before the code change: `~/bzu/articles.pre-cdxfix.db` (delete after the merge).
- 2026-11-28: Vercel `bzu-phase1` connected to the GitHub repo (commit `bd52af7` made the site buildable from the repo). First Git deploy of `25e7f41` Ready; all pages 200 with noindex header, 700 items.

- 2026-11-28: Public labeling site `bzu-label` launched (commits `503725c`, `c213d6f`, `4d33422` i18n comma fix — partner site JS was broken ~1 min, `be147a4` phone + fonts, `12bcc53` random order). End-to-end submit/export verified live; store empty after test cleanup. Never share `bzu-phase1.vercel.app` publicly: it exposes model labels.