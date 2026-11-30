"""Clean the OpenAI answer column in all-models-180.csv.

Run from the repository root with:
    python results/clean_models_csv.py

The original CSV is left untouched. Undetermined answers become empty cells;
units and explanations are removed while the model's stated answer is kept.
"""

import argparse
import csv
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "results/all-models-180.csv"
DEFAULT_OUTPUT = ROOT / "results/all-models-180-final.csv"
OPENAI_COLUMN = "openai/gpt-6.1-terra_answer"
NUMBER = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")


def clean_answer(answer):
    """Extract a compact OpenAI answer or leave an undetermined answer blank."""
    answer = (answer or "").strip()
    if not answer or re.match(
        r"^(?:undetermined|cannot be determined)\b", answer, re.IGNORECASE
    ):
        return ""

    # Prefer an explicitly boxed result, then the result after "=", and
    # otherwise the first number (the answer-first format used in this CSV).
    boxed = re.search(r"\\boxed\s*\{\s*([+-]?\d[\d,]*(?:\.\d+)?)\s*\}", answer)
    numbers = NUMBER.findall(answer)
    if boxed:
        return boxed.group(1).replace(",", "")
    if "=" in answer and numbers:
        return numbers[-1].replace(",", "")
    if numbers:
        return numbers[0].replace(",", "")
    return answer


def clean_csv(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT):
    """Clean only the OpenAI column; the destination is overwritten if present."""
    input_path, output_path = Path(input_path), Path(output_path)
    if input_path.resolve() == output_path.resolve():
        raise ValueError("Input and output must be different files")

    with input_path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or OPENAI_COLUMN not in reader.fieldnames:
            raise ValueError(f"CSV must include {OPENAI_COLUMN}")
        rows = list(reader)

    for row in rows:
        row[OPENAI_COLUMN] = clean_answer(row.get(OPENAI_COLUMN))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {output_path} ({len(rows)} rows)")


def main():
    """Clean the specified CSV, using the default paths when omitted."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("output", nargs="?", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    clean_csv(args.input, args.output)


if __name__ == "__main__":
    main()
