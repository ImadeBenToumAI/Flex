import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from calibration.run import CHECKS, Config, grade, input_for, work


class CalibrationTests(unittest.TestCase):
    def test_matched_prose_inputs_identical(self):
        for task in CHECKS:
            self.assertEqual(input_for(task, "B")[0], input_for(task, "D")[0])

    def test_receipt_hidden_cases_and_proofs_differ(self):
        _, _, files = input_for("receipt", "C")
        files["render.py"] = b"""def render(items, fee=0):
    def money(value):
        return f'${value//100}.{value%100:02d}'
    lines = [f'{name}: {money(value)}' for name, value in items]
    return '\\n'.join(lines + [f'TOTAL: {money(sum(value for _, value in items) + fee)}'])
"""
        self.assertTrue(all(grade("receipt", list(CHECKS["receipt"]), files).values()))

    def test_c_and_d_gate_refusal_and_approval(self):
        for arm in "CD":
            with self.subTest(arm=arm), TemporaryDirectory() as directory:
                sequence = iter([
                    {"action": "done", "argument": "premature"},
                    {"action": "write", "argument": "normalize.py",
                     "content": "def normalize(values):\n    return list(dict.fromkeys(v.strip().upper() for v in values if v.strip()))\n"},
                    {"action": "done", "argument": "finished"},
                ])

                def model(*_):
                    return {"prompt_eval_count": 20, "eval_count": 20,
                            "message": {"content": json.dumps(next(sequence))}}

                score = work("normalize", arm, Path(directory) / "trial",
                             Config("scripted", "test", seconds=90), 3, model)
                self.assertEqual((score["submissions"], score["refused"], score["status"]),
                                 (2, 1, "done"))
                self.assertTrue(score["passed"])


if __name__ == "__main__":
    unittest.main()
