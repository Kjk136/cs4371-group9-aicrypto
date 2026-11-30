# Dataset development

`prepared/` contains a **development-only pilot**, not a completed or human-verified
research dataset. It contains 90 GSM8K questions and 90 original toy cryptography
questions, with 30 per dataset in each proposed complexity category. No model runs
or experimental results are included. Every record is marked
`pending_human_review`; do not treat its `verified_answer` field as independently
human verified merely because the shared interface uses that name.

The source and generated files, seed, counts, and SHA-256 hashes are recorded in
`prepared/manifest.json`. The files can be rebuilt offline from this repository.

```powershell
.\.venv\Scripts\python.exe -m data.prepare --check
.\.venv\Scripts\python.exe -m data.prepare --output-dir .local-data-rebuild
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_dataset.py -v
```

Use `python` in an activated environment. Rebuilding into a fresh directory leaves
the existing prepared files alone. `--force` explicitly replaces generated files
in the selected directory. Preparation uses only Python's standard library; it
does not access an API, the internet, or experiment results.

## Source and reference answers

`source/gsm8k_test.jsonl` is the official GSM8K test split from the
[OpenAI grade-school-math repository](https://github.com/openai/grade-school-math/tree/3101c7d5072418e28b9008a6636bde82a006892c),
pinned to commit `3101c7d5072418e28b9008a6636bde82a006892c`. Its MIT license is
included in `source/GSM8K_LICENSE.txt`. `source_line` is the one-based line in the
original JSONL. Answers come from the source's final `####` answer. The selector
requires each marked calculation to be evaluable using exact rational arithmetic,
agree with its annotated result, and end at the stated final answer. It excludes
unsupported or inconsistent annotations. This checks arithmetic consistency; it
does not establish that a question is unambiguous, that all needed reasoning is
marked, or that the final answer follows from the question.

Each toy cryptography question defines a 4-bit substitution table and a CBC-like
chaining rule. The table is a keyed permutation supplied in the problem; this is
an educational construction, not AES, real CBC with a standard cipher, or a
secure encryption recommendation. The generator stores the inputs and a reference
trace as extra fields. An independent test computes every answer bit by bit and
checks decryption of each step; one three-block example is also hand-checkable in
the test. A human should still review the wording, answer and classifications.
There are only 16 possible final answers, so chance success and response format
must be considered when designing the study.

## Provisional step rubric

- GSM8K: count binary `+`, `-`, `*`, and `/` operations in the source's marked
  `<<expression=result>>` calculations. `16-3-4` counts as two. Unary signs,
  formatting, and a bare numeric result count as zero.
- Toy cipher: count one four-bit XOR and one table lookup per block, so one,
  two, and three blocks have 2, 4, and 6 prescribed operations, respectively.
- Proposed categories are Simple = 1–2, Intermediate = 3–5, Complex = 6+.

These counts describe the supplied reference solution or prescribed procedure;
they do **not** establish a minimum number of necessary reasoning steps, equal
difficulty across datasets, or a causal relationship with model accuracy. Source
annotations may omit mental operations; alternative solutions can be shorter.
The crypto questions share a template, table, and output format, so observations
are related and difficulty is confounded with message length. Category balance
alone does not make the datasets comparable. Reconcile this operational rubric
with `analysis/METHODOLOGY.md` and the team before freezing a study design.

Selection filters and ranks GSM8K candidates deterministically within each
category using SHA-256 of the seed and source ID. It does not claim to represent
the full GSM8K distribution. The original test split is public and may have
appeared in model training; the provided pilot is suitable for development only.
Select a separate, justified evaluation set after agreeing on contamination,
sampling, and review procedures. Do not report pilot checks as research findings.

## Integration and human review

[REVIEW_NOTES.md](REVIEW_NOTES.md) and `review/` contain a review queue and a
response-specific decision for three incomplete Qwen answers. The original pilot
and model outputs remain unchanged; question and answer review is still pending.

Records follow the Dataset → Runner contract in the root README and include
additional provenance/review fields. The runner must send only the `question`
and an agreed prompt to the model: **never send `verified_answer`, source
solutions, `reference_trace`, difficulty labels, or step counts**. Preserve
`question_id` and metadata separately for evaluation and analysis. GSM8K answers
are numeric strings and cryptography answers are uppercase hexadecimal digits;
the evaluation owner must define and test normalization for each format.

Before any main study, two people should independently check each chosen answer
and count, resolve disagreements, assess ambiguous questions and rubric gaps,
freeze an approved dataset/rubric version, and document reviewer names and changes.
Do not just change `review_status` without performing this review. Record actual
AI use and human verification in `AI_AUDIT.md`.
