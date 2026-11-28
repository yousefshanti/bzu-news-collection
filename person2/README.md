# Person 2 outlet evaluation

This package evaluates the project’s named news editions for coverage from October 7 through November 8, 2023. It supports two separately scored axes and an explanation of any documented effect of framing on credibility.

| File | Use |
| --- | --- |
| `outlets.csv` | Register of all 36 source IDs, editions, bases, operators, funding evidence and coverage counts |
| `evidence.jsonl` | One evidence packet per outlet with article, organizational and event references |
| `prompt.txt`, `rubric.json`, `models.json` | Evaluation prompt, provisional grade definitions and exact Phase 1 model IDs |
| `outlet_scores.csv` | One row per outlet with both grades, model agreement, response counts and status |
| `phase1_q2_reference.csv` | Historical article-level framing averages keyed by `outlet_id` for the comparison |

## Live pilot results

Four models returned **16 valid responses** across four outlets using the provisional rubric. The table shows the majority score and the matching votes out of numeric votes. Models could abstain separately on either axis.

| Outlet | Leaning | Leaning agreement | Credibility | Credibility agreement |
| --- | ---: | ---: | ---: | ---: |
| Al Jazeera | +1 | 2/3 | 3 | 3/3 |
| Sky News Arabia | Tie | 1/2 | 3 | 2/3 |
| Reuters | 0 | 2/2 | Tie | 1/2 |
| The Times of Israel | −1 | 2/3 | 4 | 2/3 |

The pilot led to two runner changes. It uses the reasoning settings recorded in Phase 1, and it sends Claude an equivalent JSON schema that accepts either a numeric grade or a blank score. The output limit was also increased to accommodate complete replies. Several models abstained because they wanted fuller article text, which is a limitation of the evidence packets.

The pilot is ready for team review. The full 36-outlet run uses Person 1’s approved rubric.

## Evidence and scope

The [project snapshot](https://github.com/yousefshanti/bzu-news-collection/tree/66a2307f5e94091d885354b17dedc601d20d4a6e) contains the 36-source registry, the article database and the Phase 1 sample key. The original corpus was restricted to news, reports and unclassified records for this evaluation. The selection prioritizes event matches in headlines and retains indicators for wire credit, unclassified genre and texts already truncated in the original corpus. The packets use opening excerpts from the database or clearly marked reporting summaries from publisher pages. The article selection excluded Phase 1 database IDs, matching normalized URLs and exact text hashes where available. Different outlets can still share wire material or report the same event.

The event windows cover the October 7 attacks and escalation, the October 9 Jabalia strike, the Al Ahli hospital explosion, the late-October Jabalia strikes and the first Rafah departures. Each outlet has two to five article items. The Anadolu corpus text was unusable, so its packet uses two original publisher reports. Evidence for funding describes what could be substantiated for the study period. Several private operators and edition-specific revenue mixes remain unresolved. The packets support judgments about this sample and period. Corrections and corroboration require specific evidence, and the runner accepts an explicitly reasoned abstention.

The historical Q2 reference is computed from the [Phase 1 sample key](https://github.com/yousefshanti/bzu-news-collection/blob/66a2307f5e94091d885354b17dedc601d20d4a6e/annotation/phase1/data/sample_key.csv) and [teacher labels](https://github.com/yousefshanti/bzu-news-collection/blob/66a2307f5e94091d885354b17dedc601d20d4a6e/annotation/phase1/data/labels_teachers.csv). Each available numeric teacher vote contributes equally, using negative values for Israeli-oriented framing and positive values for Palestinian-oriented framing. Anadolu has a blank Q2 mean and zero article and vote counts. The Q2 reference remains outside the evaluation inputs.

## Running the evaluation

The runner uses Python 3.10 or newer and its standard library. It reads `OPENROUTER_API_KEY` from the environment or from the local `person2/.env` file. If your file is named `api.env`, use `--env-file person2/api.env`. Credential files stay local. The [OpenRouter authentication documentation](https://openrouter.ai/docs/api_reference/authentication) explains the credential setup, and the [Phase 1 reasoning probe](https://github.com/yousefshanti/bzu-news-collection/blob/66a2307f5e94091d885354b17dedc601d20d4a6e/annotation/phase1/reports/reasoning_probe.json) documents the model settings.

From the workspace root, use the approved rubric for both the pilot and the full run so the four pilot outlets count toward the full run.

```powershell
python person2/evaluate.py plan --pilot --rubric person2/approved_rubric.json
python person2/evaluate.py run --pilot --rubric person2/approved_rubric.json
python person2/evaluate.py run --rubric person2/approved_rubric.json
python person2/evaluate.py package --rubric person2/approved_rubric.json
```

The pilot covers Reuters, Al Jazeera, The Times of Israel and Sky News Arabia for 16 requests. The full evaluation uses the same four teachers across all 36 outlets for 144 valid responses. Save the final rubric as `person2/approved_rubric.json` using the structure of `rubric.json`. Include the agreed grade descriptions, version, status `approved` and approval reference. For a draft pilot, omit `--rubric`. Use `--allow-provisional` for a deliberately provisional full run. Use `--max-requests` to limit the number of requests in an invocation.

The runner writes the raw response, validated response, usage and status to `responses.jsonl`. A repeated run skips successful outlet-model pairs when the prompt, evidence, rubric and model configuration match. A new rubric produces a new fingerprint, including for pilot outlets. Use one running invocation per output directory.

## Reading and handing off results

Agreement is the percentage of numeric votes that match the most common grade on each axis. Three matching votes out of four gives 75%. Ties and pluralities without a strict majority leave the outlet grade blank. A majority based on fewer than four numeric votes is marked `partial_majority`. A single numeric vote leaves both the outlet grade and agreement blank. The table records how many models returned valid JSON and how many provided a numeric vote per axis. Model agreement measures consistency within the panel.

## Submitting the work

For the pilot, run `python person2/evaluate.py package --pilot` from the workspace root. Send `Person2-pilot.zip` to the team or extract its `person2/` folder into a branch of the team repository. The archive contains the 16 validated pilot replies, the score table and the reproducible inputs. Credential files and unrelated local items are excluded.

For the final submission:

1. Confirm the run summary shows **144/144 valid responses across 36 outlets**. Review `outlet_scores.csv` for ties and abstentions, which are recorded separately on each axis.
2. Run the `package` command above. It creates `Person2-final.zip` at the workspace root when all required model responses match the approved rubric and run inputs. The archive includes the register, evidence, prompt, code, approved rubric, results and response ledger. Use the archive contents for sharing.
3. Upload `Person2-final.zip` to the supervisor’s submission channel. If the team uses GitHub for submission, extract the archive and add its `person2/` directory to a new branch of the team repository, then open a pull request for review.
4. Give Person 3 `outlet_scores.csv`, `responses.jsonl` and `phase1_q2_reference.csv`. The join key is `outlet_id`.

The score table marks outlets with no responses for the selected run as pending.

## Rebuilding the inputs

`build_evidence.py` takes the extracted `articles.db` from the two gzip parts at the pinned snapshot, plus the 700-article `sample_key.csv`. Pass `--phase1-labels` with `labels_teachers.csv` to regenerate the Q2 reference. Outlet research and external evidence are maintained in `outlet_research.tsv` and `reference_evidence.json`.
