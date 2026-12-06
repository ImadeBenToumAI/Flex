import json
from pathlib import Path
import tempfile
import unittest

from calibration.run import Config
from runtime.container import unpack
from runtime.main_campaign import repo_path, schedule, trial
from runtime.main_report import compute


class MainCampaignTests(unittest.TestCase):
    def test_schedule_is_balanced_and_frozen(self):
        plan = schedule()
        slots = plan["slots"]
        self.assertEqual(len(slots), 60)
        self.assertEqual(sum(slot["restart"] for slot in slots), 24)
        self.assertTrue(all(not slot["restart"] for slot in slots[:12]))
        self.assertEqual(plan, json.loads(Path("MAIN_SCHEDULE.json").read_text()))
        for block in range(5):
            self.assertEqual(len({(s["task"], s["arm"]) for s in slots[12*block:12*block+12]}), 12)
        for task in plan["restart_repeats"]:
            for repeat in range(1, 6):
                pair = [s for s in slots if s["task"] == task and s["repeat"] == repeat]
                self.assertEqual(len({(s["seed"], s["restart"]) for s in pair}), 1)

    def test_relative_paths(self):
        self.assertTrue(repo_path("tests/new.py"))
        for path in ("../escape", "/tmp/file", ".", ""):
            self.assertFalse(repo_path(path))

    def test_new_file_restart_and_independently_scored_refusal(self):
        for arm in "ABCD":
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as temp:
                moves = [{"action": "write", "argument": "tests/new.py", "content": "value = 1\n"}]
                if arm in "CD":
                    moves.append({"action": "done", "argument": "premature"})
                moves.extend([
                    {"action": "write", "argument": "templates.json",
                     "content": '{"alpha":"alpha-welcome-v2","beta":"beta-v1"}'},
                    {"action": "run", "argument": "python build.py && rm -f .preview-running"},
                    {"action": "done", "argument": "ready"},
                ])
                replies = iter(moves)

                def respond(*_):
                    return {"prompt_eval_count": 1, "eval_count": 1,
                            "message": {"content": json.dumps(next(replies))}}

                slot = {"id": 13, "task": "shared-app", "arm": arm, "repeat": 2,
                        "seed": 1, "restart": True}
                path = Path(temp) / "trial"
                score = trial(path, slot, Config("scripted", "test", seconds=90), respond)
                self.assertEqual(score["status"], "done")
                self.assertTrue(score["resumed"] and score["passed"])
                state = unpack((path / "final-state.tar").read_bytes())
                self.assertEqual(state["tests/new.py"], b"value = 1\n")
                if arm in "CD":
                    refusal, = score["refusals"]
                    self.assertFalse(refusal["passed"])
                    self.assertTrue(refusal["later_accepted"])
                    self.assertEqual(refusal["steps"], ("build",))
                    self.assertTrue((path / "refusal-01.tar").exists())
                summary = compute([(slot, path, score)], [(slot, path, score)])
                self.assertTrue(summary[2].startswith("Undefined"))
