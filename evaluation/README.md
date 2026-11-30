# Model answer CSV export

Run from the repository root:

```bash
python3 evaluation/export_models_csv.py
```

To regenerate an existing CSV:

```bash
python3 evaluation/export_models_csv.py --force
```

The standalone script uses only Python's standard library. It scans
`results/runs/*/responses.jsonl`, joins answers to the prepared reference files
by `question_id`, and writes `results/all-models-180.csv` with 180 rows.

Columns: `question_id`, `difficulty`, `reference_steps`, `verified_answer`,
followed by one `<full model identifier>_answer` column per model.

Only runs with exactly 180 responses, 180 unique question IDs matching the
reference set, and one model identifier qualify. Short runs, duplicate-ID runs,
and mismatched question sets are reported and skipped. Multiple full runs for
the same model cause an error rather than an arbitrary selection.

Optional flags: `--runs-dir`, `--prepared` (multiple reference JSONL files),
`--output`, and `--force`. Existing output is protected unless `--force` is used.

Answer extraction uses marked final-answer text and removes common Markdown
formatting. Missing answers and request failures become blank cells. It does not
score correctness; raw JSONL files retain full responses and execution metadata.
The current CSV includes OpenAI, Gemini, and Qwen, with three blank Qwen answers
requiring review. Reference answers still await human review.
