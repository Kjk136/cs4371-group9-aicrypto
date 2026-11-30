"""Descriptive statistics for already-evaluated results; no answer evaluation.

AI-assisted implementation: OpenAI Codex. See AI_AUDIT.md for verification.
Run from the repository root with: python -m analysis.analyze --help
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
from statistics import mean
import sys

LEVELS = ("Simple", "Intermediate", "Complex")
DATASETS = ("GSM8K", "Cryptography")
REQUIRED = (
    "run_id", "question_id", "model_identifier", "dataset", "complexity_level",
    "extracted_answer", "expected_answer", "correctness", "trial_number",
    "execution_status",
)
GROUPINGS = {
    "by_model": ("model_identifier",),
    "by_dataset": ("dataset",),
    "by_complexity": ("complexity_level",),
    "by_model_dataset": ("model_identifier", "dataset"),
    "by_model_dataset_complexity": (
        "model_identifier", "dataset", "complexity_level"
    ),
    "by_reasoning_step_count": ("reasoning_step_count",),
    "by_model_dataset_step_count": (
        "model_identifier", "dataset", "reasoning_step_count"
    ),
}


def load_jsonl(path):
    """Read UTF-8 JSONL; preserve bad nonblank lines for validation diagnostics."""
    records = []
    with Path(path).open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                # Tuples cannot originate from JSON, so input fields cannot spoof this marker.
                records.append((line_number, "Invalid JSON"))
    return records


def record_error(record):
    """Validate types without coercing strings/numbers into Boolean scores."""
    if isinstance(record, tuple) and len(record) == 2 and record[1] == "Invalid JSON":
        return f"Invalid JSON on line {record[0]}"
    if not isinstance(record, dict):
        return "Record must be a JSON object"
    missing = [field for field in REQUIRED if field not in record]
    if missing:
        return "Missing fields: " + ", ".join(missing)
    for field in ("run_id", "question_id", "model_identifier", "expected_answer"):
        if not isinstance(record[field], str) or not record[field].strip():
            return f"{field} must be a nonempty string"
    if record["dataset"] not in DATASETS:
        return "dataset must be GSM8K or Cryptography"
    if record["complexity_level"] not in LEVELS:
        return "complexity_level must be Simple, Intermediate, or Complex"
    if record["execution_status"] not in ("success", "error"):
        return "execution_status must be success or error"
    if type(record["trial_number"]) is not int or record["trial_number"] < 1:
        return "trial_number must be a positive integer"
    steps = record.get("reasoning_step_count")
    if steps is not None and (type(steps) is not int or steps < 1):
        return "reasoning_step_count must be a positive integer or null"
    score = record["correctness"]
    if score is not None and type(score) is not bool:
        return "correctness must be a Boolean or null"
    answer = record["extracted_answer"]
    if answer is not None and not isinstance(answer, str):
        return "extracted_answer must be a string or null"
    if record["execution_status"] == "error" and score is not None:
        return "Failed requests must have null correctness, not an answer score"
    return None


def prepare_records(records, run_id=None):
    """Quarantine invalid/duplicate/conflicting rows; select exactly one run."""
    issues, candidates = [], []
    for index, record in enumerate(records, 1):
        error = record_error(record)
        if error:
            issues.append({"record_number": index, "reason": error})
        else:
            candidates.append((index, dict(record)))

    runs = sorted({row["run_id"] for _, row in candidates})
    if run_id is None and len(runs) > 1:
        raise ValueError("Multiple runs found; select one with --run-id")
    if run_id is not None and run_id not in runs:
        raise ValueError("Selected run has no structurally valid records")
    selected_run = run_id if run_id is not None else (runs[0] if runs else None)
    selected = [(i, r) for i, r in candidates if r["run_id"] == selected_run]
    ignored = len(candidates) - len(selected)

    identities = Counter(
        (r["question_id"], r["model_identifier"], r["trial_number"])
        for _, r in selected
    )
    metadata = defaultdict(set)
    steps = defaultdict(set)
    for _, row in selected:
        question = row["question_id"]
        metadata[question].add((
            row["dataset"], row["complexity_level"], row["expected_answer"]
        ))
        if row.get("reasoning_step_count") is not None:
            steps[question].add(row["reasoning_step_count"])

    accepted = []
    for index, row in selected:
        question = row["question_id"]
        identity = (question, row["model_identifier"], row["trial_number"])
        if len(metadata[question]) > 1 or len(steps[question]) > 1:
            reason = "Conflicting metadata for question_id; all its rows excluded"
        elif identities[identity] > 1:
            reason = "Duplicate trial identity; all copies excluded"
        else:
            # A question's verified step count is shared across models/trials.
            row["reasoning_step_count"] = next(iter(steps[question]), None)
            accepted.append(row)
            continue
        issues.append({"record_number": index, "reason": reason})
    return accepted, sorted(issues, key=lambda x: x["record_number"]), ignored, selected_run


def summarize(records):
    """Average trial correctness within questions first, then across model/items."""
    items = defaultdict(list)
    for row in records:
        key = (row["model_identifier"], row["dataset"], row["question_id"])
        items[key].append(row)
    item_accuracies = []
    scored_questions = set()
    for (_, dataset, question), trials in items.items():
        scores = [r["correctness"] for r in trials if r["correctness"] is not None]
        if scores:
            item_accuracies.append(mean(scores))
            scored_questions.add((dataset, question))
    scored = sum(r["correctness"] is not None for r in records)
    correct = sum(r["correctness"] is True for r in records)
    failed = sum(r["execution_status"] == "error" for r in records)
    return {
        "accuracy": mean(item_accuracies) if item_accuracies else None,
        "trial_accuracy": correct / scored if scored else None,
        "question_count": len({(r["dataset"], r["question_id"]) for r in records}),
        "scored_question_count": len(scored_questions),
        "question_model_count": len(items),
        "scored_question_model_count": len(item_accuracies),
        "trial_count": len(records),
        "scored_count": scored,
        "correct_count": correct,
        "incorrect_count": scored - correct,
        "failed_count": failed,
        "unevaluated_count": len(records) - scored - failed,
        "unscored_count": len(records) - scored,
    }


def grouped_summary(records, fields):
    """Summarize evaluated records for each combination of grouping fields."""
    groups = defaultdict(list)
    for row in records:
        key = tuple(row[field] for field in fields)
        if None not in key:
            groups[key].append(row)
    # Complexity ordering is conceptual, not alphabetical; steps sort numerically.
    def order(key):
        return tuple(LEVELS.index(v) if f == "complexity_level" else v
                     for f, v in zip(fields, key))

    return [dict(zip(fields, key), **summarize(groups[key]))
            for key in sorted(groups, key=order)]


def comparison(records, field, before, after, **context):
    """Compare two groups in percentage points when both have scored items."""
    left = summarize([r for r in records if r[field] == before])
    right = summarize([r for r in records if r[field] == after])
    difference = None
    if left["accuracy"] is not None and right["accuracy"] is not None:
        difference = 100 * (right["accuracy"] - left["accuracy"])
    return {
        **context, "comparison_field": field, "from": before, "to": after,
        "difference_pp": difference,
        "from_accuracy": left["accuracy"], "to_accuracy": right["accuracy"],
        "from_scored_questions": left["scored_question_count"],
        "to_scored_questions": right["scored_question_count"],
        "from_scored_question_models": left["scored_question_model_count"],
        "to_scored_question_models": right["scored_question_model_count"],
        "from_scored_trials": left["scored_count"],
        "to_scored_trials": right["scored_count"],
    }


def analyze_records(records, run_id=None):
    """Return a JSON-serializable report from evaluated records (one run)."""
    accepted, issues, ignored, selected_run = prepare_records(records, run_id)
    tables = {name: grouped_summary(accepted, fields)
              for name, fields in GROUPINGS.items()}
    comparisons = []
    # Pooled differences are descriptive; stratified comparisons are primary.
    contexts = [(None, None, accepted)]
    for row in tables["by_model_dataset"]:
        model, dataset = row["model_identifier"], row["dataset"]
        subset = [r for r in accepted
                  if r["model_identifier"] == model and r["dataset"] == dataset]
        contexts.append((model, dataset, subset))
    for model, dataset, subset in contexts:
        for before, after in combinations(LEVELS, 2):
            comparisons.append(comparison(
                subset, "complexity_level", before, after,
                model_identifier=model, dataset=dataset, complexity_level=None,
            ))
    models = [None] + [r["model_identifier"] for r in tables["by_model"]]
    for model in models:
        for level in (None, *LEVELS):
            subset = [r for r in accepted
                      if (model is None or r["model_identifier"] == model)
                      and (level is None or r["complexity_level"] == level)]
            comparisons.append(comparison(
                subset, "dataset", "GSM8K", "Cryptography",
                model_identifier=model, dataset=None, complexity_level=level,
            ))
    missing_steps = len({(r["model_identifier"], r["question_id"])
                         for r in accepted if r["reasoning_step_count"] is None})
    warnings = [
        "Descriptive statistics only; no hypothesis test or causal conclusion.",
        "Pooled results depend on model/dataset composition; use stratified comparisons.",
        "Failures and unevaluated responses are excluded from accuracy; inspect counts.",
        "Missing planned requests cannot be detected without an experiment manifest.",
    ]
    if issues:
        warnings.append("Invalid records were excluded; review diagnostics before reporting.")
    if missing_steps:
        warnings.append("Some question/model pairs lack step counts; step summaries omit them.")
    return {
        "schema_version": "1.0", "run_id": selected_run,
        "accuracy_method": "mean_of_question_model_trial_accuracies",
        "status": "partial" if issues else ("ok" if accepted else "empty"),
        "diagnostics": {
            "input_count": len(records), "accepted_count": len(accepted),
            "rejected_count": len(issues), "ignored_other_run_count": ignored,
            "missing_step_question_model_count": missing_steps, "issues": issues,
        },
        "warnings": warnings, "overall": summarize(accepted),
        **tables, "comparisons": comparisons,
    }


def write_csv(path, rows, fields):
    """Export a fixed set of report fields as a UTF-8 CSV."""
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def export_report(report, output_dir):
    """Write JSON, two CSV tables, and PNG plots into a new or empty directory."""
    from analysis.plots import save_plots

    destination = Path(output_dir)
    if destination.exists() and (not destination.is_dir() or any(destination.iterdir())):
        raise ValueError("Output directory must be new or empty; existing files are preserved")
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "summary.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    rows = [{"grouping": "overall", **report["overall"]}]
    for name in GROUPINGS:
        rows.extend({"grouping": name, **row} for row in report[name])
    fields = ["grouping", "model_identifier", "dataset", "complexity_level",
              "reasoning_step_count", *report["overall"]]
    write_csv(destination / "summary.csv", rows, fields)
    write_csv(destination / "comparisons.csv", report["comparisons"],
              list(report["comparisons"][0]))
    save_plots(report, destination)


def main(argv=None):
    """Validate evaluated JSONL and export a descriptive analysis report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Evaluated UTF-8 JSONL file")
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="New or empty directory for summaries and graphs")
    parser.add_argument("--run-id", help="Required if input contains multiple runs")
    args = parser.parse_args(argv)
    try:
        records = load_jsonl(args.input)
        report = analyze_records(records, args.run_id)
        report["source"] = {
            "filename": args.input.name,
            "sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        }
        export_report(report, args.output_dir)
    except (OSError, ValueError) as error:
        print(f"Analysis error: {error}", file=sys.stderr)
        return 2
    overall = report["overall"]
    accuracy = overall["accuracy"]
    display = "N/A" if accuracy is None else f"{accuracy:.2%}"
    print(f"Accuracy: {display}; scored questions: {overall['scored_question_count']}; "
          f"scored question/model pairs: {overall['scored_question_model_count']}; "
          f"scored trials: {overall['scored_count']}; failed requests: {overall['failed_count']}")
    print(f"Exports: {args.output_dir}; rejected records: {report['diagnostics']['rejected_count']}")
    return 1 if report["diagnostics"]["rejected_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
