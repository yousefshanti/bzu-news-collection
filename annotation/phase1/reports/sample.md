# Sample (Step 2)

- Built by `scripts/build_sample.py --db snapshots/v2_sample_source_20261122.db`, **seed 20231007**.
- **700 items from 35 sources** (20 each). **aa dropped**: every aa row holds a schema.org JSON stub instead of body text (extractor bug); the GitHub export has the same stub.
- Window 2023-10-07..2023-11-08 (Asia/Jerusalem). Tiers: news first, then report/analysis, then unknown/live_blog/interview. Opinion, video, press_release never. Min 60 body words after scrubbing; bodies over 3,000 words truncated: **1**.
- **alhaya and alayyam:** content type is `unknown` for all their rows, so their 20 are a random day-spread pick from all items (fallback tier). alayyam titles ending in "- آراء" (outlet's own opinion label, with author name) were excluded as opinion.
- Types in sample: {'news': 660, 'unknown': 40}. Body words: median 274, min 60, max 3000.
- Day spread: round-robin over days in random order, random item within each day.

## Scrubbing edits (counts only)
| type | edits |
|---|---|
| outlet_or_agency | 760 |
| author | 181 |
| outlet_ambiguous | 145 |
| handle | 88 |
| url_or_email | 86 |
| byline | 74 |
| copyright_footer | 57 |
| read_more | 50 |
| correspondent | 49 |

## Leak check
- Automatic, on final texts: URLs **0**, @handles **0**, © **0**, emails **0**; listed outlet/agency/domain/author patterns **0**.
- Manual read of 30 random scrubbed items found 7 miss types. All were fixed in the script and the sample was rebuilt. Sample-wide hits before the fix: name in parentheses after a media noun 4, ambiguous outlet name in a dateline 25, long "Reporting by / Editing by" lines 11, bare `pic.twitter.com`-style links 50, other agency credits 17 (+ 4 forms with an attached `ل`), opinion title with author name 5, "Loading..." / "More stories:" page junk 23. After the fix: 0 for each.
- Known residue kept on purpose (not source references): publication timestamp formats, section-style header lines, editor sign-off dashes. These are implicit outlet cues; listed under limitations.
- Self-check: `scripts/test_build_sample.py`.

## Per source
| source | items | days covered | eligible by tier [news, report/analysis, other] | notes |
|---|---|---|---|---|
| wafa | 20 | 19 | [3085, 0, 1] |  |
| pbc | 20 | 17 | [825, 0, 0] |  |
| alhaya | 20 | 20 | [0, 0, 738] | tiers news/report/other = [0, 0, 20] |
| alayyam | 20 | 12 | [0, 0, 130] | tiers news/report/other = [0, 0, 20]; 25 opinion titles excluded |
| alquds | 20 | 20 | [1996, 0, 0] |  |
| maan | 20 | 20 | [2320, 0, 0] |  |
| wattan | 20 | 20 | [3222, 0, 0] |  |
| alwatanvoice | 20 | 17 | [777, 0, 0] |  |
| sama | 20 | 19 | [1600, 9, 0] |  |
| arab48 | 20 | 20 | [1036, 54, 118] |  |
| qudsn | 20 | 20 | [739, 0, 0] |  |
| safa | 20 | 20 | [1130, 2, 0] |  |
| shehab | 20 | 19 | [623, 1, 0] |  |
| paltoday | 20 | 20 | [1148, 18, 2] |  |
| aljazeera | 20 | 20 | [2493, 20, 28] |  |
| alaraby | 20 | 20 | [41, 13, 1] |  |
| alqudsalarabi | 20 | 20 | [695, 66, 3] |  |
| almayadeen | 20 | 20 | [1130, 16, 1] |  |
| alarabiya | 20 | 20 | [439, 0, 0] |  |
| aawsat | 20 | 20 | [2377, 0, 2] |  |
| skynewsarabia | 20 | 20 | [1392, 0, 0] |  |
| alqaheranews | 20 | 20 | [3615, 6, 0] |  |
| bbcarabic | 20 | 19 | [197, 181, 0] |  |
| france24 | 20 | 20 | [810, 0, 12] |  |
| dw | 20 | 20 | [291, 5, 3] |  |
| rtarabic | 20 | 19 | [5122, 140, 1] |  |
| aa | 0 | — | — | excluded: no body text (extractor bug) |
| reuters | 20 | 20 | [366, 0, 0] |  |
| ap | 20 | 20 | [78, 0, 0] |  |
| makan | 20 | 20 | [461, 0, 0] |  |
| i24ar | 20 | 20 | [121, 0, 8] |  |
| haaretz | 20 | 14 | [621, 106, 50] |  |
| toi | 20 | 20 | [441, 0, 975] |  |
| jpost | 20 | 18 | [3394, 1, 0] |  |
| ynet | 20 | 20 | [739, 91, 0] |  |
| israelhayom | 20 | 19 | [81, 10, 40] |  |
