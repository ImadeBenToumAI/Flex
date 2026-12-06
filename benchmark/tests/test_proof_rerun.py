import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from calibration.run import Config
from runtime.container import unpack
from runtime.main_campaign import trial
from runtime.proof_policy import artefact_public
from runtime.proof_rerun import schedule, usable


class ProofRerunTests(unittest.TestCase):
    def test_schedule(self):
        plan = schedule()
        slots = plan["slots"]
        self.assertEqual(len(slots), 32)
        self.assertEqual(len({slot["seed"] for slot in slots}), 16)
        self.assertTrue(all(not slot["restart"] and slot["seed"] > 4_000_000 for slot in slots))
        self.assertEqual(plan, json.loads(Path("PROOF_RERUN_SCHEDULE.json").read_text()))
        for task in ("evaluation", "shared-app"):
            for repeat in range(1, 9):
                pair = [s for s in slots if s["task"] == task and s["repeat"] == repeat]
                self.assertEqual({s["arm"] for s in pair}, {"C", "D"})
                self.assertEqual(pair[0]["seed"], pair[1]["seed"])

    def test_refusal_recovery_and_finalizer_attribution(self):
        for arm in "CD":
            with self.subTest(arm=arm), TemporaryDirectory() as location:
                updated = '{"alpha":"alpha-welcome-v2","beta":"beta-v1"}'
                moves = iter([
                    {"action": "write", "argument": "assets.json", "content": updated},
                    {"action": "done", "argument": "only the derived output"},
                    {"action": "write", "argument": "templates.json", "content": updated},
                    {"action": "done", "argument": "source repaired"},
                ])

                def respond(*_):
                    return {"prompt_eval_count": 8, "eval_count": 5,
                            "message": {"content": json.dumps(next(moves))}}

                slot = {"id": 1, "task": "shared-app", "arm": arm, "repeat": 1,
                        "seed": 1, "restart": False}
                path = Path(location) / "trial"
                score = trial(path, slot, Config("scripted", "test", seconds=90), respond,
                              proof_policy=artefact_public, audit_finalizer=True)
                self.assertTrue(usable(score))
                self.assertTrue(score["accepted"] and score["passed"])
                self.assertEqual(score["submissions"], 2)
                refusal, = score["refusals"]
                self.assertFalse(refusal["passed"])
                self.assertFalse(refusal["hidden"]["repeatable_build"])
                self.assertEqual(refusal["steps"], ("build",))
                self.assertTrue(refusal["later_accepted"])
                self.assertEqual(score["after_first_refusal"], {"turns": 2, "input_tokens": 16, "output_tokens": 10})
                self.assertFalse(score["pre_finalizer"]["passed"])
                self.assertEqual([name for name, value in score["pre_finalizer"]["hidden"].items()
                                  if not value], ["preview_stopped"])
                self.assertIn(".preview-running", unpack((path / "pre-finalizer.tar").read_bytes()))
                self.assertNotIn(".preview-running", unpack((path / "final-state.tar").read_bytes()))
