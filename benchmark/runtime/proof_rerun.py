"""Run the frozen prospective artefact-bound proof campaign."""
import argparse
from dataclasses import asdict
import fcntl
import json
from pathlib import Path
import random

from calibration.run import read_config
from .container import IMAGE
from .judge import ROOT
from .main_campaign import DIGEST, MODEL, attempts_for, infrastructure, log_event, read_score, ready, trial
from .proof_policy import artefact_public
from .runner import atomic_json, git, now

TASKS = ("evaluation", "shared-app")
ORDER_SEED = 4031226
SEED_BASE = 4031300


def schedule():
    rng = random.Random(ORDER_SEED)
    slots = []
    for repeat in range(1, 9):
        block = [(task, arm) for task in TASKS for arm in "CD"]
        rng.shuffle(block)
        for task, arm in block:
            slots.append({"id": len(slots) + 1, "task": task, "arm": arm, "repeat": repeat,
                          "seed": SEED_BASE + TASKS.index(task) * 8 + repeat, "restart": False})
    return {"order_seed": ORDER_SEED, "seed_base": SEED_BASE, "slots": slots}


def usable(score):
    return not infrastructure(score) and (score["pre_finalizer"]["passed"] is not None
                                          or score["status"] == "invalid snapshot")


def run_slot(folder, slot, config):
    for attempt in attempts_for(folder, slot):
        prior = read_score(attempt)
        if prior is not None:
            if usable(prior):
                return
            continue
        if attempt.exists():
            log_event(folder, "interrupted_attempt", attempt=attempt.name)
            continue
        ready(folder)
        score = trial(attempt, slot, config, proof_policy=artefact_public, audit_finalizer=True)
        log_event(folder, "trial_terminal", attempt=attempt.name, status=score["status"],
                  accepted=score["accepted"], passed=score["passed"],
                  pre=score["pre_finalizer"]["passed"], refusals=len(score["refusals"]),
                  infrastructure=not usable(score), wall_seconds=round(score["wall_seconds"], 1))
        if usable(score):
            return


def run(name):
    if not name or Path(name).name != name or name.startswith("."):
        raise SystemExit("Invalid campaign name")
    revision = git("rev-parse", "HEAD")
    git("show", "HEAD:PREREGISTRATION-3.md")
    if git("status", "--short", "--untracked-files=no"):
        raise SystemExit("Campaign requires a clean tracked tree")
    config, version = read_config(MODEL, DIGEST)
    plan = json.loads((ROOT / "PROOF_RERUN_SCHEDULE.json").read_text())
    if plan != schedule():
        raise SystemExit("Frozen schedule differs from the code")
    folder = ROOT / "runs" / name
    folder.mkdir(exist_ok=True)
    with (folder / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        metadata = {**asdict(config), "commit": revision, "ollama": version, "image": IMAGE,
                    "context": 8192, "temperature": 0.3, "schedule": plan}
        existing = folder / "campaign.json"
        if existing.exists():
            if json.loads(existing.read_text()) != metadata:
                raise SystemExit("Campaign configuration or frozen revision changed")
        else:
            atomic_json(existing, metadata)
        for slot in plan["slots"]:
            run_slot(folder, slot, config)
        atomic_json(folder / "outcome.json", {"reason": "all scheduled slots processed",
                                              "slots_processed": len(plan["slots"]), "ended": now()})
        from .proof_rerun_report import write_report
        write_report(folder, ROOT / "RESULTS-3.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", required=True)
    run(parser.parse_args().campaign)


if __name__ == "__main__":
    main()
