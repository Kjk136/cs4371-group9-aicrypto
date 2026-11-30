# LLM integration and experiment execution

`run.py` implements the Role 2 runner with local Ollama and OpenAI Responses API
backends. Both providers use the same question selection, prompt, raw-response
schema, and run-metadata handling.

## Requirements

- Python 3.13 or later.
- For Ollama: Ollama installed and running locally, with the selected model
  already downloaded. The team's currently selected model is `qwen3.5:9b`.
- For OpenAI: an API key with API billing/credits configured, supplied through
  the `OPENAI_API_KEY` environment variable. ChatGPT Plus does not include API
  usage. API calls may incur charges.
- No additional Python package is required; both backends use Python's standard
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

## OpenAI API provider

The key must be set in the environment; never put it in source code, a command
argument, run metadata, or Git. In zsh, enter it without echoing it into the
terminal:

```zsh
read -s "OPENAI_API_KEY?Enter OpenAI API key: "
export OPENAI_API_KEY
echo
```

The OpenAI provider remains in the runner, but current project runs use local
Ollama `qwen3.5:9b` only. Do not use another model/provider for project runs
unless the team changes this decision. If the team later authorizes an API
provider, use the following command with a team-approved model ID:

```bash
python -m experiment.run --provider openai --model MODEL_ID --smoke-test --run-id openai-smoke-001
```

Replace `MODEL_ID` with the exact model ID selected for the study. The runner
uses the OpenAI Responses API. It omits temperature unless `--temperature` is
provided, since supported sampling settings vary by model. The chosen model must
support the requested output-token setting. Verify current model access and API
costs in the OpenAI API Platform before running; API billing is separate from
ChatGPT subscriptions.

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
