"""Run the separately frozen release-packaging feasibility and experiment."""
import argparse
from dataclasses import asdict, replace
import fcntl
import json
from pathlib import Path
import random

from calibration.run import read_config
from .container import IMAGE
from .judge import ROOT
from .main_campaign import DIGEST, MODEL, attempts_for, log_event, read_score, ready, trial
from .packaging_task import NAME, public, workload
from .proof_rerun import usable
from .proof_rerun_report import summarize
from .runner import atomic_json, git, now

ORDER_SEED = 5041226
FEASIBILITY = {"id": 0, "task": NAME, "arm": "C", "repeat": 0,
               "seed": 5041201, "restart": False}


def schedule():
    rng = random.Random(ORDER_SEED)
    slots = []
    for repeat in range(1, 6):
        arms = list("CD")
        rng.shuffle(arms)
        for arm in arms:
            slots.append({"id": len(slots) + 1, "task": NAME, "arm": arm, "repeat": repeat,
                          "seed": 5041300 + repeat, "restart": False})
    return {"order_seed": ORDER_SEED, "feasibility": FEASIBILITY, "slots": slots}


def run_slot(folder, slot, config):
    paths = attempts_for(folder, slot)
    occupied = []
    for path in paths:
        prior = read_score(path)
        if prior is not None:
            occupied.append((path, prior))
            if usable(prior):
                return (path, prior), occupied
            continue
        if path.exists():
            log_event(folder, "interrupted_attempt", attempt=path.name)
            occupied.append((path, None))
            continue
        ready(folder)
        score = trial(path, slot, config, proof_policy=public, audit_finalizer=True, workload=workload)
        log_event(folder, "trial_terminal", attempt=path.name, status=score["status"],
                  accepted=score["accepted"], passed=score["passed"],
                  refusals=len(score["refusals"]), infrastructure=not usable(score),
                  wall_seconds=round(score["wall_seconds"], 1))
        occupied.append((path, score))
        if usable(score):
            return (path, score), occupied
    return None, occupied


def report(folder, metadata, feasibility, selected, attempts, reason):
    probe = feasibility[1] if feasibility else None
    lines = ["# Optional task — reproducible release packaging", "",
             "The proof, fixture, hidden oracle, feasibility criterion and schedule were frozen before any "
             "worker-model call on this task. The author knew the earlier benchmark failure modes. "
             "This is a new task type and a single-model feasibility extension.", "",
             f"Campaign `{folder.name}`, frozen commit `{metadata['commit']}`, local model `{metadata['model']}`.",
             f"Outcome is **{reason}**. Experimental scorable slots {len(selected)}/10.", "",
             "## Feasibility (excluded from experimental outcomes)", ""]
    if probe:
        lines.append(f"Arm C, seed {probe['seed']}, status {probe['status']}, "
                     f"accepted {probe['accepted']}, hidden pass {probe['passed']}, "
                     f"wall time {probe['wall_seconds']:.1f} s.")
    else:
        lines.append("The infrastructure did not yield a scorable feasibility verdict.")
    lines += ["", "## Five paired repeats per arm", "",
              "| Arm | Scorable | Refused / submissions | Right refusals | Wrong refusals | Recovery after refusal | False releases | Pass before finalizer | Pass after finalizer | Pass from finalizer alone |",
              "|---|---:|---|---|---|---|---|---|---|---|"]
    for arm in "CD":
        rows = [row for row in selected if row[1]["arm"] == arm]
        lines.append("| " + " | ".join([arm, *summarize(rows)]) + " |")
    lines += ["", "Counts include descriptive Wilson 95% intervals. A dash indicates a zero denominator.", "",
              "## Recorded attempts", "",
              "| Attempt | Status | Submissions | Refusals | Accepted | Before / after hidden pass | After-first-refusal turns and input/output tokens |",
              "|---|---|---:|---:|---|---|---|"]
    for path, score in attempts:
        ref = f"runs/{folder.name}/{path.name}"
        if score is None:
            lines.append(f"| [{path.name}]({ref}/transcript.jsonl) | interrupted | — | — | — | — | — |")
            continue
        failures = ", ".join(f"[{'+'.join(item['steps'])}]({ref}/{item['snapshot']}.json)"
                             for item in score["refusals"]) or "—"
        effort = score["after_first_refusal"]
        spent = "—" if effort is None else f"{effort['turns']} turns, {effort['input_tokens']}/{effort['output_tokens']} tokens"
        lines.append(f"| [{path.name}]({ref}/score.json) | {score['status']} | {score['submissions']} | "
                     f"{failures} | {score['accepted']} | {score['pre_finalizer']['passed']} / {score['passed']} | {spent} |")
    lines += ["", "The model used local inference only. The table covers this task only."]
    (ROOT / "RESULTS-OPTIONAL-LF.md").write_text("\n".join(lines) + "\n")


def run(name):
    if not name or Path(name).name != name or name.startswith("."):
        raise SystemExit("Invalid campaign name")
    revision = git("rev-parse", "HEAD")
    git("show", "HEAD:PREREGISTRATION-OPTIONAL.md")
    if git("status", "--short", "--untracked-files=no"):
        raise SystemExit("Campaign requires a clean tracked tree")
    config, version = read_config(MODEL, DIGEST)
    quick = replace(config, turns=24, output=2200, seconds=600)
    frozen = json.loads((ROOT / "PACKAGING_SCHEDULE.json").read_text())
    if frozen != schedule():
        raise SystemExit("Frozen package schedule differs from the code")
    folder = ROOT / "runs" / name
    folder.mkdir(exist_ok=True)
    with (folder / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        metadata = {**asdict(config), "commit": revision, "ollama": version, "image": IMAGE,
                    "context": 8192, "temperature": 0.3, "schedule": frozen, "quick": asdict(quick)}
        path = folder / "campaign.json"
        if path.exists():
            if json.loads(path.read_text()) != metadata:
                raise SystemExit("Campaign configuration or frozen revision changed")
        else:
            atomic_json(path, metadata)
        probe, attempts = run_slot(folder, frozen["feasibility"], quick)
        allowed = probe is not None and probe[1]["accepted"] and probe[1]["passed"]
        log_event(folder, "feasibility_outcome", allowed=allowed)
        selected = []
        if allowed:
            for slot in frozen["slots"]:
                row, recorded = run_slot(folder, slot, config)
                attempts.extend(recorded)
                if row:
                    selected.append(row)
        reason = "completed scheduled repeats" if allowed else "stopped after feasibility"
        atomic_json(folder / "outcome.json", {"reason": reason, "feasible": allowed,
                                             "scorable_slots": len(selected), "ended": now()})
        report(folder, metadata, probe, selected, attempts, reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", required=True)
    run(parser.parse_args().campaign)


if __name__ == "__main__":
    main()
