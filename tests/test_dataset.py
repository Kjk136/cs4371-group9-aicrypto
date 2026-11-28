"""Checks for the development dataset, source selection, and toy cipher."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from data import prepare


class DatasetTests(unittest.TestCase):
    def test_hand_worked_cbc_example(self):
        #  A xor 3 = 9 -> E; 4 xor E = A -> F; 7 xor F = 8 -> 3.
        answer, trace = prepare.toy_answer(3, [10, 4, 7])
        self.assertEqual(answer, 3)
        self.assertEqual([x["ciphertext"] for x in trace], [14, 15, 3])

    def test_all_toy_answers_with_independent_bitwise_reference(self):
        # This computes XOR as digit-by-digit binary addition and also reverses
        # every substitution/chaining step to check recovery of the plaintext.
        sbox = [12, 5, 6, 11, 9, 0, 10, 13, 3, 14, 15, 8, 4, 7, 1, 2]
        inverse = {value: i for i, value in enumerate(sbox)}
        records = prepare.crypto_records()
        self.assertEqual(len(records), 90)
        self.assertEqual(len({r["question"] for r in records}), 90)
        self.assertEqual(Counter(r["complexity_level"] for r in records),
                         {"Simple": 30, "Intermediate": 30, "Complex": 30})
        for row in records:
            previous = row["iv"]
            for block, entry in zip(row["plaintext_blocks"], row["reference_trace"]):
                bits = "".join(str((int(a) + int(b)) % 2)
                               for a, b in zip(f"{block:04b}", f"{previous:04b}"))
                mixed = int(bits, 2)
                expected = sbox[mixed]
                self.assertEqual(entry["xor_result"], mixed)
                self.assertEqual(entry["ciphertext"], expected)
                self.assertEqual(inverse[expected] ^ previous, block)
                previous = expected
            self.assertEqual(row["verified_answer"], f"{previous:X}")
            self.assertEqual(row["reasoning_step_count"], 2 * len(row["plaintext_blocks"]))

    def test_arithmetic_counts_operations_and_rejects_unsafe_syntax(self):
        self.assertEqual(prepare.arithmetic("16-3-4"), (9, 2))
        self.assertEqual(prepare.arithmetic("0.2*50"), (10, 1))
        with self.assertRaises(ValueError):
            prepare.arithmetic("__import__('os').getcwd()")

    def test_gsm_bad_annotations_do_not_enter_dataset(self):
        cases = ["<<2+2=5>>\n#### 5", "<<2+2=4>>\n#### 9",
                 "No marked calculations.\n#### 4", "<<1/0=0>>\n#### 0"]
        for answer in cases:
            with self.subTest(answer=answer):
                self.assertIsNone(prepare.gsm_record({"question": "q", "answer": answer}, 1))

    def test_source_selection_and_checked_in_outputs(self):
        groups = prepare.gsm_candidates()
        selected = prepare.select_gsm(groups)
        self.assertEqual(len(selected), 90)
        self.assertEqual(Counter(r["complexity_level"] for r in selected),
                         {"Simple": 30, "Intermediate": 30, "Complex": 30})
        files = prepare.build()
        for name, expected in files.items():
            self.assertEqual((prepare.ROOT / "prepared" / name).read_bytes(), expected, name)
        all_rows = selected + prepare.crypto_records()
        self.assertEqual(len({r["question_id"] for r in all_rows}), 180)
        for row in all_rows:
            self.assertEqual(row["review_status"], "pending_human_review")
            self.assertEqual(row["complexity_level"], prepare.level(row["reasoning_step_count"]))
            self.assertTrue(row["question"] and row["verified_answer"])

    def test_modified_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "source.jsonl"
            path.write_text(json.dumps({"question": "q", "answer": "#### 1"}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source hash"):
                prepare.gsm_candidates(path)


if __name__ == "__main__":
    unittest.main()
