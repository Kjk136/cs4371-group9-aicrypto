# AI_AUDIT — Team AI Verification Log

**Course:** CS 4371 Computer System Security, Fall 2026

**Team:** Group 9

**Paper:** AICrypto: A Comprehensive Benchmark for Evaluating Cryptography Capabilities of Large Language Models

**AI assistants used:** OpenAI Codex (Kyle, model/version not recorded). Shishir's assistant: not recorded. Jeheon's assistant: Codex GPT 6.1 Terra

## How to use this log

Record each AI output the team relies on, including errors and corrections.
State who checked it and how. Add rows as work continues.

## Categories

| Code | Category |
| --- | --- |
| FC | Fabricated citation (paper, author, or venue that does not exist or does not say what was claimed) |
| NA | Nonexistent API or function (library, method, flag, or parameter that does not exist) |
| MR | Misstated result (real source, but the number, finding, or claim is wrong) |
| CW | Code runs but is wrong (executes without error, output is incorrect) |
| OC | Overclaim (true in a narrow case, stated as general) |
| OK | Verified correct (the output survived verification) |

## Log

Official roles: Reviewer, Archaeologist, Student Researcher, Reproducibility Checker, Quanta Correspondent.

| # | Date | Role | What the AI claimed or produced | Category | Verified? | How it was checked | Team member |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 09/30/2026 | Reproducibility Checker | Suggested creating a Python experiment to test how LLM accuracy changes as cryptography problems require more reasoning steps. | OK | Yes | Compared the proposed experiment with the project requirements and confirmed that it can be implemented as a small reproducible experiment. | Shishir Chalise |
| 2 | 11/26/2026 | Reproducibility Checker | Created the Streamlit dashboard shell. | OK | Yes | Kyle manually launched it after skipping the email prompt; automated launch and eight selector checks passed. | Kyle J. Kronk |
| 3 | 11/26/2026 | Reviewer | Wrote project setup instructions and shared component contracts. | OK | Partially | AI checked setup commands and files; team review of the contracts is pending. | Kyle J. Kronk |
| 4 | 11/26/2026 | Student Researcher | Implemented accuracy summaries, comparisons, repeated-trial handling, and exports. | OK | Partially | Automated checks passed for synthetic inputs, empty data, and failed requests. | Kyle J. Kronk |
| 5 | 11/26/2026 | Student Researcher | Created graphs; an N/A row overlapped the axis. | CW | Partially | Row spacing was corrected and the graphs passed AI visual review. | Kyle J. Kronk |
| 6 | 11/26/2026 | Reproducibility Checker | Wrote input validation; one invalid record could bypass a check. | CW | Partially | AI review found the error; validation was corrected and a regression test passed. | Kyle J. Kronk |
| 7 | 11/26/2026 | Reproducibility Checker | Created synthetic fixtures and automated analysis tests. | OK | Partially | All 27 automated tests passed on Windows; human review is pending. | Kyle J. Kronk |
| 8 | 11/26/2026 | Student Researcher | Drafted the hypothesis, controls, sampling plan, complexity rubric, and findings outline. |  | No | Team review and experimental findings are pending. | Kyle J. Kronk |
| 9 | 11/26/2026 | Archaeologist | Identified Cybench as a foundational paper cited by AICrypto. | OK | Partially | AI checked AICrypto v1, Section 7 and References, and Cybench v4 (arXiv:2408.08926). | Kyle J. Kronk |
| 10 | 11/26/2026 | Archaeologist | Identified CREBench as a later paper that builds on AICrypto. | OK | Partially | AI checked CREBench v1, Section 4.1 and References (arXiv:2604.03750): it follows AICrypto's framework. | Kyle J. Kronk |
| 11 | 11/26/2026 | Student Researcher | Added discussion of possible GSM8K exposure in model training. | OK | Partially | AI checked Zhang et al. (2024), arXiv:2405.00332, for this potential source of bias. | Kyle J. Kronk |
| 12 | 11/26/2026 | Reviewer | Filled the instructor's Word audit and made a matching Markdown copy. | OK | Partially | Both copies matched and passed AI visual review; Kyle's final review is pending. | Kyle J. Kronk |
| 13 | 11/28/2026 | Archaeologist | Earlier entry 9 called Cybench a foundational influence. The citation confirms relevant prior work but does not, by itself, prove direct design influence. | OC | Partially | Codex rechecked AICrypto v1 §7 and Cybench §2. Entry 9 is retained for history; its stronger influence claim is superseded. Human review pending. | Jeheon Kim |
| 14 | 11/28/2026 | Archaeologist | Identified SPoC as a cited methodological predecessor for AICrypto's multi-attempt CTF success measure. | OK | Partially | Codex checked SPoC §6 and AICrypto v1 §3.3 and References, linked in ARCHAEOLOGY.md. The two procedures are related but differ; human review pending. | Jeheon Kim |
| 15 | 11/28/2026 | Archaeologist | Confirmed that CREBench cites AICrypto in adopting its agent framework; described its scope and subtasks. | OK | Partially | Codex checked CREBench v1 §§3–4.1 and References and AICrypto v1 §2.2.4. Human review pending. | Jeheon Kim |
| 16 | 11/28/2026 | Archaeologist | Explained why the midway presentation's 315 AICrypto tasks differ from v1's 303. | OK | Partially | Codex compared the v1 and v6 abstracts and presentation text. The counts are version-specific; human review pending. | Jeheon Kim |
| 17 | 11/28/2026 | Archaeologist | Implemented a reproducible GSM8K development selection and exact checks of marked source calculations. | OK | Partially | Six dataset tests cover source hashing, invalid annotations, exact arithmetic, record balance, and reproduction; source answers and counts still need human verification. | Jeheon Kim |
| 18 | 11/28/2026 | Archaeologist | Generated 90 toy CBC-like cipher questions, answers, traces, and provisional step counts. | OK | Partially | Automated checks independently recompute all answers bit by bit and invert each step; a three-block example is documented for hand checking. Human verification and design review pending. | Jeheon Kim |
| 19 | 11/28/2026 | Archaeologist | Documented the provisional step rubric, study limitations, prompt separation, and reference lineage. |  | No | Codex compared the documentation with the code and source papers. The team has not yet checked or approved the rubric, records, or interpretation. | Jeheon Kim |
| 20 | 11/29/2026 | Reproducibility Checker | Added an analysis compatibility test using all 180 pilot IDs with synthetic, unscored trials. | OK | Partially | Codex ran all 34 tests and checked the synthetic CLI exports. All passed. Human review is pending. | Kyle J. Kronk |
| 21 | 11/29/2026 | Student Researcher | Updated the methodology to reflect the pilot's balance, step counts, and limits on comparing datasets. | OK | Partially | Codex checked both prepared files and the generator. The team still needs to approve the study rubric. | Kyle J. Kronk |
| 22 | 11/29/2026 | Quanta Correspondent | Proposed a runner workflow using local Ollama first, a future API backend, one shared output format, and a three-question smoke test. |  | No | Planning proposal only; runner implementation and testing are pending. | Bibek Paudel |
| 23 | 11/29/2026 | Quanta Correspondent | Implemented the local Ollama experiment runner, provider interface, run metadata, and command-line options with AI assistance. The DeepSeek smoke run exposed empty model responses being marked successful; the code was corrected to record empty responses as errors. | CW | Partially | Seven fake-provider runner tests pass, including an empty-response regression check, and six dataset tests pass. `deepseek-r1:14b` returned empty outputs for four of six smoke-test questions; a larger-output retry was interrupted after another empty output. `gemma3:27b` then returned non-empty responses for all six questions. Manually comparing final answers with the still-unreviewed labels found five matches and one differing toy-cipher answer. These are pipeline checks, not research findings. The full suite also needs Matplotlib in this environment. | Bibek Paudel |
| 24 | 11/29/2026 | Quanta Correspondent | Added an OpenAI Responses API provider to the runner with environment-variable API-key handling, preserving the shared output schema. | OK | Partially | Request construction, response parsing, environment-key lookup, and missing-key rejection passed mocked tests without a live API call or charge. Live API access and billing remain unverified. | Bibek Paudel |
| 25 | 11/29/2026 | Quanta Correspondent | Compared smaller local model options for a faster full-dataset run and identified Qwen3.5 9B and Gemma 3 12B as general-purpose candidates. | OK | Partially | Checked the Ollama model library and attempted both pulls; the installed Ollama rejected each with HTTP 412, requiring a newer Ollama version. No model download or run occurred. | Bibek Paudel |
| 26 | 11/29/2026 | Quanta Correspondent | Added explicit Ollama thinking-mode control to the runner and used `qwen3.5:9b` for the six-question software smoke test. | CW | Partially | Thirteen runner tests pass, including tests for the `--think`/`--no-think` option. `qwen-smoke-003` completed six questions with `--no-think --max-output-tokens 1024`; all six responses included a final-answer line and matched current stored labels. Dataset labels remain pending human review; this smoke test is not research evidence. Output completeness should be reviewed because the runner does not inspect Ollama's `done_reason`. | Bibek Paudel |
| 27 | 11/29/2026 | Quanta Correspondent | Added a dedicated full-dataset script for running all 180 prepared questions once with local `qwen3.5:9b`, including input-count preflight and per-question progress reporting. | CW | Partially | `python -m experiment.run_qwen_full --check-only` confirmed the prepared files contain 90 Cryptography and 90 GSM8K questions before the full run. | Bibek Paudel |
| 28 | 11/29/2026 | Quanta Correspondent | Ran all 180 prepared questions once through local `qwen3.5:9b` using the dedicated script; removed earlier response JSONL files at the user's request before starting. | CW | Partially | Run `qwen9b-all-180-20261129T224728Z-6558d6` completed 180/180 requests in about 53 minutes with no provider errors. All responses are non-empty, but 15 do not contain the requested `Final answer:` marker and end mid-explanation, consistent with truncation at the 1,024-token cap. No answers were scored and question labels remain pending human review. Responses and metadata are in `results/runs/qwen9b-all-180-20261129T224728Z-6558d6/`. | Bibek Paudel |
| 29 | 11/30/2026 | Quanta Correspondent | Reran the 15 incomplete question IDs with `qwen3.5:9b` at a 2,048-token limit and replaced those response records in the full-run JSONL. | CW | Partially | The repair run completed 15/15 with no provider errors. Twelve replacements include `Final answer:`; three Cryptography responses (`crypto-cbc-1-004`, `crypto-cbc-1-019`, `crypto-cbc-1-021`) still stop without one while discussing ambiguity in the open-ended “P1 onward” question wording. The original response file is backed up; repair settings and response hashes are recorded in `repair_manifest.json`, and metadata links to it. No answers were scored; dataset labels remain pending human review. | Bibek Paudel |
| 30 | 11/30/2026 | Quanta Correspondent | Documented the team's local-model rationale and the limits of the single-model study in the methodology, README, and handoff. | CW | Partially | The text presents local access as motivation and states that the Qwen-only experiment cannot establish trends in commercial moderation/access or compare providers. It asks presenters to support any specific claims about changing commercial restrictions with separate current evidence. | Bibek Paudel |
| 31 | 11/29/2026 |  | Added Gemini Developer API support to the existing runner and documented the two hosted pilot commands. | OK | Partially | Codex ran all 15 runner tests, including mocked Gemini HTTP and CLI checks, and verified dataset reproducibility. Live API verification remains pending. | Pending |
| 32 | 11/29/2026 |  | Added root CLI shortcuts with model defaults and terminal API key entry. | OK | Partially | All 17 runner tests passed. Mocked checks verified key forwarding, model overrides, and that the key is absent from run artifacts. No live requests were made. | Pending |
| 33 | 11/29/2026 |  | Preserved the Ollama CLI settings and metadata version alongside the hosted shortcuts. | OK | Partially | The unchanged Qwen script passed preflight, and all 18 runner tests passed, including a mocked Ollama CLI regression check. | Pending |
| 34 | 11/29/2026 |  | Added Gemini request pacing, HTTP 429 backoff, and recovery from an existing run. | OK | Partially | All 20 runner tests passed. The user's live paced run collected 157 responses without request failures and reused 23 saved responses. Codex verified 180 unique question IDs matching the Qwen pilot and a final-answer marker in each Gemini response. Answer scoring is pending. | Pending |
| 35 | 11/29/2026 |  | Fixed missing certificate roots for OpenAI requests using a provider-local SSL context supplemented by certifi. | OK | Partially | All 21 runner tests passed, including certificate verification, hostname checking, populated trust roots, and unchanged global SSL/environment settings. Gemini and Ollama tests passed. The user subsequently completed the six-question smoke test and all 180 pilot questions with zero recorded request failures; Codex checked stored counts and metadata. Answer scoring and human verification remain pending. | Pending |
| 36 | 11/29/2026 |  | Added standalone JSONL-to-CSV reference join script and exported the OpenAI 180-question run. | OK | Partially | Four exporter tests passed. Checked 180 CSV rows, populated reference answers, and exact raw-response text round-trip. Does not score answers; human review remains pending. | Pending |
| 37 | 11/29/2026 |  | Updated CSV exporter to the requested six-column answer format and exported all three full runs. | OK | Partially | Five tests passed; verified exact headers and 180 unique question IDs per model. Combined CSV contains 540 rows; three Qwen answers remain blank for manual review. No correctness scoring performed. | Pending |
| 38 | 11/29/2026 |  | Added standalone full-run discovery and wide CSV export with one row per question. | OK | Partially | Two automated tests passed. Generated and checked 180 unique rows, three model columns, and exclusion of smoke/repair runs. Three Qwen answers remain blank; no correctness scoring performed. | Pending |
| 39 | 11/29/2026 |  | Simplified CSV workflow to the single wide exporter and 180-row output at user request. | OK | Partially | Removed the remaining obsolete exporter; redundant CSVs and exporter tests were already absent. Updated usage and handoff. Regenerated to a temporary file and verified 180 unique rows and byte-for-byte agreement with the retained CSV. Original datasets and run artifacts preserved. | Pending |

## End-of-semester summary (fill in before the final demo)

- Total AI outputs logged: ______   Verified correct: ______   Failed verification: ______
- The two most consequential AI failures (lessons learned):
  - Failure 1:
  - Failure 2:
- Which verification habit saved the team the most time?
