# AICrypto · CS 4371 Group 9

Do language models get less accurate when a cryptography problem takes more steps to solve? We’re testing that idea on a small set of toy cipher problems, with GSM8K grade-school math problems as a baseline. The pilot has 180 questions, split evenly between the two datasets. Each dataset has 30 Simple, 30 Intermediate, and 30 Complex questions. The labels come from a provisional step-count rubric. [Dataset and rubric](data/README.md)

## Setup and demonstration

Clone the repository and create a Python environment. Python 3.13 was used for the checks below. On Windows in PowerShell:

```powershell
git clone https://github.com/Kjk136/cs4371-group9-aicrypto.git
cd cs4371-group9-aicrypto
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Open `http://127.0.0.1:8501`. Filter by dataset, model, and difficulty to inspect saved answers, exact-match rates, and coverage. The dashboard reads the included comparison data and does not call an API or launch experiments. Stop the server with Ctrl+C. On macOS or Linux, create and activate an environment with `python3 -m venv .venv` and `source .venv/bin/activate`, install with `python -m pip install -r requirements.txt`, and use `python` in place of the Windows interpreter path in these commands.

To reproduce the comparison tables and charts without changing the checked-in results or calling a model, run:

```powershell
.\.venv\Scripts\python.exe -m analysis.compare_models_csv --output-dir .local-analysis/demo-comparison
```

The command reads `results/all-models-180-final.csv` and writes two CSV tables and three PNG charts in `.local-analysis/demo-comparison/`. That folder is ignored by Git. The dashboard and comparison both use exact string matching after trimming whitespace; blank answers are unscored and excluded from the match-rate denominator. This is an answer comparison, not a semantic evaluation or statistical significance test.

## What we have so far

We ran the same 180 questions through Qwen 3.5 9B locally and through the Gemini and OpenAI APIs. The raw CSV puts the three models’ extracted answers next to the reference answer for each question. The cleaned CSV is the input to the exact-match comparison. [Raw answers](results/all-models-180.csv) · [Cleaned answers](results/all-models-180-final.csv) · [Comparison tables and plots](results/model-comparison)

| Model | Where it ran | Extracted final answers | Answers in cleaned comparison |
| --- | --- | ---: | ---: |
| Qwen 3.5 9B | Local Ollama | 177 / 180 | 177 / 180 |
| Gemini 3.5 Flash-Lite | Gemini API | 180 / 180 | 180 / 180 |
| GPT-6.1 Terra | OpenAI Responses API | 180 / 180 | 174 / 180 |

The team marked three Qwen responses as unscorable after they stopped without a final answer on cipher questions that use the phrase “P1 onward.” The Qwen repair run also used a higher output limit on 15 questions. The cleaning script left six OpenAI answers blank. The comparison reports exact matches among nonblank answers and shows coverage separately. The reference answers and step counts are still under review, so treat these numbers as preliminary. [Dataset review notes](data/REVIEW_NOTES.md) · [Model summary](results/model-comparison/model_summary.csv)

Both saved CSVs can be opened in a spreadsheet. The exporter rebuilds the **raw** CSV from the checked-in runs without calling model APIs; the final CSV also contains manual cleanup and cannot be reproduced solely by the exporter or the cleaning script. In particular, the cleaning script's default output path is the checked-in final CSV, so use a separate output path if experimenting with that script. [Exporter details](evaluation/README.md)

### Collect new responses

For Qwen, start Ollama and make sure `qwen3.5:9b` is available locally. For a hosted model, choose a provider and paste its API key when the terminal prompts you. Use `--smoke-test` to try six hosted questions or `--check-only` to validate Qwen’s inputs.

Remove `--check-only` or `--smoke-test` to run all 180 questions. The runner saves responses and metadata in a fresh folder under `results/runs/`. Gemini spaces out requests and can resume from a partial run. [Runner options and resume instructions](experiment/README.md)

### Check the code or try the analysis

```bash
python -m data.prepare --check
python -m unittest discover -s tests -v
python -m analysis.analyze tests/fixtures/synthetic_evaluated.jsonl --output-dir .local-analysis/synthetic-check
```

The example uses test data to exercise the analysis. Once scored JSONL is available, pass its path to the same command and choose a new output directory. Add `--run-id RUN_ID` if the input includes multiple runs. The CLI writes JSON and CSV summaries and seven PNG plots. It averages repeated trials within each question and model, and reports failed and unscored trials separately from accuracy. [Analysis guide](analysis/README.md) · [Methodology](analysis/METHODOLOGY.md) · [Findings](analysis/FINDINGS.md)

## How the pieces fit together

- **Data** lives in `data/`. The builder recreates the pilot from a pinned GSM8K test split and the toy cipher generator.
- **Experiment runs** are handled by `experiment/`. The model receives the prompt and the question text. Answer keys, step counts, and difficulty labels stay in the dataset.
- **Evaluation** lives in `evaluation/`. The CSV exporter extracts answers and joins them by question ID. The cleaned CSV supports the pilot comparison, and a full evaluator that emits scored JSONL is still pending.
- **Analysis** lives in `analysis/`. The CSV comparison reports coverage and exact matches. The general CLI reads scored JSONL and produces summaries and plots for future dashboard integration.
- **Dashboard** in `app.py` displays the included cleaned answers and uses the same exact-match calculation as the CSV comparison. It does not start experiment runs.

### Component interfaces

The dataset, runner, and evaluator exchange UTF-8 JSON Lines, with one object per line. Keep metadata alongside each run so the prompt, settings, timestamps, input hashes, and retry behavior can be traced.

| From → To             | Data passed between components                                                                                                                                                                                                                                                                            |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dataset → Runner      | `question_id`, `dataset` (`GSM8K` or `Cryptography`), `question`, `verified_answer`, positive integer `reasoning_step_count`, and `complexity_level` (`Simple`, `Intermediate`, or `Complex`). Question IDs are globally unique.                                                                          |
| Runner → Evaluation   | `question_id`, `model_identifier`, `model_response` (string or null), `run_id`, `trial_number` (positive integer), and `execution_status` (`success` or `error`).                                                                                                                                         |
| Evaluation → Analysis | Join on `question_id`. Pass `run_id`, `question_id`, `model_identifier`, `dataset`, `complexity_level`, `trial_number`, `execution_status`, `extracted_answer` (string or null), `expected_answer` (nonempty string), and `correctness` (Boolean or null). Include `reasoning_step_count` when available. |
| Comparison → Dashboard | The dashboard reads the cleaned CSV and uses the comparison module to calculate coverage and exact-match summaries.                                                                                                                                                                                |

A trial is identified by `(run_id, question_id, model_identifier, trial_number)`. Use a null correctness value for failed requests and unscored answers. A scored, incorrect answer has `correctness: false`. [Analysis schema and diagnostics](analysis/README.md)

## Research background

This project started with Yu Wang et al.’s 2025 AICrypto benchmark. We took the idea of evaluating cryptography reasoning and narrowed it to a small pilot where the reference steps can be counted. [AICrypto, arXiv:2507.09580v1](https://arxiv.org/abs/2507.09580v1)

- **Earlier work.** AICrypto §3.3 cites Kulal et al.’s SPoC paper when describing its pass@k-style CTF metric. SPoC §6 measures program synthesis success within a trial budget. [SPoC, NeurIPS 2019](https://proceedings.neurips.cc/paper_files/paper/2019/hash/7298332f04ac004a0ca44cc69ecf6f6b-Abstract.html) · [AICrypto §3.3](https://arxiv.org/html/2507.09580v1#S3.SS3)
- **Follow-on work.** Chen et al.’s CREBench §4.1 follows AICrypto’s ReAct-style agent framework and applies it to cryptographic binary reverse engineering. [CREBench, arXiv:2604.03750v1](https://arxiv.org/html/2604.03750v1)

Jeheon verified the citation passages in AICrypto and CREBench and checked how SPoC measures synthesis success. The remaining CREBench scope and subtask details still need review. [Research lineage](ARCHAEOLOGY.md)
