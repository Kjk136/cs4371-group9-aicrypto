"""Static research figures. AI-assisted by OpenAI Codex; see AI_AUDIT.md."""

from pathlib import Path
import textwrap

import matplotlib

matplotlib.use("Agg")  # Works in a terminal without a graphical desktop.
import matplotlib.pyplot as plt

plt.rcParams["text.parse_math"] = False  # Model identifiers are plain text.


def save_plots(report, output_dir):
    """Plot exported summaries, showing sample sizes and gaps instead of fake zeros."""
    output_dir = Path(output_dir)
    plots = [
        ("overall", [{"label": "All observed question/model pairs", **report["overall"]}],
         ("label",), "Overall accuracy"),
        ("by_model", report["by_model"], ("model_identifier",), "Accuracy by LLM"),
        ("by_dataset", report["by_dataset"], ("dataset",), "Accuracy by dataset"),
        ("by_complexity", report["by_complexity"], ("complexity_level",),
         "Accuracy by reasoning complexity"),
        ("model_dataset_complexity", report["by_model_dataset_complexity"],
         ("model_identifier", "dataset", "complexity_level"),
         "Dataset and complexity comparison within each LLM"),
        ("by_reasoning_step_count", report["by_model_dataset_step_count"],
         ("model_identifier", "dataset", "reasoning_step_count"),
         "Accuracy by exact step count within each LLM and dataset"),
    ]
    for filename, rows, label_fields, title in plots:
        height = max(3.8, 1.6 + 0.65 * len(rows))
        fig, ax = plt.subplots(figsize=(10, height), layout="constrained")
        fig.suptitle(title, fontsize=14)
        if not rows:
            ax.text(0.5, 0.5, "No eligible data", ha="center", va="center",
                    transform=ax.transAxes)
            ax.set_axis_off()
        else:
            labels = []
            for position, row in enumerate(rows):
                label = " / ".join(str(row[field]) for field in label_fields)
                labels.append(textwrap.fill(label, width=42))
                value = row["accuracy"]
                counts = (f"n={row['scored_question_count']} questions, "
                          f"pairs={row['scored_question_model_count']}, "
                          f"trials={row['scored_count']}")
                if value is not None:
                    ax.barh(position, value * 100, color="#21618c", height=0.55)
                    annotation = f"{value:.1%} | {counts}"
                else:
                    annotation = f"N/A | {counts}"
                # Fixed annotation position keeps sample sizes legible at 100%.
                ax.text(102, position, annotation, va="center", fontsize=9)
            ax.set_yticks(range(len(rows)), labels)
            # Text-only N/A rows also need explicit vertical space.
            ax.set_ylim(len(rows) - 0.5, -0.5)
            ax.set_xlim(0, 175)
            ax.set_xticks([0, 25, 50, 75, 100])
            ax.set_xlabel("Question-weighted accuracy (%)")
            ax.grid(axis="x", alpha=0.2)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
        fig.supxlabel(
            "Repeated trials averaged within each question/model pair. "
            "Failed and unscored requests excluded.\n"
            f"Run: {report['run_id'] or 'none'} | rejected records: "
            f"{report['diagnostics']['rejected_count']} | "
            "Descriptive only; group difficulty and coverage may differ.",
            fontsize=8,
        )
        fig.savefig(output_dir / f"{filename}.png", dpi=160)
        plt.close(fig)

    differences = [r for r in report["comparisons"]
                   if r["comparison_field"] == "complexity_level"
                   and r["model_identifier"] is not None]
    fig, ax = plt.subplots(figsize=(11, max(3.8, 1.6 + 0.65 * len(differences))),
                           layout="constrained")
    fig.suptitle("Accuracy change as reasoning complexity increases", fontsize=14)
    if not differences:
        ax.text(0.5, 0.5, "No eligible data", ha="center", va="center",
                transform=ax.transAxes)
        ax.set_axis_off()
    else:
        labels = []
        for position, row in enumerate(differences):
            label = (f"{row['model_identifier']} / {row['dataset']}\n"
                     f"{row['from']} to {row['to']}")
            labels.append(label)
            value = row["difference_pp"]
            display = "N/A" if value is None else f"{value:+.1f} pp"
            if value is not None:
                ax.scatter(value, position, color="#21618c", s=35)
            ax.text(105, position,
                    f"{display} | n={row['from_scored_questions']} to "
                    f"{row['to_scored_questions']} questions", va="center", fontsize=9)
        ax.set_yticks(range(len(differences)), labels)
        ax.set_ylim(len(differences) - 0.5, -0.5)
        ax.set_xlim(-105, 210)
        ax.set_xticks([-100, -50, 0, 50, 100])
        ax.axvline(0, color="gray", linewidth=0.8)
        ax.set_xlabel("Later complexity accuracy minus earlier complexity accuracy (percentage points)")
        ax.spines[["top", "right"]].set_visible(False)
    fig.supxlabel(
        f"Run: {report['run_id'] or 'none'} | rejected records: "
        f"{report['diagnostics']['rejected_count']} | "
        "Descriptive differences, not significance tests. Negative values indicate lower accuracy.",
        fontsize=8,
    )
    fig.savefig(output_dir / "complexity_differences.png", dpi=160)
    plt.close(fig)
