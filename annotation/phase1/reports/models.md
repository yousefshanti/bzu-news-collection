# Models (verified 2026-11-22 via `GET https://openrouter.ai/api/v1/models`, 476 models listed)

Prices are USD per 1M tokens (standard tier, as listed by OpenRouter).

| role | model ID | input | output | cache read | temperature | structured output | reasoning control | batch variant |
|---|---|---|---|---|---|---|---|---|
| Teacher 1 | `openai/gpt-6-luna` | 0.10 | 0.50 | 0.01 | **not supported** | `response_format`, `structured_outputs` | `reasoning`, `reasoning_effort` | `openai/gpt-6-luna:batch` (0.05 / 0.25) |
| Teacher 2 | `google/gemini-3.8-flash` | 0.825 | 4.125 | 0.0825 | yes | `response_format`, `structured_outputs` | `reasoning`, `reasoning_effort` | `google/gemini-3.8-flash:batch` (0.375 / 1.875) |
| Teacher 3 | `deepseek/deepseek-v4.1-flash` | 0.0498 | 0.1992 | 0.001 | yes | `response_format`, `structured_outputs` | `reasoning`, `reasoning_effort` | `deepseek/deepseek-v4.1-flash:batch` (0.05 / 0.15) |
| Arbiter | `anthropic/claude-opus-5.5` | 4.00 | 20.00 | 0.20 | **not supported** | `response_format`, `structured_outputs` | `reasoning`, `reasoning_effort` | `anthropic/claude-opus-5.5:batch` (2.00 / 10.00) |

## Notes
- **Temperature:** GPT-6 Luna and Opus 5.5 do not list `temperature` as a supported parameter, so `temperature 0` applies to Gemini and DeepSeek only. GPT-6 Luna supports `seed`; Opus does not. Expect some run-to-run variation for those two.
- **DeepSeek:** there is also a dated snapshot `deepseek/deepseek-v4.1-flash-1017` (0.15 / 0.60, 3× the price). The undated ID is used.
- **Batch:** discounted `:batch` variants exist for all four. Per the task rules the run uses standard requests on the default tier (no `:nitro`, no priority tier, provider sort = price).
- Other close options, if needed: `openai/gpt-6-luna-pro` (same price as Luna), `google/gemini-3.7-flash` (0.75 / 3.75), `anthropic/claude-opus-5` (5 / 25).
- Live capability check (actual JSON mode, reasoning off/minimal behavior, cached tokens) is pending the pilot, which needs the API key.

## Added 2026-11-22: 4th teacher

- Claude Haiku 5.5: `anthropic/claude-haiku-5.5`, $0.10 / $0.50 per M tokens (batch variant $0.05 / $0.25, not used). Endpoints with structured outputs: anthropic, azure/global, google-vertex/global. No temperature, no seed. Lowest reasoning effort accepted: none (0 reasoning tokens).
