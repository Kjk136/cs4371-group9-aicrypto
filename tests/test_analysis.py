"""Synthetic checks only; these are not research findings.

AI-assisted by OpenAI Codex. Expected values are arithmetic examples documented
in tests/README.md; no model is queried and no answer evaluator is implemented.
"""

from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from analysis.analyze import analyze_records, export_report, load_jsonl

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_evaluated.jsonl"


def synthetic_record(question="test-q", **changes):
    record = {
        "run_id": "SYNTHETIC_TEST_ONLY", "question_id": question,
        "model_identifier": "model-a", "dataset": "GSM8K",
        "complexity_level": "Simple", "extracted_answer": "test",
        "expected_answer": "test", "correctness": True,
        "trial_number": 1, "execution_status": "success",
    }
    return dict(record, **changes)


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.records = load_jsonl(FIXTURE)
        self.report = analyze_records(self.records)

    def test_overall_accuracy_and_distinct_sample_sizes(self):
        row = self.report["overall"]
        self.assertAlmostEqual(row["accuracy"], 0.6)
        self.assertEqual(row["correct_count"], 6)
        self.assertEqual(row["scored_count"], 10)
        self.assertEqual(row["question_count"], 6)
        self.assertEqual(row["scored_question_model_count"], 10)

    def test_accuracy_by_model(self):
        rows = {r["model_identifier"]: r for r in self.report["by_model"]}
        self.assertEqual(rows["model-a"]["accuracy"], 0.5)
        self.assertEqual(rows["model-b"]["accuracy"], 0.75)
        self.assertEqual(rows["model-b"]["scored_question_count"], 4)

    def test_accuracy_by_dataset(self):
        rows = {r["dataset"]: r for r in self.report["by_dataset"]}
        self.assertEqual(rows["GSM8K"]["accuracy"], 0.8)
        self.assertEqual(rows["Cryptography"]["accuracy"], 0.4)

    def test_accuracy_by_complexity_in_conceptual_order(self):
        rows = self.report["by_complexity"]
        self.assertEqual([r["complexity_level"] for r in rows],
                         ["Simple", "Intermediate", "Complex"])
        self.assertEqual([r["accuracy"] for r in rows], [0.75, 0.5, 0.5])

    def test_complexity_percentage_point_differences(self):
        rows = [r for r in self.report["comparisons"]
                if r["comparison_field"] == "complexity_level"
                and r["model_identifier"] is None]
        self.assertEqual([r["difference_pp"] for r in rows], [-25.0, -25.0, 0.0])
        specific = next(r for r in self.report["comparisons"]
                        if r["model_identifier"] == "model-a"
                        and r["dataset"] == "GSM8K"
                        and r["from"] == "Simple" and r["to"] == "Complex")
        self.assertEqual(specific["difference_pp"], -100)

    def test_dataset_comparison_within_model_and_complexity(self):
        row = next(r for r in self.report["comparisons"]
                   if r["comparison_field"] == "dataset"
                   and r["model_identifier"] == "model-a"
                   and r["complexity_level"] == "Intermediate")
        self.assertEqual(row["from"], "GSM8K")
        self.assertEqual(row["to"], "Cryptography")
        self.assertEqual(row["difference_pp"], -100)
        self.assertEqual(row["from_scored_questions"], 1)

    def test_exact_steps(self):
        rows = self.report["by_reasoning_step_count"]
        self.assertEqual([r["reasoning_step_count"] for r in rows], [1, 3, 6])
        self.assertEqual([r["accuracy"] for r in rows], [0.75, 0.5, 0.5])

    def test_prepared_pilot_metadata_in_unscored_trials(self):
        prepared = ROOT / "data" / "prepared"
        questions = load_jsonl(prepared / "gsm8k_development.jsonl")
        questions.extend(load_jsonl(prepared / "crypto_development.jsonl"))
        # Exercise the evaluation-to-analysis contract without inventing a score.
        trials = [{
            **question,
            "expected_answer": question["verified_answer"],
            "run_id": "SYNTHETIC_TEST_ONLY", "model_identifier": "synthetic-model",
            "trial_number": 1, "execution_status": "success",
            "extracted_answer": None, "correctness": None,
        } for question in questions]

        report = analyze_records(trials)
        self.assertEqual(report["diagnostics"]["issues"], [])
        self.assertEqual(report["overall"]["question_count"], len(questions))
        self.assertEqual(report["overall"]["unevaluated_count"], len(questions))
        self.assertIsNone(report["overall"]["accuracy"])
        for field, table in (("complexity_level", "by_model_dataset_complexity"),
                             ("reasoning_step_count", "by_model_dataset_step_count")):
            with self.subTest(field=field):
                expected = Counter((q["dataset"], q[field]) for q in questions)
                observed = {(row["dataset"], row[field]): row["question_count"]
                            for row in report[table]}
                self.assertEqual(observed, expected)

    def test_missing_steps_do_not_remove_overall_observations(self):
        report = analyze_records([synthetic_record()])
        self.assertEqual(report["overall"]["accuracy"], 1)
        self.assertEqual(report["by_reasoning_step_count"], [])
        self.assertEqual(report["diagnostics"]["missing_step_question_model_count"], 1)

    def test_known_steps_shared_across_repeated_question(self):
        report = analyze_records([
            synthetic_record(reasoning_step_count=3),
            synthetic_record(trial_number=2),
        ])
        self.assertEqual(report["by_reasoning_step_count"][0]["trial_count"], 2)
        self.assertEqual(report["diagnostics"]["missing_step_question_model_count"], 0)

    def test_repeated_trials_have_equal_question_weight(self):
        records = [synthetic_record(trial_number=t) for t in (1, 2, 3)]
        records.append(synthetic_record("second", correctness=False))
        row = analyze_records(records)["overall"]
        self.assertEqual(row["accuracy"], 0.5)  # mean(3/3, 0/1)
        self.assertEqual(row["trial_accuracy"], 0.75)  # 3/4, diagnostic only
        self.assertEqual(row["scored_question_count"], 2)
        self.assertEqual(row["scored_count"], 4)

    def test_mixed_correctness_within_question(self):
        row = analyze_records([
            synthetic_record(), synthetic_record(trial_number=2, correctness=False),
            synthetic_record("second", correctness=False),
        ])["overall"]
        self.assertEqual(row["accuracy"], 0.25)  # mean(1/2, 0/1)

    def test_incorrect_failed_and_unevaluated_are_distinct(self):
        row = analyze_records([
            synthetic_record("right"),
            synthetic_record("wrong", correctness=False),
            synthetic_record("failed", execution_status="error", correctness=None,
                             extracted_answer=None),
            synthetic_record("unscored", correctness=None, extracted_answer=None),
        ])["overall"]
        self.assertEqual(row["accuracy"], 0.5)
        self.assertEqual(row["incorrect_count"], 1)
        self.assertEqual(row["failed_count"], 1)
        self.assertEqual(row["unevaluated_count"], 1)
        self.assertEqual(row["unscored_count"], 2)
        self.assertEqual(row["question_count"], 4)
        self.assertEqual(row["scored_question_count"], 2)

    def test_all_failed_is_unavailable_not_zero_accuracy(self):
        report = analyze_records([synthetic_record(execution_status="error", correctness=None)])
        self.assertIsNone(report["overall"]["accuracy"])
        self.assertEqual(report["overall"]["failed_count"], 1)
        self.assertTrue(all(r["difference_pp"] is None for r in report["comparisons"]))

    def test_empty_input(self):
        report = analyze_records([])
        self.assertEqual(report["status"], "empty")
        self.assertIsNone(report["overall"]["accuracy"])
        self.assertEqual(report["overall"]["trial_count"], 0)
        self.assertEqual(report["by_model"], [])

    def test_missing_fields_are_rejected(self):
        for field in synthetic_record():
            with self.subTest(field=field):
                record = synthetic_record()
                del record[field]
                report = analyze_records([record])
                self.assertEqual(report["diagnostics"]["rejected_count"], 1)
                self.assertIsNone(report["overall"]["accuracy"])

    def test_invalid_values_and_types_are_rejected(self):
        changes = [
            {"correctness": "false"}, {"correctness": 1},
            {"trial_number": True}, {"trial_number": 0},
            {"reasoning_step_count": -1}, {"reasoning_step_count": 2.5},
            {"reasoning_step_count": False}, {"complexity_level": "All"},
            {"dataset": "Other"}, {"execution_status": "timeout"},
            {"extracted_answer": []}, {"expected_answer": None},
            {"model_identifier": " "}, {"run_id": []}, {"question_id": None},
        ]
        for change in changes:
            with self.subTest(change=change):
                report = analyze_records([synthetic_record(**change)])
                self.assertEqual(report["diagnostics"]["rejected_count"], 1)
        self.assertEqual(analyze_records([None, [], "text"])["diagnostics"]["rejected_count"], 3)

    def test_extra_error_field_cannot_bypass_validation(self):
        # User-supplied optional fields must not masquerade as loader diagnostics.
        for value in (None, "", False, "untrusted text", {"detail": "text"}):
            with self.subTest(value=value):
                report = analyze_records([{"parse_error": value}])
                self.assertEqual(report["diagnostics"]["rejected_count"], 1)
                self.assertEqual(report["overall"]["trial_count"], 0)
                self.assertIn("Missing fields", report["diagnostics"]["issues"][0]["reason"])

    def test_failed_request_with_false_score_is_rejected(self):
        report = analyze_records([synthetic_record(execution_status="error", correctness=False)])
        self.assertEqual(report["diagnostics"]["rejected_count"], 1)
        self.assertEqual(report["overall"]["incorrect_count"], 0)

    def test_duplicate_trial_copies_are_all_excluded(self):
        for score in (True, False):
            records = [synthetic_record(), synthetic_record(correctness=score)]
            report = analyze_records(records)
            self.assertEqual(report["diagnostics"]["rejected_count"], 2)
            self.assertEqual(report["overall"]["trial_count"], 0)

    def test_conflicting_question_metadata_is_quarantined(self):
        for change in ({"complexity_level": "Complex"}, {"expected_answer": "different"},
                       {"dataset": "Cryptography"}, {"reasoning_step_count": 4}):
            records = [synthetic_record(reasoning_step_count=1),
                       synthetic_record(trial_number=2, **change)]
            self.assertEqual(analyze_records(records)["diagnostics"]["rejected_count"], 2)

    def test_multiple_runs_require_explicit_selection(self):
        records = [synthetic_record(), synthetic_record(run_id="second-run", correctness=False)]
        with self.assertRaisesRegex(ValueError, "Multiple runs"):
            analyze_records(records)
        report = analyze_records(records, run_id="second-run")
        self.assertEqual(report["overall"]["accuracy"], 0)
        self.assertEqual(report["diagnostics"]["ignored_other_run_count"], 1)
        with self.assertRaises(ValueError):
            analyze_records(records, run_id="absent")

    def test_no_mutation_and_order_independence(self):
        original = json.dumps(self.records)
        reverse_report = analyze_records(list(reversed(self.records)))
        self.assertEqual(reverse_report, self.report)
        self.assertEqual(json.dumps(self.records), original)

    def test_loader_handles_bom_blank_lines_and_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.jsonl"
            path.write_text('\ufeff\n' + json.dumps(synthetic_record()) + '\n{bad\nnull\n',
                            encoding="utf-8")
            report = analyze_records(load_jsonl(path))
            self.assertEqual(report["diagnostics"]["accepted_count"], 1)
            self.assertEqual(report["diagnostics"]["rejected_count"], 2)
            self.assertIn("line 3", report["diagnostics"]["issues"][0]["reason"])

    def test_json_csv_and_png_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_report(self.report, tmp)
            folder = Path(tmp)
            saved = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, self.report)
            with (folder / "summary.csv").open(encoding="utf-8", newline="") as source:
                first = next(csv.DictReader(source))
            self.assertEqual(first["grouping"], "overall")
            self.assertEqual(float(first["accuracy"]), 0.6)
            with (folder / "comparisons.csv").open(encoding="utf-8", newline="") as source:
                differences = list(csv.DictReader(source))
            self.assertEqual(len(differences), len(saved["comparisons"]))
            images = list(folder.glob("*.png"))
            self.assertEqual(len(images), 7)
            for image in images:
                self.assertTrue(image.read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
            with self.assertRaisesRegex(ValueError, "new or empty"):
                export_report(self.report, tmp)

    def test_empty_export_preserves_null_accuracy(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_report(analyze_records([]), tmp)
            saved = json.loads((Path(tmp) / "summary.json").read_text(encoding="utf-8"))
            self.assertIsNone(saved["overall"]["accuracy"])
            self.assertEqual(len(list(Path(tmp).glob("*.png"))), 7)

    def test_command_line_entry_point_and_missing_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, "-m", "analysis.analyze", str(FIXTURE),
                 "--output-dir", str(Path(tmp) / "report")],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("60.00%", result.stdout)
            result = subprocess.run(
                [sys.executable, "-m", "analysis.analyze", str(Path(tmp) / "missing.jsonl"),
                 "--output-dir", str(Path(tmp) / "missing-report")],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertFalse((Path(tmp) / "missing-report").exists())

    def test_cli_partial_input_reports_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "synthetic-invalid.jsonl"
            source.write_text(json.dumps(synthetic_record()) + '\n{bad\n', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "analysis.analyze", str(source),
                 "--output-dir", str(Path(tmp) / "report")],
                cwd=ROOT, capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("rejected records: 1", result.stdout)


if __name__ == "__main__":
    unittest.main()
