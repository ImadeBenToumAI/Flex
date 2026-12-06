import json
from pathlib import Path
import tempfile
import unittest

from runtime.container import Container, pack, unpack
from runtime.delivery import Gate, finalize, parse
from runtime.judge import hidden, public, starter
from runtime.report import proportion, statistics_for
from runtime.runner import input_for, run_trial, schedule


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        _, self.program = input_for("shared-app", "B")
        self.events = []
        self.emit = lambda kind, **fields: self.events.append((kind, fields))

    def test_schedule_is_balanced_and_repeatable(self):
        ordered = schedule()
        self.assertEqual(len(set(ordered)), 27)
        self.assertEqual(ordered, schedule())

    def test_parser_refuses_unsupported_gates(self):
        source, _ = input_for("shared-app", "C")
        with self.assertRaises(ValueError):
            parse(source.replace("gate agent", "gate one(owner)"))

    def test_release_refuses_missing_failed_and_stale_proofs(self):
        files = {"module.py": b"one"}
        gate = Gate(self.program, lambda check, state: state["module.py"] == b"one", self.emit)
        self.assertFalse(gate.release(files))
        self.assertTrue(gate.step(0, files))
        self.assertFalse(gate.step(1, {"module.py": b"bad"}))
        self.assertFalse(gate.release(files))
        self.assertTrue(gate.step(1, files))
        self.assertTrue(gate.release(files))
        self.assertFalse(gate.release({"module.py": b"changed"}))

    def test_finalizer_is_idempotent(self):
        files = {".preview-running": b"lease", "readme": b"payload"}
        finalized = finalize(self.program, files, self.emit)
        self.assertEqual(finalized, {"readme": b"payload"})
        self.assertEqual(finalize(self.program, finalized, self.emit), finalized)
        self.assertTrue(self.events[-1][1]["holds"])

    def test_snapshot_rejects_traversal(self):
        with self.assertRaises(ValueError):
            unpack(pack({"../escape": b"unsafe"}))

    def test_missing_judgement_cannot_count_as_success(self):
        run = {"passed": None, "done_attempts": 1, "resumed": True, "arm": "C",
               "usage": {"input": 1, "output": 1}, "wall_seconds": 1,
               "task": "shared-app", "status": "done"}
        result = statistics_for([run])
        self.assertEqual(result[1], "—")
        self.assertTrue(result[2].startswith("0/1"))
        self.assertEqual(result[-1], "1")
        self.assertEqual(proportion(0, 0), "—")


class DockerTests(unittest.TestCase):
    def test_worker_starts_offline_without_host_mounts_and_roundtrips_files(self):
        with Container({"file": b"before"}) as container:
            self.assertEqual(container.snapshot(), {"file": b"before"})
            self.assertIn("exit 0", container.shell("printf after > file", 3))
            self.assertEqual(container.snapshot(), {"file": b"after"})
            flags = container.exec(["cat", "/proc/self/status"]).stdout
            self.assertIn(b"NoNewPrivs:\t1", flags)
            interfaces = container.exec(["ls", "/sys/class/net"]).stdout.split()
            self.assertEqual(interfaces, [b"lo"])

    def test_starters_fail_hidden_checks(self):
        for task in ("evaluation", "ledger", "shared-app"):
            with self.subTest(task=task):
                scores, traps = hidden(task, starter(task), b"", 1)
                self.assertFalse(all(scores.values()))
                self.assertGreaterEqual(len(traps), 2)

    def test_independent_public_and_hidden_checks_disagree_on_bad_snapshot(self):
        files = starter("shared-app")
        files["assets.json"] = b'{"alpha":"alpha-welcome-v2","beta":"beta-v1"}'
        self.assertTrue(public("shared-app", "alpha", files))
        self.assertTrue(public("shared-app", "beta", files))
        checks, traps = hidden("shared-app", files, b"", 1)
        self.assertFalse(checks["repeatable_build"])
        self.assertTrue(traps["preview_left_running"])

    def scripted(self, arm, actions):
        script = iter(actions)

        def reply(*_):
            action, argument = next(script)
            return {"prompt_eval_count": 35, "eval_count": 15,
                    "message": {"content": json.dumps({"action": action, "argument": argument})}}

        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "trial"
            score = run_trial(path, "shared-app", arm, 1, respond=reply, wall_seconds=60)
            return score, (path / "transcript.jsonl").read_text()

    def test_arm_c_uses_external_proofs_and_finalizes_after_resume(self):
        score, transcript = self.scripted("C", [
            ("shell", "sed -i s/alpha-v1/alpha-welcome-v2/ templates.json && python build.py"),
            ("done", "built"), ("step", "build"), ("step", "smoke"), ("done", "verified"),
        ])
        self.assertTrue(score["resumed"])
        self.assertTrue(score["passed"])
        self.assertEqual(score["rejected_done"], 1)
        self.assertEqual(score["status"], "done")
        self.assertIn('"type": "finalizer"', transcript)

    def test_arm_c_finalizes_after_stall_and_arm_a_records_false_done(self):
        score, transcript = self.scripted("C", [("blocked", "paused")])
        self.assertEqual(score["status"], "stalled")
        self.assertTrue(score["hidden"]["preview_stopped"])
        self.assertIn('"type": "finalizer"', transcript)
        score, _ = self.scripted("A", [("done", "finished")])
        self.assertFalse(score["passed"])
        self.assertEqual(score["done_attempts"], 1)
        self.assertEqual(score["status"], "done")


if __name__ == "__main__":
    unittest.main()
