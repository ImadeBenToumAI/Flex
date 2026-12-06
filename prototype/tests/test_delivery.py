import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from delivery import Tree, submit


PROGRAM = """goal "Deliver a checked artifact."
contract artifact
  clause "Artifact has the required contents." check `verify`
always "stop-preview"
phase 1 "Check"
  step artifact "Verify the artifact."
    proof `verify`
  release verified gate agent
"""


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "delivery.dl").write_text(PROGRAM)
        self.preview = self.root / ".preview-running"
        self.preview.touch()
        self.artifact = self.root / "artifact.txt"
        self.artifact.write_text("ready")
        self.registry = {
            "inputs": ["artifact.txt"],
            "checks": {"verify": [sys.executable, "-c",
                                 "assert open('artifact.txt').read() == 'ready'"]},
            "finalizers": {"stop-preview": {"remove_file": ".preview-running"}},
        }
        self.write_registry()

    def write_registry(self):
        (self.root / "delivery.json").write_text(json.dumps(self.registry))

    def submit(self):
        return submit(Tree(self.root), "delivery.dl", "delivery.json")

    def test_accepts_verified_artifact_and_cleanup_is_idempotent(self):
        first = self.submit()
        second = self.submit()
        self.assertEqual((first["status"], second["status"]), ("accepted", "accepted"))
        self.assertEqual(first["snapshot_sha256"], second["snapshot_sha256"])
        self.assertEqual(first["finalizer"]["status"], "removed")
        self.assertEqual(second["finalizer"]["status"], "already absent")

    def test_refusal_still_runs_cleanup(self):
        self.artifact.write_text("stale")
        result = self.submit()
        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["proofs"][0]["exit_code"], 1)
        self.assertFalse(self.preview.exists())

    def test_missing_input_runs_cleanup(self):
        self.artifact.unlink()
        self.assertEqual(self.submit()["status"], "error")
        self.assertFalse(self.preview.exists())

    def test_proof_edits_remain_in_snapshot_copy(self):
        self.registry["checks"]["verify"] = [
            sys.executable, "-c", "open('artifact.txt','w').write('scratch')",
        ]
        self.write_registry()
        self.assertEqual(self.submit()["status"], "accepted")
        self.assertEqual(self.artifact.read_text(), "ready")

    def test_changed_repository_refuses_even_if_snapshot_proof_passed(self):
        def simulate_worker_edit(*_):
            self.artifact.write_text("edited during proof")
            return {"passed": True, "exit_code": 0, "output": ""}

        with patch("delivery.run_proof", side_effect=simulate_worker_edit):
            result = self.submit()
        self.assertEqual(result["status"], "refused")
        self.assertIn("changed", result["error"])
        self.assertFalse(self.preview.exists())

    def test_timeout_refuses_and_finalizes(self):
        self.registry["timeout_seconds"] = 0.1
        self.registry["checks"]["verify"] = [sys.executable, "-c", "import time; time.sleep(20)"]
        self.write_registry()
        result = self.submit()
        self.assertEqual(result["status"], "refused")
        self.assertEqual(result["proofs"][0]["error"], "proof timed out")
        self.assertFalse(self.preview.exists())

    def test_interruption_still_runs_cleanup(self):
        with patch("delivery.run_proof", side_effect=KeyboardInterrupt):
            result = self.submit()
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error"], "interrupted")
        self.assertFalse(self.preview.exists())

    def test_cleanup_rejects_symlink_and_withholds_acceptance(self):
        self.preview.unlink()
        self.preview.symlink_to(self.artifact)
        result = self.submit()
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["finalizer"]["status"], "failed")
        self.assertEqual(self.artifact.read_text(), "ready")

    def test_cleanup_rejects_declared_input(self):
        self.registry["finalizers"]["stop-preview"]["remove_file"] = "artifact.txt"
        self.write_registry()
        with self.assertRaisesRegex(ValueError, "overlaps"):
            self.submit()
        self.assertEqual(self.artifact.read_text(), "ready")

    def test_trusted_policy_wins_over_candidate_proof_script(self):
        with tempfile.TemporaryDirectory() as directory:
            policy = Path(directory)
            (policy / "delivery.dl").write_text(PROGRAM)
            self.registry["proof_files"] = ["check.py"]
            self.registry["checks"]["verify"] = [sys.executable, "check.py"]
            (policy / "delivery.json").write_text(json.dumps(self.registry))
            (policy / "check.py").write_text("raise SystemExit(1)")
            (self.root / "check.py").write_text("raise SystemExit(0)")
            result = submit(Tree(self.root), "delivery.dl", "delivery.json", Tree(policy))
            self.assertEqual(result["status"], "refused")
            self.assertFalse(self.preview.exists())

    def test_example_acceptance_and_refusal_via_cli(self):
        demo = Path(__file__).resolve().parents[1] / "examples" / "demo.py"
        run = subprocess.run([sys.executable, str(demo)], capture_output=True, text=True, check=True)
        self.assertIn('"status": "refused"', run.stdout)
        self.assertIn('"status": "accepted"', run.stdout)
        self.assertEqual(run.stdout.count('"status": "removed"'), 2)
