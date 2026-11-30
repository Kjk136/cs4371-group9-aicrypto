"""Prepare a human review queue for the existing pilot without modifying data."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

from data.prepare import ROOT, SOURCE, SOURCE_SHA256


FLAGS = {
    "gsm8k-test-0952": "Pages per inch in question; reference treats them as sheets. Review whether 150 or 300 follows.",
    "gsm8k-test-0653": "Hourly price wording may mean 15,30,30 or 15,30,60. Reference uses the former.",
    "gsm8k-test-1110": "Question identifies six women but asks for the average at the party, without excluding other attendees.",
    "gsm8k-test-1164": "Changing a mask twice may mean two replacements in addition to an initial mask; reference counts two masks per outing.",
    "gsm8k-test-1202": "Question asks for red and blue stripes; reference sums red and non-red blue groups. Check union versus intersection wording.",
    "gsm8k-test-0414": "Some reasoning in the source solution is unmarked; operation count does not capture the entire solution.",
    "gsm8k-test-0411": "Some arithmetic in the source solution is unmarked; operation count does not capture the entire solution.",
    "gsm8k-test-0158": "Some arithmetic in the source solution is unmarked; operation count does not capture the entire solution.",
    "gsm8k-test-0921": "The source solution leaves intermediate calculations unmarked; operation count excludes them.",
    "gsm8k-test-1030": "The marked 12-6 calculation gives the correct result but does not record the division needed to find half of 12.",
}
QWEN_INCOMPLETE = {"crypto-cbc-1-004", "crypto-cbc-1-019", "crypto-cbc-1-021"}
QWEN_RUN = "qwen9b-all-180-20261129T224728Z-6558d6"
FIELDS = (
    "question_id", "dataset", "complexity_level", "reasoning_step_count",
    "original_question", "reference_answer", "reference_evidence", "flag_for_review",
    "reviewer_1", "reviewer_1_decision", "reviewer_2", "reviewer_2_decision", "notes",
)


def jsonl(path):
    """Read nonblank JSON Lines records from a UTF-8 file."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path):
    """Return a file's SHA-256 hash for the review manifest."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    """Return initial review files; no question labels or responses are changed."""
    math_path = ROOT / "prepared" / "gsm8k_development.jsonl"
    crypto_path = ROOT / "prepared" / "crypto_development.jsonl"
    if sha256(SOURCE) != SOURCE_SHA256:
        raise ValueError("GSM8K source hash differs from pinned source")
    math, crypto, source = jsonl(math_path), jsonl(crypto_path), jsonl(SOURCE)
    if len(math) != 90 or len(crypto) != 90:
        raise ValueError("expected the original 90 math and 90 cryptography records")

    rows = []
    for row in math + crypto:
        if row["dataset"] == "GSM8K":
            original_source = source[row["source_line"] - 1]
            if original_source["question"] != row["question"]:
                raise ValueError(f"source question mismatch: {row['question_id']}")
            evidence = original_source["answer"]
            flag = FLAGS.get(row["question_id"], "")
        else:
            evidence = json.dumps(row["reference_trace"], ensure_ascii=False)
            flag = "Original 'P1 onward' wording may be interpreted as unspecified additional blocks."
            if row["question_id"] in QWEN_INCOMPLETE:
                flag += " Qwen response has no final-answer marker; Jeheon selected unscorable for that response."
        rows.append({
            "question_id": row["question_id"], "dataset": row["dataset"],
            "complexity_level": row["complexity_level"],
            "reasoning_step_count": row["reasoning_step_count"],
            "original_question": row["question"], "reference_answer": row["verified_answer"],
            "reference_evidence": evidence, "flag_for_review": flag,
            "reviewer_1": "", "reviewer_1_decision": "", "reviewer_2": "",
            "reviewer_2_decision": "",
            "notes": ("Jeheon selected unscorable for this Qwen response and coverage reporting; "
                      "question and reference-answer review remain pending."
                      if row["question_id"] in QWEN_INCOMPLETE else ""),
        })

    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    queue = out.getvalue().encode("utf-8")
    raw_path = ROOT.parent / "results" / "runs" / QWEN_RUN / "responses.jsonl"
    matches = [r for r in jsonl(raw_path) if r.get("question_id") in QWEN_INCOMPLETE]
    if len(matches) != 3 or {r["question_id"] for r in matches} != QWEN_INCOMPLETE:
        raise ValueError("the three expected Qwen responses were not found exactly once")
    disposition_columns = ("question_id", "run_id", "model_identifier", "trial_number", "execution_status",
                           "scoring_status", "extracted_answer", "correctness", "reason", "decision_by", "decision_date")
    disposition_io = io.StringIO(newline="")
    disposition_writer = csv.DictWriter(disposition_io, fieldnames=disposition_columns, lineterminator="\n")
    disposition_writer.writeheader()
    for response in sorted(matches, key=lambda r: r["question_id"]):
        if (response.get("run_id") != QWEN_RUN or response.get("model_identifier") != "ollama/qwen3.5:9b"
                or response.get("trial_number") != 1 or response.get("execution_status") != "success"
                or "Final answer:" in (response.get("model_response") or "")):
            raise ValueError(f"unexpected Qwen response: {response['question_id']}")
        disposition_writer.writerow({
            "question_id": response["question_id"], "run_id": QWEN_RUN,
            "model_identifier": response["model_identifier"], "trial_number": response["trial_number"],
            "execution_status": response["execution_status"], "scoring_status": "unscorable",
            "extracted_answer": "", "correctness": "", "reason": "no requested final-answer marker",
            "decision_by": "Jeheon Kim", "decision_date": "2026-11-29",
        })
    dispositions = disposition_io.getvalue().encode("utf-8")
    manifest = {
        "status": "question_and_reference_human_review_pending",
        "pilot_version": "development-0.1",
        "original_gsm8k_sha256": sha256(math_path),
        "original_crypto_sha256": sha256(crypto_path),
        "gsm8k_source_sha256": sha256(SOURCE),
        "qwen_response_sha256": sha256(raw_path),
        "queue_records": len(rows),
        "initial_queue_sha256": hashlib.sha256(queue).hexdigest(),
        "response_dispositions_sha256": hashlib.sha256(dispositions).hexdigest(),
    }
    return {
        "review_queue.csv": queue,
        "response_dispositions.csv": dispositions,
        "review_manifest.json": (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8"),
    }


def main():
    """Write a new review queue without replacing an existing one."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "review")
    args = parser.parse_args()
    files = build()
    if any((args.output_dir / name).exists() for name in files):
        parser.error("refusing to overwrite review files; choose a new --output-dir")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (args.output_dir / name).write_bytes(content)
    print(f"Wrote a 180-question review queue to {args.output_dir}")


if __name__ == "__main__":
    main()
