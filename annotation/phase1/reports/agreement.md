# Step 6: agreement among 4 teachers (run `main`, prompt v1)

Unanimous = all 4 agree. Any split (3-vs-1, 2-vs-2, 2-1-1, all different) is non-unanimous and an arbitration candidate. Kappa for Q1/Q2 uses items where all 4 teachers gave a label (Q0 relevant/partly_relevant for all); patterns use all items with `NA` as its own value.

## Kappa

| question | classes | items | Fleiss' kappa | mean pairwise Cohen | linear-weighted (mean pairwise) | quadratic-weighted (mean pairwise) |
|---|---|---|---|---|---|---|
| q0_relevance | 4 | 699 | 0.505 | 0.526 | – | – |
| q1_interest | 3 | 636 | 0.728 | 0.728 | – | – |
| q2_framing | 5 | 636 | 0.551 | 0.554 | 0.716 | 0.845 |
| q2_framing (3-class collapsed) | 3 | 636 | 0.661 | 0.664 | 0.738 | 0.803 |

## Pairwise Cohen's kappa (raw agreement in brackets)

| pair | Q0 | Q1 | Q2 (5-class) | Q2 (3-class) |
|---|---|---|---|---|
| luna–gemini | 0.621 (93%) | 0.706 (86%) | 0.466 (59%) | 0.565 (75%) |
| luna–deepseek | 0.576 (91%) | 0.751 (88%) | 0.651 (74%) | 0.727 (86%) |
| luna–haiku | 0.319 (79%) | 0.702 (85%) | 0.596 (70%) | 0.664 (81%) |
| gemini–deepseek | 0.638 (91%) | 0.747 (88%) | 0.584 (68%) | 0.680 (81%) |
| gemini–haiku | 0.436 (82%) | 0.723 (86%) | 0.484 (61%) | 0.671 (80%) |
| deepseek–haiku | 0.564 (85%) | 0.739 (86%) | 0.546 (65%) | 0.678 (81%) |

## Agreement patterns (all 700 items)

| question | unanimous | 3-vs-1 | 2-vs-2 | 2-1-1 | 1-1-1-1 | missing | opposite sides |
|---|---|---|---|---|---|---|---|
| q0_relevance | 537 | 109 | 36 | 17 | 0 | 1 | 0 |
| q1_interest | 515 | 105 | 44 | 34 | 1 | 1 | 92 |
| q2_framing | 282 | 268 | 104 | 45 | 0 | 1 | 40 |
| q2_3class | 446 | 159 | 60 | 34 | 0 | 1 | – |

## Expected arbitration load (deferred; not run)

- Items with any non-unanimous question: **484/700 (69%)**
- Non-unanimous on Q0 or Q1: 265 (38%); on Q2 (5-class): 418 (60%)
- With a 2-vs-2 tie on any question (no majority possible): 164 (23%)
- With opposite sides on Q1 or Q2: 107 (15%)
- Rough Opus cost at the pilot rate (~$0.011–0.025/item): $5.32–$12.10

## Limitations

- Haiku (teacher) and Opus (planned arbiter) are from the same company (Anthropic); arbitration may favour Haiku's answers.
- Opus changed Q1 on 2 of 5 items in the pilot stability test (Q0 and Q2: 0 of 5); not rerun.
- Haiku and Opus accept no temperature or seed on OpenRouter; Luna accepts seed only; Gemini temperature 0 + seed; DeepSeek temperature 0.
- Technical fix after the run: evidence arrays with more than 3 quotes (mostly Haiku) are accepted and cut to the first 3 (flag `evidence_over_3`); labels unchanged, prompt unchanged.
- Leftover outlet cues: correspondent/staff names after [المصدر], a membership footer, video-embed date lines and hashtag signature lines were removed before the run (24 texts). Remaining implicit cues (writing style, terminology such as شهيد vs. terrorist, hashtags like #طوفان_الأقصى, dateline cities) are not removable without changing content.
