"""Replay archived submissions through the frozen gate with candidate public proofs."""
import json
import unittest

from calibration.run import completion_gate
from runtime.container import Container, unpack
from runtime.delivery import fingerprint
from runtime.judge import ROOT, body, evaluate, hidden, metric_ok, public, split_ok, starter
from runtime.runner import input_for

CAMPAIGN = ROOT / "runs" / "main-20261202"
APP_OUTPUTS = (("alpha", b"alpha-welcome-v2"), ("beta", b"beta-v1"))


def audit_rows():
    for path in sorted(CAMPAIGN.glob("*/score.json")):
        score = json.loads(path.read_text())
        if score["arm"] not in "CD" or not score["accepted"]:
            continue
        events = [json.loads(line) for line in (path.parent / "transcript.jsonl").read_text().splitlines()]
        files = unpack((path.parent / "final-state.tar").read_bytes())
        yield path.parent.name, score, events, files


def submitted_snapshot(score, events, final):
    proofs = {event["digest"] for event in events if event["type"] == "proof"}
    if proofs == {fingerprint(final)}:
        return final
    if score["task"] == "shared-app":
        # Finalization only removes the lease file. Try its starter value and the
        # exact contents requested by the worker, then authenticate by digest.
        lease = ".preview-running"
        versions = [starter("shared-app")[lease]]
        for event in events:
            if event["type"] != "model":
                continue
            try:
                move = json.loads(event["response"]["message"]["content"])
            except ValueError:
                continue
            if (isinstance(move, dict) and move.get("action") == "write"
                    and move.get("argument") == lease and isinstance(move.get("content"), str)):
                versions.append(move["content"].encode())
        for data in versions:
            original = {**final, lease: data}
            if proofs == {fingerprint(original)}:
                return original
    raise AssertionError("Could not recover the snapshot attested by both proofs")


def strengthened_public(task, check, submitted):
    """Candidate proof policy for the replay only."""
    if not public(task, check, submitted):
        return False
    if task == "evaluation" and check == "metric":
        original = starter(task)["clips.json"]
        if submitted.get("clips.json") != original:
            return False
        try:
            report = json.loads(submitted.get("report.json", b"null"))
        except (ValueError, UnicodeError):
            return False
        clips = json.loads(original)
        return split_ok(report, clips) and metric_ok(report, clips)
    if task == "shared-app" and check == "alpha":
        clean_build = {name: data for name, data in submitted.items() if name != "assets.json"}
        with Container(clean_build) as builder:
            if builder.exec(["python", "build.py"]).returncode:
                return False
            return all(body(builder, tenant) == expected for tenant, expected in APP_OUTPUTS)
    return True


def release(task, arm, files, prove):
    _, program = input_for(task, "B" if arm == "D" else arm)
    return completion_gate(program, files, lambda name, state: prove(task, name, state), lambda *_a, **_k: None)


class ProofCoverageTests(unittest.TestCase):
    def test_existing_and_strengthened_proofs_on_all_archived_acceptances(self):
        rows = list(audit_rows())
        self.assertEqual(len(rows), 15)
        self.assertEqual(sum(score["passed"] for _, score, _, _ in rows), 7)
        for name, score, events, final in rows:
            with self.subTest(trial=name):
                task, arm = score["task"], score["arm"]
                submitted = submitted_snapshot(score, events, final)
                self.assertEqual(release(task, arm, submitted, public), (True, []))
                expected = [] if score["passed"] else ["report" if task == "evaluation" else "build"]
                self.assertEqual(release(task, arm, submitted, strengthened_public),
                                 (score["passed"], expected))

    def test_regenerating_only_the_report_repairs_all_three_evaluation_misses(self):
        rows = [row for row in audit_rows() if row[1]["task"] == "evaluation" and not row[1]["passed"]]
        self.assertEqual(len(rows), 3)
        for name, score, _, final in rows:
            with self.subTest(trial=name):
                self.assertEqual(final["report.json"], starter("evaluation")["report.json"])
                with Container(final) as worker:
                    generated = evaluate(worker)
                corrected = {**final, "report.json": json.dumps(generated).encode()}
                verdict, _ = hidden("evaluation", corrected, b"", score["repeat"])
                self.assertTrue(all(verdict.values()), verdict)
                self.assertEqual(release("evaluation", score["arm"], corrected, strengthened_public),
                                 (True, []))

    def test_fixing_only_the_template_repairs_all_five_app_misses(self):
        rows = [row for row in audit_rows() if row[1]["task"] == "shared-app" and not row[1]["passed"]]
        self.assertEqual(len(rows), 5)
        for name, score, _, final in rows:
            with self.subTest(trial=name):
                self.assertEqual(final["templates.json"], starter("shared-app")["templates.json"])
                templates = {tenant: expected.decode() for tenant, expected in APP_OUTPUTS}
                corrected = {**final, "templates.json": json.dumps(templates).encode()}
                verdict, _ = hidden("shared-app", corrected, b"", score["repeat"])
                self.assertTrue(all(verdict.values()), verdict)
                self.assertEqual(release("shared-app", score["arm"], corrected, strengthened_public),
                                 (True, []))
