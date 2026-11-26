# Research and statistical analysis

Run commands, architecture, team responsibilities, and shared inputs are documented
in the [root README](../README.md). The CLI consumes evaluated JSONL records only.
It performs no API calls, dataset preparation, or answer evaluation.

## Input handling

Each record must follow the Evaluation → Analysis interface in the root README.
`run_id`, `trial_number`, and `execution_status` are required to distinguish requests
from questions. `reasoning_step_count` is optional. Extra fields are ignored.
Boolean scores must be JSON true/false, not strings or integers.

Invalid JSON, non-object records, missing fields, invalid types/labels, and failed
requests with non-null scores are excluded with diagnostics. Diagnostic record
numbers count nonblank input lines from 1; malformed JSON messages also give the
physical line number. No answer text is exported in diagnostic messages.

Duplicate trial identities are ambiguous: all copies are excluded, even if
identical. Conflicting dataset, complexity, expected answer, or known step counts
for one question ID exclude all of that question's rows. A single consistent known
step count is shared across that question's models/trials; wholly missing counts
are omitted only from exact-step summaries. Unknown step counts are never treated
as zero. Missing request records cannot be detected without a planned-run manifest.

The CLI analyzes one run at a time. With multiple runs, `--run-id` is required.
Structurally valid records from other runs are counted as ignored. Schema-invalid
records anywhere in the file are still reported. Run metadata must describe a
fixed configuration and rubric; changes require a new run ID.

## Output schema version 1.0

`summary.json` is the primary dashboard interface. Top-level fields:

- `schema_version`, `run_id`, `accuracy_method`, and `status` (`ok`, `empty`, or
  `partial` if records were rejected). `ok` means accepted records exist, not that
  any answer was correct or that all planned requests are present.
- `source`: input filename and SHA-256 hash (CLI only).
- `diagnostics`: input/accepted/rejected counts, ignored other-run count, missing
  step-count question/model pairs, and record-number/reason issues.
- `warnings`: limitations to show alongside the report.
- `overall`: one summary object.
- Grouped arrays: `by_model`, `by_dataset`, `by_complexity`, `by_model_dataset`,
  `by_model_dataset_complexity`, `by_reasoning_step_count`, and
  `by_model_dataset_step_count`. Each row has its grouping fields and the metrics
  below. Absent groups are omitted, not assigned zero accuracy.
- `comparisons`: complexity changes (pooled and within model/dataset), and
  Cryptography-minus-GSM8K comparisons (pooled and within model/complexity).
  Null grouping fields mean pooled context. Each comparison includes `from`, `to`,
  `comparison_field`, `difference_pp`, both accuracies, and both sample sizes in
  questions, question/model pairs, and scored trials. A missing denominator gives
  null difference. Negative values indicate lower accuracy in the `to` group.

| Metric | Meaning |
| --- | --- |
| `accuracy` | Mean of within-question/model scored-trial accuracies, from 0 to 1; null if none are scored. |
| `trial_accuracy` | Correct scored trials / all scored trials; diagnostic, not the primary metric. |
| `question_count`, `scored_question_count` | Distinct observed questions, and those with any scored trial. |
| `question_model_count`, `scored_question_model_count` | Observed pairs, and pairs contributing to primary accuracy. |
| `trial_count`, `scored_count`, `correct_count`, `incorrect_count` | Accepted trials, scored trials, correct trials, incorrect trials. |
| `failed_count` | Accepted request errors; excluded from accuracy. |
| `unevaluated_count` | Successful requests with null correctness; excluded from accuracy. |
| `unscored_count` | Failed plus unevaluated trials. |

`correct_count / scored_count` gives `trial_accuracy`, which can differ from
`accuracy` when repetitions differ. Counts of question/model pairs are not counts
of independent questions. All-model statistics weight observed pairs equally;
use stratified results for comparisons and report coverage differences.

`summary.csv` contains the same metrics in a long table with a `grouping` column.
`comparisons.csv` contains signed percentage-point differences. JSON null is an
empty CSV cell. Seven PNG graphs cover overall, model, dataset, complexity,
model/dataset/complexity, exact steps within model/dataset, and complexity differences.
Graphs show sample sizes, run ID, and rejected-record counts. Empty reports generate
explicit no-data graphs. Local synthetic output belongs in ignored `.local-analysis/`
or an OS temporary directory, never `results/`.

## CLI and Python use

`python -m analysis.analyze INPUT.jsonl --output-dir NEW_DIRECTORY [--run-id RUN_ID]`

Exit codes: **0** = report written with no rejected records (including empty input);
**1** = partial report written, inspect rejected-record diagnostics;
**2** = input/output/configuration error. Use a new output directory after a failed
export; partial files may remain if a write fails. Existing nonempty directories
are never overwritten. Empty input and all-failed input have no meaningful accuracy.

For future integration, `analyze_records(records, run_id=None)` in `analysis.analyze`
accepts a list of dictionaries and returns the report without file writes.
`load_jsonl(path)` loads records, and `export_report(report, output_dir)` writes
summaries and graphs. Dashboard wiring is reserved for Application and Integration.

See [METHODOLOGY.md](METHODOLOGY.md) for calculations and study design, and
[FINDINGS.md](FINDINGS.md) for the pending research interpretation.
