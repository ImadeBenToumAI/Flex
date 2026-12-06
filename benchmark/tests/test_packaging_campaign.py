import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from calibration.run import Config, completion_gate
from runtime.main_campaign import trial
from runtime.packaging_campaign import schedule
from runtime.packaging_task import NAME, build, hidden, public, workload
from runtime.proof_rerun import usable


class PackagingTests(unittest.TestCase):
    def test_schedule_and_reserved_seed(self):
        plan = schedule()
        slots = plan["slots"]
        self.assertEqual(len(slots), 10)
        self.assertEqual(plan, json.loads(Path("PACKAGING_SCHEDULE.json").read_text()))
        self.assertNotIn(plan["feasibility"]["seed"], {slot["seed"] for slot in slots})
        for repeat in range(1, 6):
            pair = [s for s in slots if s["repeat"] == repeat]
            self.assertEqual({s["arm"] for s in pair}, {"C", "D"})
            self.assertEqual(pair[0]["seed"], pair[1]["seed"])

    def test_shipped_only_source_only_and_valid(self):
        _, program, files, _, _ = workload(NAME, "C")
        changed = {**files, "src/version.txt": b"1.1\n"}
        good_archive = build(changed)
        self.assertIsNotNone(good_archive)
        negatives = ({**files, "release.zip": good_archive}, changed)
        for snapshot in negatives:
            allowed, steps = completion_gate(program, snapshot,
                lambda check, state: public(NAME, check, state), lambda *_a, **_k: None)
            self.assertFalse(allowed)
            self.assertEqual(steps, ["archive"])
        valid = {**changed, "release.zip": good_archive}
        self.assertTrue(public(NAME, "package", valid))
        verdicts, _ = hidden(NAME, valid, b"", 3)
        self.assertTrue(all(verdicts.values()))

    def test_submission_refusal_repair_and_score(self):
        answers = iter([
            {"action": "write", "argument": "src/version.txt", "content": "1.1\n"},
            {"action": "done", "argument": "source changed"},
            {"action": "run", "argument": "python build.py"},
            {"action": "done", "argument": "ZIP regenerated"},
        ])

        def respond(*_):
            return {"prompt_eval_count": 8, "eval_count": 5,
                    "message": {"content": json.dumps(next(answers))}}

        with TemporaryDirectory() as location:
            slot = schedule()["slots"][0]
            score = trial(Path(location)/"scripted", slot, Config("scripted", "test", seconds=90),
                          respond, workload=workload, proof_policy=public, audit_finalizer=True)
            self.assertTrue(usable(score))
            self.assertTrue(score["accepted"] and score["passed"])
            self.assertTrue(score["pre_finalizer"]["passed"])
            refusal, = score["refusals"]
            self.assertFalse(refusal["passed"])
            self.assertEqual(refusal["steps"], ("archive",))
            self.assertTrue(refusal["later_accepted"])
