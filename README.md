# AICrypto · CS 4371 Group 9

Do language models get less accurate when a cryptography problem takes more steps to solve? We’re testing that idea on a small set of toy cipher problems, with GSM8K grade-school math problems as a baseline. The pilot has 180 questions, split evenly between the two datasets. Each dataset has 30 Simple, 30 Intermediate, and 30 Complex questions. The labels come from a provisional step-count rubric. [Dataset and rubric](data/README.md)

## Clone and run

You’ll need Git and Python 3.13 or 3.14. You can launch the dashboard and inspect the saved comparison without an API key or a local model.

### macOS and Linux

```bash
git clone https://github.com/Kjk136/cs4371-group9-aicrypto.git
cd cs4371-group9-aicrypto
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

### Windows PowerShell

```powershell
git clone https://github.com/Kjk136/cs4371-group9-aicrypto.git
cd cs4371-group9-aicrypto
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

If you installed Python 3.14 on Windows, use `py -3.14` to create the environment. Open [localhost:8501](http://127.0.0.1:8501) in your browser and press Ctrl+C in the terminal to stop the server. The project runs directly from source. For a Streamlit host, use `app.py` as the entry point and install dependencies from `requirements.txt`.

Filter by dataset, model, or difficulty to inspect saved answers, exact-match rates, and coverage. The dashboard and comparison both trim whitespace before matching answers. Blank answers remain unscored.

## What works in this version

| Component | Available now | Still pending |
| --- | --- | --- |
| Dataset | Rebuild and verify the 180-question pilot offline. | Human review of question wording, reference answers, and step counts. |
| Experiment runner | Collect Qwen responses through local Ollama or use the Gemini and OpenAI APIs. Gemini supports pacing and resuming a partial run. | Running experiments from the dashboard. |
| Evaluation and analysis | Export final answers to CSV, clean the comparison input, and generate coverage and exact-match summaries and plots. | A full evaluator that writes scored JSONL using a reviewed answer key. |
| Streamlit dashboard | Browse saved answers and filter comparison tables and charts by dataset, model, and difficulty. | New model runs are launched from the CLI. |

## What we have so far

The [class report](report/report.md) walks through the methods, charts, results, and discussion.

We ran the same 180 questions through Qwen 3.5 9B locally and through the Gemini and OpenAI APIs. The raw CSV puts the three models’ extracted answers next to the reference answer for each question. The cleaned CSV is the input to the exact-match comparison. [Raw answers](results/all-models-180.csv) · [Cleaned answers](results/all-models-180-final.csv) · [Comparison tables and plots](results/model-comparison)

| Model | Where it ran | Extracted final answers | Answers in cleaned comparison |
| --- | --- | ---: | ---: |
| Qwen 3.5 9B | Local Ollama | 177 / 180 | 177 / 180 |
| Gemini 3.5 Flash-Lite | Gemini API | 180 / 180 | 180 / 180 |
| GPT-6.1 Terra | OpenAI Responses API | 180 / 180 | 174 / 180 |

The team marked three Qwen responses as unscorable after they stopped without a final answer on cipher questions that use the phrase “P1 onward.” The Qwen repair run also used a higher output limit on 15 questions. The cleaning script left six OpenAI answers blank. The comparison reports exact matches among nonblank answers and shows coverage separately. The reference answers and step counts are still under review, so treat these numbers as preliminary. [Dataset review notes](data/REVIEW_NOTES.md) · [Model summary](results/model-comparison/model_summary.csv)

The saved CSVs are ready to open in a spreadsheet. To rebuild the raw export and regenerate the published comparison from the checked-in cleaned CSV, run these commands from the repository root. They read saved files and make zero model API calls. On Windows, replace `python` with `.\.venv\Scripts\python.exe`. [Exporter details](evaluation/README.md)

```bash
python evaluation/export_models_csv.py --output .local-analysis/model-answers.csv
python -m analysis.compare_models_csv --input results/all-models-180-final.csv --output-dir .local-analysis/model-comparison
```

The comparison writes two CSV tables and three PNG charts to the Git-ignored `.local-analysis/` directory. The checked-in cleaned CSV includes manual edits across models. The cleaning script handles the OpenAI column only. If you run it separately, pass a new output path to keep the checked-in comparison input.

### Collect new responses

For Qwen, start Ollama and make sure `qwen3.5:9b` is available locally. For a hosted model, choose a provider and paste its API key when the terminal prompts you. Use `--smoke-test` to try six hosted questions or `--check-only` to validate Qwen’s inputs.

```bash
python -m experiment.run_qwen_full --check-only
python run.py --gemini --api-key --smoke-test
python run.py --openai --api-key --smoke-test
```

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

## Research lineage

This project started with Yu Wang et al.’s 2025 AICrypto benchmark. We took the idea of evaluating cryptography reasoning and narrowed it to a small pilot where the reference steps can be counted. [AICrypto, arXiv:2507.09580v1](https://arxiv.org/abs/2507.09580v1)

- **Foundational study.** Sumith Kulal et al., *SPoC: Search-based Pseudocode to Code* (NeurIPS 2019). SPoC §6 measures how often a system generates a working program within a fixed trial budget. AICrypto v1 §3.3 cites SPoC when it introduces its own metric, which counts a capture-the-flag challenge as solved if any of three independent attempts succeeds. [NeurIPS paper record](https://proceedings.neurips.cc/paper_files/paper/2019/hash/7298332f04ac004a0ca44cc69ecf6f6b-Abstract.html) · [SPoC §6](https://arxiv.org/html/1906.04908#S6) · [AICrypto v1 §3.3](https://arxiv.org/html/2507.09580v1#S3.SS3)
- **Later study.** Baicheng Chen et al., *CREBench: Evaluating Large Language Models in Cryptographic Binary Reverse Engineering* (2026). CREBench §4.1 explicitly follows Wang et al. (2025a) in adopting a ReAct-style agent framework, and its references identify that work as AICrypto, arXiv:2507.09580. CREBench applies the framework to binary reverse engineering and scores intermediate subtasks to capture partial progress. [CREBench paper](https://arxiv.org/abs/2604.03750v1) · [CREBench §4.1 and references](https://arxiv.org/html/2604.03750v1#S4.SS1)

Jeheon verified the citation passages in AICrypto and CREBench and checked how SPoC measures synthesis success. The paper links above let readers check both relationships directly. [Research notes](ARCHAEOLOGY.md) · [AI verification log](AI_AUDIT.md)
