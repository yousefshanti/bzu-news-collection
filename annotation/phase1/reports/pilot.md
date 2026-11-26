# Pilot report (Step 3)

Prompt **v1** (unchanged). Settings: one request per item, system + user only, max_tokens 600, strict JSON schema, default tiers (no flex/fast/priority/nitro, no fp4), provider sort = price. temperature 0 on Gemini/DeepSeek; seed 20231007 on Luna/Gemini; GPT-6 Luna and Opus accept no temperature. Reasoning: Luna/DeepSeek `none`, Gemini/Opus `minimal` (`none` refused: reasoning mandatory); 0 reasoning tokens measured. See `reasoning_probe.json`.

## Run 1 (`pilot`) technical issues, fixed without touching the prompt
- Opus: 0/21. Anthropic rejected the schema (enum + [string,null]). Nullable fields rewritten as anyOf.
- DeepSeek on Baidu: 6/21 answers with keys in alphabetical order (label before evidence/reasoning). Baidu excluded; DeepSeek now routes to Cloudflare/DeepInfra (default tier, fp8 or better).
- Luna: 2 answers had a complete JSON object followed by junk, 1 had reasoning text before the JSON. Parser now takes the first complete JSON object and flags `extra_text`.
- Unbilled HTTP errors no longer count as used attempts.
- Constant instruction prefix sent as a separate cacheable block (same bytes).

## Run 2 (final pilot) (pilot_b, prompt v1): 20 items + 1 counterfactual

| model | valid JSON | attempts | evidence exact-substring | avg cost/item ($) | avg output tok | avg input tok | cached tok (total) | reasoning tok (total) | providers |
|---|---|---|---|---|---|---|---|---|---|
| luna | 21/21 | 21 | 114/117 (97%) | 0.00040 | 229 | 2319 | 0 | 0 | {'OpenAI': 21} |
| gemini | 21/21 | 21 | 104/105 (99%) | 0.00287 | 323 | 2227 | 361 | 0 | {'Google AI Studio': 21} |
| deepseek | 21/21 | 21 | 108/113 (96%) | 0.00041 | 292 | 2245 | 23936 | 0 | {'Cloudflare': 21} |
| opus | 21/21 | 21 | 111/112 (99%) | 0.02533 | 380 | 4434 | 0 | 0 | {'Azure': 21} |

### Agreement (pilot items only, valid answers)

| question | 3 teachers unanimous | luna=gemini | luna=deepseek | gemini=deepseek | opus=luna | opus=gemini | opus=deepseek | opus=teacher majority |
|---|---|---|---|---|---|---|---|---|
| q0_relevance | 17/20 | 18/20 | 17/20 | 19/20 | 18/20 | 20/20 | 19/20 | 20/20 |
| q1_interest | 16/20 | 16/20 | 18/20 | 18/20 | 17/20 | 19/20 | 17/20 | 17/20 |
| q2_framing | 7/20 | 8/20 | 15/20 | 11/20 | 9/20 | 17/20 | 10/20 | 11/20 |

Q2 teacher disagreements: adjacent 13, opposite sides 0 (of 20).

### Counterfactual (sides swapped; excluded from stats)

| model | mirror Q1 | mirror Q2 | flip vs. base item |
|---|---|---|---|
| luna | israeli_side | strong_israeli | exact |
| gemini | israeli_side | strong_israeli | side only |
| deepseek | israeli_side | strong_israeli | side only |
| opus | israeli_side | strong_israeli | exact |

## Stability (5 pilot items, 2 extra runs each on Luna and Opus)
| model | Q0 changed | Q1 changed | Q2 changed |
|---|---|---|---|
| luna (seed) | 0/5 | 0/5 | 0/5 |
| opus (no temperature/seed) | 0/5 | 2/5 | 0/5 |

## Caching (measured in the stability runs)
- Luna: automatic; ~all prompt tokens cached on repeats. Opus: 2,851-token prefix cached after the first write; cached Opus request ≈ $0.011–0.014 vs $0.025 uncached. Gemini caching not yet confirmed (361 cached tokens in pilot_b).

## Q2 split detail (aggregate)
- 13/20 items have a 2-vs-1 Q2 split, all adjacent (0 opposite-side). Odd one out: Gemini 8, Luna 4, DeepSeek 1. Opus matched the teacher majority in 5/13 of these.
- Q2 label mix (20 items): Gemini and Opus use `neutral` most (9 and 8), DeepSeek and Luna use `lean_palestinian` most (10 and 9).

## Cost projection (700 items; aa dropped)
Spent so far: **$0.87** (ledger). Binding limit: hard stop $8.30 ⇒ **$7.43 left** (credit $8.12 − $0.50 reserve = $7.62).

| item | basis | cost |
|---|---|---|
| 3 teachers × 700 | measured $0.00040 + $0.00287 + $0.00041 per item, no caching assumed | $2.58 |
| Theme task, 35 Gemini requests | ~20 articles each | ~$1.00 |
| Opus, A: every non-unanimous item | pilot 65% ⇒ 455 × $0.014 (cached) | $6.37 |
| Opus, B: Q0/Q1 non-unanimous, Q2 all-different, Q2 opposite-side; Q2 adjacent 2-vs-1 ⇒ teacher majority | pilot 25%, floor 30% ⇒ 210 × $0.014 | $2.94 |
| Opus, C: as A on the `:batch` variant (50% off; needs approval, not a default-tier standard request) | 455 × ~$0.007 | ~$3.2 |

Totals: **A = $9.95 (over by ~$2.50)**, A without theme = $8.95 (over), **B = $6.52 (fits, ~$0.9 margin)**, **C = ~$6.8 (fits)**.
