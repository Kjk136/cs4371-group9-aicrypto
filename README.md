# CS 4371 Group 9 — AICrypto

Computer System Security research project investigating how LLM accuracy changes
as cryptographic problems require increasing numbers of reasoning steps, compared
with general mathematical reasoning. The hypothesis is that accuracy will generally
decrease as required reasoning steps increase; **it has not been confirmed**.

[GSM8K](https://github.com/openai/grade-school-math) is the mathematical baseline.
A development pilot contains selected GSM8K questions and original toy
cryptography questions. Their answers and step counts still require human review
before use in a study. Local model smoke tests have exercised the runner, but no
approved research experiment has been completed. Synthetic records under `tests/`
are software tests only.

The team selected one local model, `qwen3.5:9b`. Local execution provides an
accessible-use motivation for the project; this single-model study does not
compare hosted providers or measure moderation/access restrictions.

## Implementation status and team responsibilities

| Role | Development location | Implemented | Remaining work |
| --- | --- | --- | --- |
| 1. Dataset Development | `data/` | Reproducible, balanced 180-question development pilot; provisional rubric; source and toy-answer checks | Human review of answers, counts and wording; decide on a study dataset and freeze its rubric and provenance. |
| 2. LLM Integration and Experiment Execution | `experiment/` | JSONL runner, fixed Qwen3.5:9b full-dataset script, prompt separation, response/error records, trial identities, run metadata, mock-provider tests, and six-question smoke run | Use local Ollama `qwen3.5:9b` for project runs; complete evaluator integration. |
| 3. Answer Evaluation | `evaluation/` | Directory documentation | Answer extraction/normalization, verified-answer comparison, correctness, failure propagation, and evaluation tests. |
| 4. Research and Statistical Analysis | `analysis/` | Standalone analysis CLI, validation, accuracy summaries, comparisons, graphs, methodology, and automated tests | Agree on controls/rubric; analyze real results; review limitations; interpret findings and conclusions. |
| 5. Application and Integration | `app.py` | Streamlit shell with selectors, disabled model/run controls, empty table, and labeled placeholders | Connect components, implement experiment controls, display summaries/graphs, and verify end-to-end reproducibility. |

The dashboard does not load data, call models, run experiments, or display analysis
outputs. Standalone analysis consumes already-evaluated records; it does not score
answers. All five members must document their actual AI usage and verification.

## Architecture and repository

```text
Dataset → LLM Experiment Runner → Answer Evaluation → Statistical Analysis → Dashboard
```

The development datasets, local-model runner, dashboard shell, and standalone
analysis are implemented. The evaluator and pipeline integration remain pending.

```text
app.py                         Streamlit dashboard shell
analysis/analyze.py            JSONL validation, summaries, comparisons, exports, CLI
analysis/plots.py              Static PNG graphs
analysis/README.md             Analysis behavior and output schema
analysis/METHODOLOGY.md         Proposed study design and limitations
analysis/FINDINGS.md            Findings pending real experiments
data/prepare.py                Offline dataset builder and provisional step rubric
data/source/                   Pinned GSM8K test split and license
data/prepared/                 Development-only JSONL datasets and manifest
data/README.md                 Provenance, limitations, review and integration
ARCHAEOLOGY.md                 Research lineage and source verification guide
experiment/                    LLM Integration and Experiment Execution
experiment/run.py              JSONL runner with Ollama/OpenAI backends and CLI
experiment/run_qwen_full.py    Preflighted 180-question Qwen3.5:9b run
evaluation/                    Answer Evaluation
results/                       Raw Qwen run responses and metadata; not evaluated research results
tests/test_analysis.py         Statistical analysis tests
tests/test_dataset.py          Dataset preparation and toy-cipher tests
tests/test_experiment.py       Runner tests using fake Ollama/OpenAI providers
tests/fixtures/                Explicitly synthetic evaluated records
requirements.txt               Streamlit and Matplotlib
AI_AUDIT.md                     Official team AI audit
AI_AUDIT_Template_Fall2026.docx  Instructor's original, unmodified reference template
.env.example                   OpenAI environment-variable example; not loaded automatically
.gitignore                     Environments, caches, local output, and secrets
```

## Setup and dashboard launch

Use Python 3.13 or 3.14. From the repository root, install into a virtual environment.
No API key or `.env` file is needed for the dashboard or analysis.

**Windows (PowerShell):**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Use `py -3.14 -m venv .venv` if Python 3.14 is installed instead. Optional
activation: `.\.venv\Scripts\Activate.ps1`. If PowerShell blocks
activation, the direct executable commands above still work without policy changes.

**Linux (bash):**

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

Install the distribution's Python venv support if necessary. Open
`http://127.0.0.1:8501`; stop with Ctrl+C. Streamlit's optional email prompt can be
skipped by pressing Enter. Run `deactivate` to leave an activated environment.
Windows is verified; Linux instructions have not been executed here.

## Run analysis and tests

After Answer Evaluation provides a real JSONL file, run:

```powershell
.\.venv\Scripts\python.exe -m analysis.analyze results/evaluated.jsonl --output-dir results/analysis-run-001
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On Linux or in an activated environment, replace the executable with `python`.
`results/evaluated.jsonl` is an expected future input, not an included file.
Add `--run-id RUN_ID` if the input contains multiple runs. Output directories must
be new or empty; existing reports are not overwritten. Use `--help` for CLI options.

To verify the prepared development datasets, run:

```powershell
.\.venv\Scripts\python.exe -m data.prepare --check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_dataset.py -v
```

See [data/README.md](data/README.md) before using these records. Their source
answers and automatically assigned step counts are provisional, not independently
human-verified. The pilot should not be used as a main study without review and
an agreed design.

An optional **synthetic software check**, separate from research output:

```powershell
.\.venv\Scripts\python.exe -m analysis.analyze tests/fixtures/synthetic_evaluated.jsonl --output-dir .local-analysis/synthetic-check
```

The analysis exports `summary.json`, `summary.csv`, `comparisons.csv`, and seven
PNG graphs. Accuracy weights questions equally within each model by first averaging
repeated trials. It reports unique questions, question/model pairs, and trial counts
separately. Failures and unevaluated responses are excluded from answer accuracy
and counted separately. Empty denominators produce JSON null / CSV blank, not zero.
The output is descriptive; no significance test or hypothesis confirmation is made.
See [analysis/README.md](analysis/README.md) for schema, diagnostics, and exit codes.

## Component interfaces

Use UTF-8 JSON Lines: one object per line. The runner input and raw-response
interface are implemented; prepared development records include additional
provenance and review fields. The evaluated-result interface is enforced by the
analysis component. Coordinate any field or meaning changes across roles.

| Boundary | Required fields / behavior |
| --- | --- |
| Dataset → Runner | `question_id` (globally unique string), `dataset` (`GSM8K` or `Cryptography`), `question` (string), `verified_answer` (string), `reasoning_step_count` (positive integer), `complexity_level` (`Simple`, `Intermediate`, `Complex`). |
| Runner → Evaluation | `question_id`, `model_identifier` (model/version string), `model_response` (string or null), `run_id` (nonempty string), `trial_number` (positive integer), `execution_status` (`success` or `error`). |
| Evaluation → Analysis | Join question metadata with runner output. Include `run_id`, `question_id`, `model_identifier`, `dataset`, `complexity_level`, `trial_number`, `execution_status`, `extracted_answer` (string or null), `expected_answer` (nonempty string), and `correctness` (Boolean or null). Carry `reasoning_step_count` when available (positive integer or null). |
| Analysis → Dashboard | Read `summary.json`: versioned metadata, diagnostics, `overall`, grouped summary arrays, and signed percentage-point `comparisons`; or use the exported CSV/PNG files. Field details are in `analysis/README.md`. |

`All` is a UI filter, not a dataset classification. Reference answers, source
solutions, traces, counts, and difficulty labels must not enter model prompts.
A failed request has `execution_status: "error"` and
`correctness: null`; an incorrect evaluated response has `execution_status: "success"`
and `correctness: false`. Successful but unevaluated responses use null correctness.
Analysis never derives correctness from answer text.

Each run must use one frozen configuration per model, dataset version, and scoring
rubric. Keep prompts, settings, timestamps, retry/error details, and software/data
versions in run metadata maintained by the runner. Trial identities must be unique
within `(run_id, question_id, model_identifier, trial_number)`. Analysis rejects
all copies of duplicate identities and all rows with conflicting question metadata.
Missing fields are reported rather than silently guessed. Missing step counts can
be filled from consistent metadata for the same question in the selected run.

## Research plan and references

The [methodology](analysis/METHODOLOGY.md) documents variables, controls, sampling
recommendations, a proposed complexity rubric, accuracy definitions, contamination
risks, and limitations. [Findings](analysis/FINDINGS.md) remain pending experiments.

**Original paper:** Yu Wang et al.,
[AICrypto: A Comprehensive Benchmark For Evaluating Cryptography Capabilities of Large Language Models](https://arxiv.org/abs/2507.09580v1),
arXiv:2507.09580v1, July 13, 2025. The original version is used for citation evidence.

The two additional scholarly relationships were checked against the papers:

| Requirement | Reference | Verified evidence and relevance |
| --- | --- | --- |
| Foundational predecessor | Sumith Kulal et al., [SPoC: Search-based Pseudocode to Code](https://proceedings.neurips.cc/paper_files/paper/2019/hash/7298332f04ac004a0ca44cc69ecf6f6b-Abstract.html), NeurIPS 2019. | [AICrypto v1](https://arxiv.org/html/2507.09580v1#S3.SS3), §3.3 and References, explicitly cites SPoC when describing its pass@k-style, three-attempt CTF metric. [SPoC](https://arxiv.org/html/1906.04908) §6 measures synthesis success within a trial budget. The procedures are related, not identical. |
| Subsequent paper building upon AICrypto | Baicheng Chen et al., [CREBench: Evaluating Large Language Models in Cryptographic Binary Reverse Engineering](https://arxiv.org/html/2604.03750v1), arXiv:2604.03750v1, April 4, 2026. | CREBench §4.1 explicitly follows Wang et al. (2025a) for its ReAct-style agent framework; its References identifies that citation as AICrypto, arXiv:2507.09580. It applies the framework to cryptographic binary reverse engineering with graded difficulty and intermediate tasks. This is direct methodological reuse, not just a related-work citation. |

Codex checked both relationships against the linked papers. On 2026-11-29 Jeheon
verified the AICrypto and CREBench citation passages and SPoC's metric. The
additional CREBench scope and subtask details in [ARCHAEOLOGY.md](ARCHAEOLOGY.md)
still need human review. Cybench remains useful
related work, but its citation does not itself establish direct design influence.
The methodology also cites [Zhang et al. (2024), A Careful Examination of Large
Language Model Performance on Grade School Arithmetic](https://arxiv.org/html/2405.00332v1)
for GSM8K exposure/overfitting concerns. That paper is supporting context, not one
of the two required AICrypto citation relationships.

## Verification

- Initial scaffold: dependency check, Streamlit AppTest across all eight selector
  combinations, and local HTTP launch/health checks passed on Windows.
- Kyle J. Kronk manually launched the dashboard after skipping Streamlit's optional
  email prompt.
- Statistical component: 27 automated tests passed on Windows with Python 3.14.3,
  Streamlit 1.67.0, and Matplotlib 3.11.2. Tests cover arithmetic, repetitions,
  failure/invalid input handling, exports, and CLI behavior. See `tests/README.md`.
- Dataset development: six automated tests check source integrity and selection,
  exact annotated arithmetic, generated file reproduction, and independently
  calculated toy-cipher answers. Human review is still pending.
- On 2026-11-28, all 33 analysis and dataset tests passed on Windows with Python
  3.13.7 and the declared dependencies installed in `.venv`.
- Real experiment correctness, Linux installation, and integrated operation remain
  unverified. Dependency versions are pinned directly; transitive packages are
  not locked. Final experimental reproducibility requires environment/run records.

## Contributing

Start an individual feature branch from the agreed shared base, for example
`git switch -c person3/answer-evaluation`. Work in the assigned component, coordinate
contract changes, run relevant tests, and update documentation. Record AI use in
`AI_AUDIT.md`; use the original Word template as a reference.
Review `git status` and `git diff` before staging. Use the team's pull-request review
process for integration. Keep credentials, virtual environments, caches, and local
outputs out of version control; `.env.example` contains placeholders only.

## Final submission checklist

- [ ] Public GitHub repository.
- [ ] Clean, formatted, and commented code.
- [ ] Clear installation and execution instructions.
- [ ] Documentation of working and nonworking functionality.
- [ ] Two additional scholarly papers with verified citation relationships to AICrypto: a foundational predecessor and a subsequent paper building upon it (evidence above; final team review pending).
- [ ] All necessary testing and demonstration data.
- [ ] Reproducible experimental results.
- [ ] Complete `AI_AUDIT.md` covering all five members.
- [ ] Live demonstration no longer than 15 minutes.
- [ ] All five members explain their contributions.
- [ ] No PowerPoint or slides.
- [ ] Discussion of failures and lessons learned.
