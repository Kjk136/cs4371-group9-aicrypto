"""Exercise the saved-results dashboard without making model requests."""

import csv
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


class DashboardTest(unittest.TestCase):
    def test_overall_results_match_the_saved_comparison(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        actual = app.dataframe[0].value.set_index("Model")
        with (ROOT / "results/model-comparison/model_summary.csv").open(
            encoding="utf-8", newline=""
        ) as source:
            expected = list(csv.DictReader(source))
        self.assertEqual(len(actual), len(expected))
        for row in expected:
            result = actual.loc[row["model"]]
            self.assertEqual(result["Matches"], int(row["matches"]))
            self.assertEqual(result["Answered"], int(row["answered"]))
            self.assertEqual(result["Unscored"], int(row["blank"]))
            self.assertAlmostEqual(result["Match rate (%)"], 100 * float(row["match_rate"]), delta=0.05)

    def test_filters_and_unscored_answers(self):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        app.selectbox[0].select("Cryptography")
        app.selectbox[1].select("ollama/qwen3.5:9b")
        app.selectbox[2].select("Simple")
        app.run()
        self.assertFalse(app.exception)
        summary = app.dataframe[0].value.iloc[0]
        self.assertEqual((summary["Questions"], summary["Answered"], summary["Unscored"]), (30, 27, 3))
        answers = app.dataframe[2].value
        self.assertEqual(len(answers), 30)
        self.assertEqual((answers["Outcome"] == "Unscored").sum(), 3)
        self.assertEqual((answers["Outcome"] == "Match").sum(), summary["Matches"])


if __name__ == "__main__":
    unittest.main()
