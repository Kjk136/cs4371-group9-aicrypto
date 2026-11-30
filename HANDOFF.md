# Project Handoff

Read this file and the linked project documentation before changing the runner,
evaluator, analysis, or dashboard. This file is a working handoff; update it after
substantial work with changes made, checks run, current limitations, and the next
concrete task. Record AI assistance relied on in `AI_AUDIT.md` as it happens, then
update verification status after checking the result.

## Project goal and scope

The proposal studies how LLM answer accuracy changes as cryptography questions
require increasing numbers of reasoning steps, using GSM8K as a general math
baseline. This is a narrower study inspired by AICrypto, not a reproduction of its
full benchmark. The current pipeline is:

```text
Reviewed questions → Role 2 runner → Role 3 evaluator → Role 4 analysis → Role 5 dashboard
```

## Presentation framing for the local-model choice

The team has selected only the local `qwen3.5:9b` model. A useful motivation is
that local models can run on a user's own hardware without per-request API
billing or reliance on a hosted provider, which may matter if access to hosted
AI changes. The team is also interested in discussing moderation/access limits
for cryptography requests. Present those as motivation or context, not as
findings from this experiment. The project tests one local model's accuracy on
the reviewed question set as reasoning-step counts vary; it does not compare
providers, test moderation policies, or show that commercial AI is becoming more
restricted. Any specific claim about changing commercial restrictions needs
separate, current evidence.

The present working assumption for developing the pipeline is that the prepared
questions may be used as inputs. The checked-in records still say
`pending_human_review`; do not change those markers or describe human review as
complete unless the team actually performs and records that review. Until then,
model runs are software/pipeline checks, not research findings.

## Current repository state

- `data/prepared/crypto_development.jsonl`: 90 development records.
- `data/prepared/gsm8k_development.jsonl`: 90 development records.
- `experiment/run.py`: configurable JSONL runner with Ollama and OpenAI Responses
  API backends.
- `evaluation/README.md`: Role 3 description; no evaluator is implemented yet.
- `analysis/`: standalone analysis of evaluated JSONL records is implemented; it
  does not call models or score raw responses.
- `app.py`: dashboard shell; pipeline integration is pending.
- `tests/`: dataset and analysis tests plus runner tests using fake providers; the
  automated suite makes no API or real model calls.

See `README.md`, `data/README.md`, `analysis/METHODOLOGY.md`, and
`analysis/README.md` for the detailed contracts and research limitations.

## Shared data contract

Use UTF-8 JSON Lines (one JSON object per line).

### Runner input

The runner reads records from the prepared dataset files. It sends only the
`question` text plus the fixed prompt instructions to a model. It must not send
`verified_answer`, `reference_trace`, `reasoning_step_count`, `complexity_level`,
or review/provenance metadata. Keep question metadata available locally for later
joining by `question_id`.

### Runner output

Write one record for each attempted question/trial, with these required fields
from `README.md`:

```json
{
  "question_id": "crypto-cbc-1-001",
  "model_identifier": "ollama/qwen3.5:9b",
  "model_response": "Final answer: 0",
  "run_id": "local-smoke-001",
  "trial_number": 1,
  "execution_status": "success"
}
```

For request failures, save `model_response: null` and `execution_status: "error"`;
do not silently drop the attempted trial or mark it incorrect. Keep detailed error
text in metadata/log output that does not contain credentials. Trial identities
must be unique within `(run_id, question_id, model_identifier, trial_number)`.

### Run metadata

Write metadata separately from raw response JSONL. Record at least the run ID,
provider, exact model identifier/tag, input dataset paths and version/hash when
available, selected question IDs, prompt text/version, trial count, supported
settings (and unsupported settings), start/end timestamps, retry policy, and
runner/software version. Never store API keys in outputs, metadata, logs, or Git.

### Providers

Ollama and OpenAI are available as explicit provider choices. OpenAI reads its
key from `OPENAI_API_KEY`; no key is stored in code, output, or metadata. Provider
selection must not change question selection, prompt privacy, output schema, or
evaluator behavior. API calls require separate API billing/credits; no live API
request has been made as part of this implementation.

## Smoke-test selection

Use these six IDs explicitly: one question per proposed difficulty level from each
dataset. This keeps the smoke test stable if dataset ordering changes.

| Dataset | Simple | Intermediate | Complex |
| --- | --- | --- | --- |
| Cryptography | `crypto-cbc-1-001` | `crypto-cbc-2-001` | `crypto-cbc-3-001` |
| GSM8K | `gsm8k-test-0950` | `gsm8k-test-0686` | `gsm8k-test-0643` |

Run one trial per question for the initial smoke test. It checks software flow and
output compatibility only. The full prepared input is 180 records total (90 per
dataset); running both files with one trial yields 180 attempted requests per
model, before any failures or retries.

## Role 2: runner work

1. `tests/test_experiment.py` covers runner behavior using fake providers: explicit
   ID selection across both datasets, prompt privacy, success/error records,
   metadata, trial identities, and OpenAI request/response behavior.
2. `experiment/run.py` implements shared JSONL loading/selection, prompt creation,
   raw response and metadata writing, per-trial error recording, a CLI, an Ollama
   `/api/generate` backend, and an OpenAI Responses API backend, all using Python's
   standard library.
3. `experiment/README.md` documents Ollama and OpenAI setup, smoke/full-run
   commands, output paths, API key handling, and limitations.
4. Validation: all thirteen runner tests and all six dataset tests pass. The full
   44-test suite has four analysis-test failures/errors because Matplotlib is not
   installed in this environment; these failures occur in existing plot-export
   paths. Install project requirements before judging those checks. `python -m
   experiment.run --help` works.
5. Historical local smoke test `local-smoke-002` used `deepseek-r1:14b` and completed
   six requests with no provider-level failures. Four outputs were empty (three
   Cryptography questions and the Complex GSM8K question); two GSM8K outputs were
   non-empty. This exposed an empty-response issue, now corrected: blank provider
   output is recorded as `error` with null response. A regression test covers this.
6. A follow-up run `local-smoke-003` with a 2,048-token limit was manually
   interrupted after the first question also returned empty. Its partial response
   file is not a complete run and has no metadata; do not pass it to evaluation.
   The runner currently does not finalize metadata on Ctrl+C.
7. Historical local smoke test `gemma-smoke-002` completed all six requests with
   `gemma3:27b`; every response was non-empty and there were no request errors.
   A manual spot-check against the currently stored answer labels found all three
   GSM8K answers and two of three toy-cipher answers matched; the Simple cipher
   answer differed. Since labels/questions remain pending human review, this is
   only a software observation, not a research finding. Results are in
   `results/runs/gemma-smoke-002/`.
8. OpenAI is tested only with a fake HTTP transport; no live API request has been
   made. A key is read from `OPENAI_API_KEY`, never persisted in metadata.
9. Runner work is ready for Role 3 to begin against the raw response contract.
   Keep smoke outputs separate from research findings. For any later run, use a
   fresh run ID and preserve exact model/settings metadata.
10. Only run all 180 for research after the team has approved the dataset, rubric,
    prompt, model/settings, trial count, and retry policy.
11. A full run `gemma-full-180-001` attempted 180 requests inside the sandbox; all
    were rejected with `Operation not permitted` before reaching Ollama. Do not
    evaluate this file. Retrying outside the sandbox as `gemma-full-180-002`
    produced eight successful responses before the user stopped it due to the
    observed multi-hour duration. It is incomplete and has no metadata; do not
    evaluate it. The runner currently does not finalize metadata on Ctrl+C.
12. The user updated Ollama to 0.40.19 and downloaded `qwen3.5:9b`. Qwen's first
    six-question run with the model's default thinking behavior and 512 output
    tokens returned empty responses. The runner now exposes Ollama's `think`
    option; with `--no-think`, the 512-token run returned non-empty but apparently
    truncated cryptography explanations. A second smoke run
    `qwen-smoke-003` used `--no-think --max-output-tokens 1024` and completed all
    six selected questions in about 91 seconds with no request errors. Each
    response contained a `Final answer:` line and matched its currently stored
    `verified_answer` (six of six). The records remain pending human review, so
    this is a pipeline observation only. Outputs and metadata are in
    `results/runs/qwen-smoke-003/`. Do not start a full 180-question run until
    the team approves the dataset, model/settings, prompt, scoring/rubric, and
    whether to continue with Qwen; the run would be expected to take roughly
    45 minutes at this smoke-test throughput, though real throughput may vary.
    `qwen3.5:9b` is the sole currently selected model for subsequent project runs.

13. Runner implementation follow-up: the Ollama provider receives `think` only
    when `--think` or `--no-think` is explicitly supplied; default behavior is
    unchanged. The option is captured in run metadata. `done_reason` is not yet
    checked for truncation, so review response completeness before scoring.

14. Current next step: Role 3 can begin implementing a tested evaluator against
    the raw response schema. Coordinate answer normalization and handling of
    incomplete/unscorable responses, then validate the output contract using
    synthetic fixtures. Treat the full Qwen output as a preliminary pipeline
    artifact until the manual review called out in the Role 3 section is done.

15. Added `experiment/run_qwen_full.py` as the dedicated full-run entry point.
    It verifies the two prepared inputs contain exactly 90 Cryptography and 90
    GSM8K questions, then runs each once with `qwen3.5:9b`, temperature 0,
    thinking disabled, and a 1,024-token output limit. It prints per-question
    progress and writes a unique run directory. The preflight and full inference
    run are documented below.

16. Full local run `qwen9b-all-180-20261129T224728Z-6558d6` completed on
    `qwen3.5:9b`: 180 records (90 per dataset), one trial each, 180 non-empty
    responses, and zero provider errors. Initial settings were temperature 0,
    thinking disabled, and 1,024 output tokens. The run took about 53 minutes.
    Fifteen responses lacked the requested `Final answer:` marker and were
    targeted for a higher-token rerun. Do not interpret model accuracy from
    this run before human review of the prepared labels. Files are in
    `results/runs/qwen9b-all-180-20261129T224728Z-6558d6/`.

17. At the user's request, all ten prior `responses.jsonl` files were deleted
    before the full Qwen run. Their `metadata.json` files remain as history. The
    full-run and its targeted repair response JSONL are the only response files
    currently retained.

18. Reran only the 15 incomplete IDs in `qwen9b-repair-15-20261130` with
    `qwen3.5:9b`, `think=false`, temperature 0, and 2,048 output tokens. All 15
    replacement records were merged into the full-run `responses.jsonl` in
    their original positions. Twelve now have a `Final answer:` line. Three
    (`crypto-cbc-1-004`, `crypto-cbc-1-019`, `crypto-cbc-1-021`) still end while
    discussing the ambiguous “P1 onward” wording; Role 3 should treat them as
    incomplete pending question review. See the explicit manual-review gate in
    the Role 3 section below. The prior full response file is
    preserved as `responses.jsonl.before-qwen-repair`; `repair_manifest.json`
    records IDs, settings, and response hashes. The main metadata links the
    manifest and retains the original run settings.

## Hosted pilot extension

The root `run.py` provides `--openai` and `--gemini` shortcuts with default
models and a hidden key prompt via `--api-key`. Both retain provider-default
thinking and sampling. See [hosted pilot commands](experiment/README.md#hosted-pilot-runs).
Run a six-question smoke test for each hosted provider, then collect the full
180 responses per hosted model in separate run directories. Pair with the saved
Qwen pilot by question ID. The current Qwen response and repair artifacts were
left intact.

All 18 runner tests passed, including mocked Gemini HTTP, hosted CLI, and
Ollama CLI compatibility checks. The dedicated Qwen script is unchanged and
its 180-question preflight passed.
The prepared datasets also passed their reproducibility check. Live hosted
requests still require credentials and have not been verified.

The initial Gemini run `gemini-20261130T022725Z-6fecc1` saved 23 successes and
157 HTTP 429 failures. The paced recovery `gemini-20261130T023701Z-91a7d5`
reused those 23 answers and successfully collected the other 157. Use the
recovery run's `responses.jsonl` for evaluation. It has one final answer per
question and its 180 question IDs match the full Qwen pilot. The initial
Gemini run's metadata records the source of the reused answers. Its duplicate
response file, the Gemini smoke test, and the failed OpenAI outputs were removed.

## Role 3: evaluator handoff

The evaluator should consume the runner's raw JSONL and join each record to
question metadata by `question_id`. It should:

**Manual review required before scoring:** inspect `crypto-cbc-1-004`,
`crypto-cbc-1-019`, and `crypto-cbc-1-021` against the prepared question text.
Their “P1 onward” wording appears open-ended, and the model responses do not
reach a final answer even at 2,048 output tokens. Ask the dataset owner to
clarify the intended finite plaintext blocks and verify the expected answers.
Do not guess an answer or mark these responses incorrect; record them as
unscorable until the wording and labels are resolved. The merged full-run file
also contains 165 responses generated with a 1,024-token cap and 15 replacements
generated with a 2,048-token cap, as documented in `repair_manifest.json`.
Treat it as a preliminary pipeline artifact rather than a uniform final study
run.

1. Extract the requested final answer from `model_response`.
2. Normalize numeric GSM8K answers and one-digit hexadecimal cryptography answers
   using explicit, tested rules agreed with the team.
3. Compare against the question's reviewed `verified_answer` and produce Boolean
   `correctness` for successfully evaluated responses.
4. Preserve `execution_status`; failed requests have null correctness and are not
   incorrect answers. Successful but unscorable responses may also have null
   correctness with an explicit reason.
5. Emit the Evaluation → Analysis fields in `README.md`: `run_id`, `question_id`,
   `model_identifier`, `dataset`, `complexity_level`, `trial_number`,
   `execution_status`, `extracted_answer`, `expected_answer`, and `correctness`,
   carrying `reasoning_step_count` when available.
6. Add tests for extraction/normalization, ambiguous or malformed answers,
   incorrect answers, failed requests, and metadata joins. Use synthetic fixtures;
   do not treat smoke-test output as research evidence.

Coordinate schema changes with Roles 2 and 4 before implementing them.

## OpenAI certificate fix and completed pilot (2026-11-29)

`experiment/run.py` now supplements the OpenAI-only SSL context with certifi's
CA bundle; certificate and hostname verification remain enabled. Gemini and
Ollama behavior is unchanged. `requirements.txt` pins certifi, and
`tests/test_experiment.py` checks trust roots and unchanged global settings.
All 21 runner tests passed; `git diff --check` passed.

The user completed `openai-20261130T030741Z-eb026d` (six-question smoke test)
and `openai-20261130T030900Z-829264` (180 unique questions), both with zero
recorded request failures. Responses and metadata are saved in `results/runs/`.
These are unscored development responses. Next: implement answer evaluation
and review dataset labels before reporting accuracy.

## Model comparison CSV (2026-11-29)

Keep `evaluation/export_models_csv.py` and `results/all-models-180.csv` as the
single CSV export workflow. The script selects full 180-question runs and joins
answers by question ID into separate model columns. The output contains 180
unique questions and three models. Three Qwen answers remain blank.

The older exporter, redundant CSVs, and exporter-specific test files are no
longer present. Prior audit entries retain the historical verification record.
Original run JSONL and metadata, datasets, and other project tests are preserved.
See `evaluation/README.md` for usage. Answer scoring remains pending.

## Dataset review work in progress (2026-11-29)

All 90 original toy-cipher prompts contain the phrase “P1 onward”; three saved
Qwen responses interpreted a listed value as applying to further blocks and lack
the requested final-answer marker. Jeheon decided to keep the original dataset
and selected **unscorable with coverage reported** for the three affected Qwen
trials. The earlier, never-published wording draft was discarded. The original
questions, responses, and model comparison output remain unchanged.

`data/review/response_dispositions.csv` records this decision for
`crypto-cbc-1-004`, `crypto-cbc-1-019`, and `crypto-cbc-1-021` in run
`qwen9b-all-180-20261129T224728Z-6558d6`, trial 1, model `ollama/qwen3.5:9b`.
These requests have `execution_status: success`, but their extracted answer and
correctness must be null if an evaluator uses the decision. Do not mark them
incorrect. This is a response-level decision and does not automatically exclude
the question for Gemini or OpenAI. Report planned, scored, and unscorable counts
and use a clearly defined common question set for paired model comparisons.

The comparison exporter does not automatically consume the disposition file;
coordinate evaluator integration with its owner. `data/REVIEW_NOTES.md`
explains the decision and additional GSM8K flags. `data/review_queue.py` and the
180-row queue provide question text and reference evidence for two independent
human reviewers. Reviewer fields remain blank and no question or reference has
been marked human verified. Four tests in `tests/test_review_queue.py` cover
queue construction, the three response dispositions, and overwrite protection.
On Windows with Python 3.13.7, all 59 tests passed and the original pilot
reproduced via `python -m data.prepare --check`.

## Dashboard and documentation update (November 30)

`app.py` now displays the saved, manually cleaned comparison with dataset, model,
and difficulty filters, exact-match rates, coverage, and answer details. It uses
`analysis.compare_models_csv` and does not run models or require API keys. The
README explains installation, the dashboard, and how to reproduce the comparison
in `.local-analysis/`; the original raw export and the manually curated final CSV
are distinct. The cleaning script overwrites its destination by default and does
not reproduce all manual cleanup, so the demo should use the included final CSV.
Added explanatory docstrings and comments across the data, runner, evaluation,
and analysis components without changing their calculations. `tests/test_dashboard.py`
checks the saved summary, filtering, and Qwen unscored responses. AI use is logged
in entry 48. A second pass added comments explaining exact arithmetic, CBC,
selection, exporter coverage, Gemini retries, and the dashboard's shared calculation.
On Windows with Python 3.13, 61 tests passed, the dataset check
passed, and the comparison command reproduced the saved overall figures. A fresh
environment installed from `requirements.txt`, the two dashboard tests passed in
it, and the Streamlit server returned HTTP 200. The CSV
references and step labels are still preliminary. Jeheon should review the changes
and rehearse the dashboard; new model runs remain available only through the CLI.

## AI-agent working instructions

Before doing project work, read this handoff and the relevant component README.
Do not overwrite teammate changes or edit unrelated files. After meaningful work,
update this document with files changed, behavior implemented, commands/checks
run and their outcomes, unresolved limitations, and the next action for the next
person or agent. Update `AI_AUDIT.md` for AI outputs the team relies on; describe
what was actually produced and how it was verified. Never claim tests, review, or
approval that did not happen.
