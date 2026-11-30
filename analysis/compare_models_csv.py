"""Compare model answer coverage and exact matches in the manually cleaned CSV.

Run from the repository root:
    python -m analysis.compare_models_csv

Reads results/all-models-180-final.csv and writes tables and PNGs to
results/model-comparison/. Answers are compared exactly as written.
"""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "results/all-models-180-final.csv"
DEFAULT_OUTPUT = ROOT / "results/model-comparison"
REQUIRED = {"question_id", "difficulty", "verified_answer"}
DIFFICULTIES = ("Simple", "Intermediate", "Complex")
DATASETS = ("Cryptography", "GSM8K")


def dataset_for(question_id):
    """Identify the dataset from the question ID used in the pilot."""
    if question_id.startswith("crypto-"):
        return "Cryptography"
    if question_id.startswith("gsm8k-"):
        return "GSM8K"
    return "Unknown"


def read_data(path):
    """Read and validate the comparison CSV and discover model columns."""
    with Path(path).open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames:
            raise ValueError("Input CSV is empty or has no header")
        missing = REQUIRED - set(reader.fieldnames)
        if missing:
            raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
        models = [
            name for name in reader.fieldnames
            if name.endswith("_answer") and name != "verified_answer"
        ]
        if not models:
            raise ValueError("No model columns ending in _answer were found")
        rows = list(reader)

    seen = set()
    for number, row in enumerate(rows, 2):
        question_id = (row.get("question_id") or "").strip()
        if not question_id:
            raise ValueError(f"Missing question_id on CSV row {number}")
        if question_id in seen:
            raise ValueError(f"Duplicate question_id {question_id!r}")
        seen.add(question_id)
        if row.get("difficulty") not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty on row {number}: {row.get('difficulty')!r}")
    return rows, models


def summarize(rows, models):
    """Count exact matches and answer coverage overall and by dataset/level."""
    overall, breakdown = [], []
    counts = {}
    for model in models:
        # A blank is unscored, so it is not part of the exact-match denominator.
        answered = sum(bool((row.get(model) or "").strip()) for row in rows)
        matched = sum(
            bool((row.get(model) or "").strip())
            and row[model].strip() == (row.get("verified_answer") or "").strip()
            for row in rows
        )
        overall.append({
            "model": model.removesuffix("_answer"),
            "answer_column": model,
            "answered": answered,
            "blank": len(rows) - answered,
            "total_questions": len(rows),
            "matches": matched,
            "match_rate": matched / answered if answered else None,
        })

        for dataset in DATASETS:
            for difficulty in DIFFICULTIES:
                # Keep group denominators separate: models can have different blanks.
                group = [
                    row for row in rows
                    if dataset_for(row["question_id"]) == dataset
                    and row["difficulty"] == difficulty
                ]
                answered_group = [row for row in group if (row.get(model) or "").strip()]
                matched_group = sum(
                    row[model].strip() == (row.get("verified_answer") or "").strip()
                    for row in answered_group
                )
                result = {
                    "model": model.removesuffix("_answer"),
                    "answer_column": model,
                    "dataset": dataset,
                    "difficulty": difficulty,
                    "answered": len(answered_group),
                    "total_questions": len(group),
                    "matches": matched_group,
                    "match_rate": matched_group / len(answered_group) if answered_group else None,
                }
                breakdown.append(result)
                counts[(model, dataset, difficulty)] = result
    return overall, breakdown, counts


def write_csv(path, rows):
    """Write summary records using their keys as CSV column names."""
    if not rows:
        return
    with path.open("w", encoding="utf-8", newline="") as sink:
        writer = csv.DictWriter(sink, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def save_charts(output, overall, breakdown, models, counts):
    """Save coverage, grouped match rates, and a match-rate heatmap."""
    labels = [r["model"].replace("/", "\n") for r in overall]

    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    bars = ax.bar(labels, [r["answered"] for r in overall], color="#2878A5")
    ax.bar_label(bars, fmt="%d", padding=3)
    ax.set_ylim(0, max(1, max((r["total_questions"] for r in overall), default=1)) * 1.12)
    ax.set_ylabel("Questions with an answer (out of 180)")
    ax.set_title("Answer coverage by model")
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(output / "answer_coverage.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True, layout="constrained")
    for ax, dataset in zip(axes, DATASETS):
        width = 0.8 / len(models)
        x_positions = list(range(len(DIFFICULTIES)))
        for index, model in enumerate(models):
            values = [counts[(model, dataset, level)]["match_rate"] for level in DIFFICULTIES]
            heights = [value * 100 if value is not None else 0 for value in values]
            bars = ax.bar(
                [x + (index - (len(models) - 1) / 2) * width for x in x_positions],
                heights, width=width, label=model.removesuffix("_answer"),
            )
            for bar, level, value in zip(bars, DIFFICULTIES, values):
                result = counts[(model, dataset, level)]
                annotation = "n/a" if value is None else f"{result['matches']}/{result['answered']}"
                ax.annotate(annotation, (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                            xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7)
        ax.set_xticks(x_positions, DIFFICULTIES, rotation=15)
        ax.set_title(dataset)
        ax.set_ylim(0, 115)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Exact matches among answered questions (%)")
    fig.suptitle("Exact-match rate by dataset and difficulty")
    axes[-1].legend(loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=8)
    fig.savefig(output / "match_rate_by_dataset_difficulty.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # Heatmap cells show exact-match rates; annotations include matched/answered.
    columns = [(dataset, level) for dataset in DATASETS for level in DIFFICULTIES]
    matrix, annotations = [], []
    for model in models:
        vals, labels_for_row = [], []
        for dataset, level in columns:
            result = counts[(model, dataset, level)]
            rate = result["match_rate"]
            vals.append(float("nan") if rate is None else rate * 100)
            labels_for_row.append("n/a" if rate is None else f"{result['matches']}/{result['answered']}\n{rate:.0%}")
        matrix.append(vals)
        annotations.append(labels_for_row)
    fig, ax = plt.subplots(figsize=(10, max(3.5, 0.8 * len(models) + 1.5)), layout="constrained")
    image = ax.imshow(matrix, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(columns)), [f"{d}\n{level}" for d, level in columns])
    ax.set_yticks(range(len(models)), [m.removesuffix("_answer") for m in models])
    for y, row_labels in enumerate(annotations):
        for x, label in enumerate(row_labels):
            ax.text(x, y, label, ha="center", va="center", fontsize=8)
    ax.set_title("Exact matches by model, dataset, and difficulty\n(cell: matches/answered, match rate)")
    fig.colorbar(image, ax=ax, label="Exact-match rate (%)")
    fig.savefig(output / "match_rate_heatmap.png", dpi=180)
    plt.close(fig)

def main(argv=None):
    """Read the saved results and write comparison tables and charts."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)
    try:
        rows, models = read_data(args.input)
        overall, breakdown, counts = summarize(rows, models)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        write_csv(args.output_dir / "model_summary.csv", overall)
        write_csv(args.output_dir / "difficulty_summary.csv", breakdown)
        save_charts(args.output_dir, overall, breakdown, models, counts)
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(1, f"Analysis failed: {exc}\n")

    print(f"Questions: {len(rows)} | models: {len(models)}")
    print("Exact match means the nonblank model answer exactly equals verified_answer.")
    print("\nOverall model results")
    print(f"{'Model':48} {'Answered':>8} {'Blank':>6} {'Matches':>8} {'Match rate':>11}")
    for result in overall:
        rate = "n/a" if result["match_rate"] is None else f"{result['match_rate']:.1%}"
        print(f"{result['model'][:48]:48} {result['answered']:>8} {result['blank']:>6} "
              f"{result['matches']:>8} {rate:>11}")
    print(f"\nTables and graphs saved to: {args.output_dir}")


if __name__ == "__main__":
    main()
