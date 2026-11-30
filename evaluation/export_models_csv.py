"""Export one row per question from full model runs using only the standard library."""

import argparse
import csv
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
QUESTION_COUNT = 180


def read_jsonl(path):
    """Load records with question IDs and report malformed input lines."""
    records = []
    with Path(path).open(encoding="utf-8-sig") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: {exc.msg}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"{path}:{line_number}: expected a JSON object")
            key = record.get("question_id")
            if not isinstance(key, str) or not key.strip():
                raise ValueError(f"{path}:{line_number}: missing question_id")
            records.append(record)
    return records


def final_answer(text):
    """Extract explicitly marked answer text; never fill from the answer key."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    text = text.replace("**", "").replace("`", "")
    # Prefer an explicit final answer over incidental 'the answer' statements.
    for marker in (r"final answer", r"the answer"):
        matches = re.findall(
            rf"(?:{marker})\s*(?:is\s*:?|:|=)\s*([^\n]+)", text, flags=re.I,
        )
        if matches:
            return matches[-1].strip().rstrip(".").strip("$ ")
    return ""


def export_models(runs_dir, prepared, output, force=False):
    """Join one complete run per model to references and export raw answers."""
    references = {}
    for path in prepared:
        for record in read_jsonl(path):
            key = record["question_id"]
            if key in references:
                raise ValueError(f"Duplicate reference question_id: {key}")
            for field in ("verified_answer", "complexity_level", "reasoning_step_count"):
                if record.get(field) is None:
                    raise ValueError(f"Reference {key} is missing {field}")
            references[key] = record
    if len(references) != QUESTION_COUNT:
        raise ValueError(f"Expected 180 reference questions; found {len(references)}")

    runs_dir = Path(runs_dir)
    if not runs_dir.is_dir():
        raise ValueError(f"Runs directory does not exist: {runs_dir}")
    selected = {}
    input_paths = list(prepared)
    for path in sorted(runs_dir.glob("*/responses.jsonl")):
        # Compare only complete runs with exactly the same questions as the pilot.
        input_paths.append(path)
        records = read_jsonl(path)
        if len(records) != QUESTION_COUNT:
            print(f"Skipped {path.parent.name}: {len(records)} responses")
            continue
        by_id = {record["question_id"]: record for record in records}
        if len(by_id) != QUESTION_COUNT:
            print(f"Skipped {path.parent.name}: duplicate question IDs")
            continue
        if set(by_id) != set(references):
            print(f"Skipped {path.parent.name}: question IDs differ from references")
            continue
        models = {record.get("model_identifier") for record in records}
        if len(models) != 1 or not all(isinstance(m, str) and m.strip() for m in models):
            raise ValueError(f"{path}: expected one nonempty model_identifier")
        model = next(iter(models))
        if model in selected:
            raise ValueError(
                f"Multiple full runs for {model}: {selected[model][0].parent.name}, "
                f"{path.parent.name}. Use a runs directory containing one full run per model."
            )
        for record in records:
            if record.get("model_response") is not None and not isinstance(record["model_response"], str):
                raise ValueError(f"{path}: model_response must be text or null")
        selected[model] = (path, by_id)

    if not selected:
        raise ValueError("No matching runs with 180 unique responses found")

    # Full model IDs prevent collisions when two versions share a provider.
    columns = {model: f"{model}_answer" for model in sorted(selected)}
    fields = ["question_id", "difficulty", "reference_steps", "verified_answer", *columns.values()]
    rows = []
    for key, reference in references.items():
        row = {
            "question_id": key,
            "difficulty": reference["complexity_level"],
            "reference_steps": reference["reasoning_step_count"],
            "verified_answer": reference["verified_answer"],
        }
        for model, column in columns.items():
            response = selected[model][1][key]
            # Failed requests and responses without a final marker stay blank.
            row[column] = (
                "" if response.get("execution_status") == "error"
                else final_answer(response.get("model_response"))
            )
        rows.append(row)

    output = Path(output)
    if output.resolve() in {Path(path).resolve() for path in input_paths}:
        raise ValueError("Output cannot replace an input file")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w" if force else "x", encoding="utf-8", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    for model, column in columns.items():
        missing = sum(not row[column] for row in rows)
        print(f"Included {model}: {selected[model][0].parent.name}; {missing} blank answers")
    print(f"Created {output}: 180 rows, {len(selected)} models")
    return len(rows)


def main(argv=None):
    """Parse exporter paths and refuse to overwrite unless explicitly asked."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=ROOT / "results/runs")
    parser.add_argument("--prepared", "--references", nargs="+", type=Path, default=[
        ROOT / "data/prepared/crypto_development.jsonl",
        ROOT / "data/prepared/gsm8k_development.jsonl",
    ])
    parser.add_argument("--output", type=Path, default=ROOT / "results/all-models-180.csv")
    parser.add_argument("--force", action="store_true", help="Replace an existing output CSV")
    args = parser.parse_args(argv)
    try:
        export_models(args.runs_dir, args.prepared, args.output, args.force)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"Export failed: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
