"""Checks for review materials for the unchanged pilot dataset."""

import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from data import prepare, review_queue


class ReviewQueueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = review_queue.build()
        cls.rows = list(csv.DictReader(io.StringIO(cls.files["review_queue.csv"].decode("utf-8"))))

    def test_queue_contains_all_original_questions_without_human_approvals(self):
        self.assertEqual(len(self.rows), 180)
        actual = {row["question_id"] for row in self.rows}
        original = review_queue.jsonl(prepare.ROOT / "prepared" / "crypto_development.jsonl")
        original += review_queue.jsonl(prepare.ROOT / "prepared" / "gsm8k_development.jsonl")
        self.assertEqual(actual, {row["question_id"] for row in original})
        for row in self.rows:
            for field in ("reviewer_1", "reviewer_1_decision", "reviewer_2", "reviewer_2_decision"):
                self.assertEqual(row[field], "")

    def test_review_flags_and_response_decision_are_documented(self):
        by_id = {row["question_id"]: row for row in self.rows}
        self.assertIn("Pages per inch", by_id["gsm8k-test-0952"]["flag_for_review"])
        for question_id in review_queue.QWEN_INCOMPLETE:
            self.assertIn("no final-answer marker", by_id[question_id]["flag_for_review"])
            self.assertIn("unscorable", by_id[question_id]["flag_for_review"])
            self.assertIn("review remain pending", by_id[question_id]["notes"])

    def test_dispositions_target_only_three_original_qwen_responses(self):
        rows = list(csv.DictReader(io.StringIO(self.files["response_dispositions.csv"].decode("utf-8"))))
        self.assertEqual({row["question_id"] for row in rows}, review_queue.QWEN_INCOMPLETE)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(row["run_id"], review_queue.QWEN_RUN)
            self.assertEqual(row["model_identifier"], "ollama/qwen3.5:9b")
            self.assertEqual(row["execution_status"], "success")
            self.assertEqual(row["scoring_status"], "unscorable")
            self.assertEqual(row["extracted_answer"], "")
            self.assertEqual(row["correctness"], "")

    def test_existing_review_work_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            target = output / "review_queue.csv"
            target.write_text("human review in progress", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "data.review_queue", "--output-dir", str(output)],
                capture_output=True, text=True, cwd=prepare.ROOT.parent,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to overwrite", result.stderr)
            self.assertEqual(target.read_text(encoding="utf-8"), "human review in progress")
            self.assertFalse((output / "review_manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
