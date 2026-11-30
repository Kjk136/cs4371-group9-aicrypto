# LLM integration and experiment execution

`run.py` implements the Role 2 runner for Ollama, the OpenAI Responses API,
and the Gemini Developer API. All three use the same question selection,
prompt, raw-response schema, and run-metadata handling.

## Requirements

- Python 3.13 or later.
- For Ollama: Ollama installed and running locally, with the selected model
  already downloaded. The team's currently selected model is `qwen3.5:9b`.
- For OpenAI: an API key with API billing or credits configured. ChatGPT Plus
  does not include API usage. API calls may incur charges.
- For Gemini: a Gemini Developer API key and sufficient quota for the chosen
  model.
- No additional Python package is required. The backends use Python's standard
  library for HTTP requests.

## Six-question smoke test

Run from the repository root:

```bash
python -m experiment.run --provider ollama --model qwen3.5:9b --no-think --max-output-tokens 1024 --smoke-test --run-id qwen-smoke-next
```

The smoke test selects one Simple, Intermediate, and Complex question from each
prepared dataset using explicit IDs. It writes `responses.jsonl` and
`metadata.json` under `results/runs/qwen-smoke-next/`. Choose a new run ID for
each run because existing output is never overwritten.

The prepared questions remain marked `pending_human_review`. This smoke test is
for software and pipeline checking only; its responses are not research findings.

## Hosted pilot runs

From the repository root, choose the provider and enter its API key at the
hidden prompt. These commands each run all 180 prepared pilot questions.

```bash
python3 run.py --openai --api-key
python3 run.py --gemini --api-key
```

The shortcuts select `gpt-6.1-terra` or `gemini-3.5-flash-lite` and set a
4,096-token output limit. Both retain provider-default thinking and sampling.
Use `--model MODEL_ID` to choose a different model. Add `--smoke-test` for the
six-question check:

```bash
python3 run.py --openai --api-key --smoke-test
python3 run.py --gemini --api-key --smoke-test
```

The CLI also accepts `--api-key KEY` (or `--api KEY`). Use the prompt to keep
the key out of shell history and process arguments. If you omit `--api-key`,
the runner reads `OPENAI_API_KEY` or `GEMINI_API_KEY` from the environment.
Existing `python -m experiment.run --provider ... --model ...` commands also
work.

Check `metadata.json` for request failures and `responses.jsonl` for complete
final answers in the generated `results/runs/` directories. Pair the hosted
runs with the saved Qwen pilot by question ID.

### Resume a Gemini run after rate limiting

Gemini defaults to 12 requests per minute, with at least five seconds between
request starts. Use `--requests-per-minute` to match your project's available
capacity. On HTTP 429 the runner waits and retries the same question twice,
using the provider's `Retry-After` header when it asks for a longer wait. If
both retries fail, it saves the progress and stops.

```bash
python3 run.py --gemini --api-key --resume-from results/runs/PRIOR_GEMINI_RUN
```

Use the same model, datasets, and inference settings as the previous run.
The new run includes the saved successes and requests the remaining questions.
If quota blocks the new run, use its output directory as the next resume source
after quota is available. The original files stay in their existing directories.

## Full prepared-data run

Run the dedicated script to preflight both datasets, then send all 180 records
(90 Cryptography and 90 GSM8K) once to `qwen3.5:9b`:

```bash
python -m experiment.run_qwen_full --check-only
python -m experiment.run_qwen_full
```

The script fixes the provider, model, temperature (`0`), thinking mode (`off`),
output limit (1,024 tokens), and one trial per question. It checks that each
prepared dataset contains exactly 90 records before contacting Ollama. It prints
per-question progress, writes results under a unique `results/runs/` directory,
and accepts an optional `--run-id` if you want to choose the directory name.
Existing output is never overwritten. The generic runner remains available for
custom subsets and settings.

## Behavior and output

- The model receives only the fixed instructions and question text. Answer keys,
  reference traces, step counts, complexity labels, and review/provenance metadata
  are kept out of prompts.
- One JSON object is written per attempted question/trial. Successful and failed
  attempts use the runner-to-evaluator fields defined in the root README.
- Request failures are recorded with a null response and `execution_status` set
  to `error`; the runner continues with later trials.
- Empty/whitespace-only provider responses are treated as errors, because they
  cannot be scored as model answers.
- Run metadata records model/provider, input file hashes, selected question IDs,
  prompt, settings, timestamps, retry policy, attempt count, and failure details.
- API keys are read from environment variables and are not written to response
  files or metadata.
- Existing response or metadata files are not overwritten. Detailed outputs may
  contain model responses; review them before sharing.

Use `python -m experiment.run --help` to see the command-line options. The runner
does not evaluate answers or calculate accuracy; pass its raw JSONL output to
Role 3's evaluator.
