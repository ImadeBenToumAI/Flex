"""Public proofs for the prospective artefact-bound rerun."""
import json

from .container import Container
from .judge import body, metric_ok, public, split_ok, starter

APP_OUTPUTS = (("alpha", b"alpha-welcome-v2"), ("beta", b"beta-v1"))


def artefact_public(task, check, submitted):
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
