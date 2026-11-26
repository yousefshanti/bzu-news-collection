# Step 5: automatic checks (run `main`, prompt v1)

Items: 700. Teachers: luna, gemini, deepseek, haiku. Aggregates only.

| model | valid | missing after 3 attempts | requests | retries | evidence exact-substring | field-order issues | extra text | null-consistency errors | cost ($) | providers |
|---|---|---|---|---|---|---|---|---|---|---|
| luna | 700/700 | 0 | 717 | 17 | 3747/3892 (96.3%) | 0 | 13 | 0 | 0.1519 | {'OpenAI': 714, None: 3} |
| gemini | 700/700 | 0 | 763 | 63 | 3484/3542 (98.4%) | 0 | 0 | 0 | 1.3027 | {'Google AI Studio': 704, None: 59} |
| deepseek | 700/700 | 0 | 700 | 0 | 3709/3852 (96.3%) | 0 | 0 | 0 | 0.2666 | {'Cloudflare': 700} |
| haiku | 699/700 | 1 | 847 | 147 | 3344/3561 (93.9%) | 0 | 0 | 0 | 0.3269 | {'Google': 847} |

## Label distribution per model


**q0_relevance**

| model | relevant | partly_relevant | not_relevant | insufficient_text | NA | MISSING |
|---|---|---|---|---|---|---|
| luna | 640 | 28 | 28 | 4 | 0 | 0 |
| gemini | 621 | 42 | 30 | 7 | 0 | 0 |
| deepseek | 596 | 61 | 38 | 5 | 0 | 0 |
| haiku | 519 | 137 | 40 | 3 | 0 | 1 |

**q1_interest**

| model | palestinian_side | israeli_side | neutral | NA | MISSING |
|---|---|---|---|---|---|
| luna | 443 | 197 | 28 | 32 | 0 |
| gemini | 433 | 194 | 36 | 37 | 0 |
| deepseek | 408 | 219 | 30 | 43 | 0 |
| haiku | 387 | 196 | 73 | 43 | 1 |

**q2_framing**

| model | strong_israeli | lean_israeli | neutral | lean_palestinian | strong_palestinian | NA | MISSING |
|---|---|---|---|---|---|---|---|
| luna | 26 | 122 | 89 | 280 | 151 | 32 | 0 |
| gemini | 45 | 71 | 207 | 162 | 178 | 37 | 0 |
| deepseek | 51 | 108 | 106 | 214 | 178 | 43 | 0 |
| haiku | 8 | 124 | 169 | 217 | 138 | 43 | 1 |

## Confidence distribution (Q1 / Q2, labelled items only)

| model | Q1 high/medium/low | Q2 high/medium/low |
|---|---|---|
| luna | 474/165/29 | 429/217/22 |
| gemini | 518/128/17 | 575/83/5 |
| deepseek | 319/259/79 | 222/366/69 |
| haiku | 307/254/95 | 193/440/23 |

Main-run cost: $2.0481. Cumulative ledger spend: $2.9295 (hard cap $8.30).
