"""Run the complete 180-question development set on local Qwen3.5:9b.

From the repository root, run:

    python -m experiment.run_qwen_full

This script intentionally fixes the provider, model, and inference settings so
the full run uses the configuration exercised by the Qwen smoke test.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys
import uuid

from experiment.run import (
    DEFAULT_INPUT_PATHS,
    DEFAULT_PROMPT_TEMPLATE,
    OllamaProvider,
    load_questions,
    run_experiment,
)


EXPECTED_PER_DATASET = 90
EXPECTED_TOTAL = EXPECTED_PER_DATASET * len(DEFAULT_INPUT_PATHS)
MODEL = "qwen3.5:9b"
SETTINGS = {
    "temperature": 0,
    "max_output_tokens": 1024,
    "think": False,
}


def validate_prepared_inputs() -> list[dict[str, object]]:
    """Check both default files and expected balanced counts before inference."""
    records, _ = load_questions(DEFAULT_INPUT_PATHS)
    per_dataset = Counter(record.get("dataset") for record in records)
    expected_names = {"Cryptography", "GSM8K"}
    if len(records) != EXPECTED_TOTAL or per_dataset != Counter({
        "Cryptography": EXPECTED_PER_DATASET,
        "GSM8K": EXPECTED_PER_DATASET,
    }):
        raise ValueError(
            "Expected exactly 90 Cryptography and 90 GSM8K records; "
            f"found {dict(per_dataset)} ({len(records)} total)."
        )
    if set(per_dataset) != expected_names:
        raise ValueError(f"Unexpected dataset names: {sorted(map(str, per_dataset))}")
    return records


def main(argv: list[str] | None = None) -> int:
    """Validate the pilot and optionally run all questions with local Qwen."""
    parser = argparse.ArgumentParser(
        description="Run all 180 prepared questions once with Ollama qwen3.5:9b."
    )
    parser.add_argument(
        "--run-id",
        help="Optional run ID; generated uniquely when omitted.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Validate the two input datasets without contacting Ollama.",
    )
    args = parser.parse_args(argv)

    try:
        questions = validate_prepared_inputs()
    except (OSError, ValueError) as exc:
        print(f"Preflight failed: {exc}", file=sys.stderr)
        return 2

    print(
        "Preflight passed: 90 Cryptography + 90 GSM8K questions "
        f"({len(questions)} total). Model: {MODEL}."
    )
    if args.check_only:
        return 0

    run_id = args.run_id or (
        "qwen9b-all-180-"
        f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-"
        f"{uuid.uuid4().hex[:6]}"
    )
    output_dir = Path(__file__).resolve().parents[1] / "results" / "runs" / run_id
    provider = OllamaProvider(MODEL)

    def report_progress(completed: int, total: int, question_id: str, status: str) -> None:
        """Print each completed trial so a long local run can be monitored."""
        print(f"[{completed}/{total}] {question_id}: {status}", flush=True)

    try:
        metadata = run_experiment(
            input_paths=list(DEFAULT_INPUT_PATHS),
            output_path=output_dir / "responses.jsonl",
            metadata_path=output_dir / "metadata.json",
            provider=provider,
            run_id=run_id,
            trials_per_question=1,
            prompt_template=DEFAULT_PROMPT_TEMPLATE,
            settings=SETTINGS,
            progress_callback=report_progress,
        )
    except (FileExistsError, OSError, RuntimeError, ValueError) as exc:
        print(f"Runner failed: {exc}", file=sys.stderr)
        return 2

    print(
        f"Run {run_id}: {metadata['attempted_trials']} trials, "
        f"{metadata['failure_count']} failures"
    )
    print(f"Responses: {output_dir / 'responses.jsonl'}")
    print(f"Metadata: {output_dir / 'metadata.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
