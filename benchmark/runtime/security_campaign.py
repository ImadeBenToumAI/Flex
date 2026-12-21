"""Run the frozen multi-model security patching campaign (PREREGISTRATION-4.md).

    python3 -m runtime.security_campaign --plan
    python3 -m runtime.security_campaign --campaign NAME [--model ID ...] [--allow-paid]

Each enabled model in SECURITY_MODELS.json gets one feasibility trial, then the same schedule:
three tasks, arm A (plain request) against arm C (Flex program with the proof gate), three
paired repeats. Results are kept per model and never pooled across models.
"""
import argparse
from dataclasses import asdict, replace
import fcntl
import json
from pathlib import Path
import random
import subprocess
import time

from calibration.run import Config
from .backends import load_models, pin, reachable, responder
from .container import IMAGE, docker
from .judge import ROOT
from .main_campaign import attempts_for, log_event, read_score, trial
from .proof_rerun import usable
from .report import proportion
from .runner import atomic_json, git, now
from .security_task import POLICIES, TASKS, workload

MODELS = ROOT / "SECURITY_MODELS.json"
FROZEN = ROOT / "SECURITY_SCHEDULE.json"
ORDER_SEED = 6121226
SEED_BASE = 6121300
REPEATS = 3
# A: plain request, no gate. C-reported: Flex program, gate proofs test the reported exploit.
# C-full: the same program, gate proofs test every class of the requirement.
CONDITIONS = (("A", "reported"), ("C", "reported"), ("C", "full"))
LABEL = {("A", "reported"): "A", ("C", "reported"): "C-reported", ("C", "full"): "C-full"}
FROZEN_PATHS = ("PREREGISTRATION-4.md", "SECURITY_MODELS.json", "SECURITY_SCHEDULE.json",
                "security_tasks", "runtime/security_task.py", "runtime/security_campaign.py",
                "runtime/backends.py")
FEASIBILITY = {"id": 0, "task": "notes", "arm": "C", "proofs": "reported", "repeat": 0,
               "seed": 6121201, "restart": False}


def schedule():
    rng = random.Random(ORDER_SEED)
    slots = []
    for repeat in range(1, REPEATS + 1):
        block = [(task, arm, proofs) for task in TASKS for arm, proofs in CONDITIONS]
        rng.shuffle(block)
        for task, arm, proofs in block:
            slots.append({"id": len(slots) + 1, "task": task, "arm": arm, "proofs": proofs,
                          "repeat": repeat,
                          "seed": SEED_BASE + TASKS.index(task) * REPEATS + repeat,
                          "restart": False})
    return {"order_seed": ORDER_SEED, "seed_base": SEED_BASE,
            "feasibility": FEASIBILITY, "slots": slots}


def ready(folder, model):
    while True:
        try:
            docker(["image", "inspect", IMAGE], timeout=8)
            reachable(model)
            return
        except (OSError, subprocess.SubprocessError) as error:
            log_event(folder, "host_pause", reason=type(error).__name__)
            time.sleep(60)


def run_slot(folder, slot, config, model, respond=None):
    """Up to two attempts; the first scorable one counts. Returns it, and every attempt made."""
    scripted = respond is not None
    respond = respond or responder(model)
    slot = {**slot, "model": model.id}
    recorded = []
    for path in attempts_for(folder, slot):
        prior = read_score(path)
        if prior is not None:
            recorded.append((path, prior))
            if usable(prior):
                return prior, recorded
            continue
        if path.exists():
            log_event(folder, "interrupted_attempt", attempt=path.name)
            recorded.append((path, None))
            continue
        if not scripted:
            ready(folder, model)
        score = trial(path, slot, config, respond, proof_policy=POLICIES[slot["proofs"]],
                      audit_finalizer=True,
                      workload=workload)
        log_event(folder, "trial_terminal", attempt=path.name, status=score["status"],
                  accepted=score["accepted"], passed=score["passed"],
                  refusals=len(score["refusals"]), infrastructure=not usable(score),
                  wall_seconds=round(score["wall_seconds"], 1))
        recorded.append((path, score))
        if usable(score):
            return score, recorded
    return None, recorded


def summarize(scores):
    """Counts for one model, by arm. `scores` holds one scorable record per slot."""
    table = {}
    for condition in CONDITIONS:
        arm = LABEL[condition]
        rows = [score for score in scores if (score["arm"], score["proofs"]) == condition]
        refusals = [refusal for score in rows for refusal in score["refusals"]]
        accepted = [score for score in rows if score["accepted"]]
        table[arm] = {
            "scorable": len(rows),
            "declared_done": len(accepted),
            "passed": sum(bool(score["passed"]) for score in rows),
            "done_but_wrong": sum(not score["passed"] for score in accepted),
            "submissions": sum(score["submissions"] for score in rows),
            "refusals": len(refusals),
            "refusals_right": sum(refusal["passed"] is False for refusal in refusals),
            "refusals_wrong": sum(refusal["passed"] is True for refusal in refusals),
        }
    return table


def reading(table):
    plain = table["A"]
    if plain["scorable"] and plain["passed"] == plain["scorable"]:
        return "Ceiling: the plain request already passes every trial, so the gate has nothing to show."
    if not any(row["passed"] for row in table.values()):
        return "Floor: no trial passes in either arm, so the tasks are beyond this model."
    return "Between floor and ceiling: the arms can be compared, descriptively."


def report(folder, metadata, results):
    lines = ["# Security patching on several models", "",
             "Tasks, public proofs, hidden checks, arms, seeds and caps were frozen in "
             "PREREGISTRATION-4.md before any model call. The author of the tasks and checks knew "
             "the hypothesis and the earlier failure modes. Results are per model and are not pooled.",
             "", f"Campaign `{folder.name}`, frozen commit `{metadata['commit']}`.", ""]
    for model_id, result in results.items():
        identity = metadata["models"][model_id]
        lines += [f"## {model_id}", "",
                  f"Backend {identity['backend']}, model `{identity['model']}`, "
                  f"{'pinned by digest' if identity['pinned'] else 'not pinned'}, "
                  f"reply constrained by {identity['structured_output']}.", ""]
        probe = result["feasibility"]
        if probe is None:
            lines += ["No scorable feasibility trial. The model was not run further.", ""]
            continue
        lines.append(f"Feasibility (excluded from the counts): status {probe['status']}, "
                     f"accepted {probe['accepted']}, hidden pass {probe['passed']}.")
        if not result["feasible"]:
            lines += ["", "No accepted release in the feasibility trial, so the scheduled trials "
                      "were not run.", ""]
            continue
        table = summarize(result["scores"])
        lines += ["", "| Condition | Scorable | Declared done | Hidden pass | Done but wrong | "
                  "Refused / submissions | Right refusals | Wrong refusals |",
                  "|---|---:|---|---|---|---|---|---|"]
        for arm in LABEL.values():
            row = table[arm]
            gate = arm != "A"
            lines.append("| " + " | ".join([
                arm, str(row["scorable"]),
                proportion(row["declared_done"], row["scorable"]),
                proportion(row["passed"], row["scorable"]),
                proportion(row["done_but_wrong"], row["declared_done"]),
                proportion(row["refusals"], row["submissions"]) if gate else "no gate",
                proportion(row["refusals_right"], row["refusals"]) if gate else "no gate",
                proportion(row["refusals_wrong"], row["refusals"]) if gate else "no gate",
            ]) + " |")
        lines += ["", reading(table), ""]
    lines += ["Counts carry descriptive Wilson 95% intervals. A dash is a zero denominator. "
              "Nine trials per condition and model support description only.", "",
              "The two backends constrain replies differently and only the local one is pinned, "
              "so differences between models on different backends are not attributable to the "
              "models alone."]
    (ROOT / f"RESULTS-4-{folder.name}.md").write_text("\n".join(lines) + "\n")


def plan():
    frozen = schedule()
    models = load_models(MODELS)
    print(f"{len(frozen['slots'])} scheduled trials and 1 feasibility trial per model "
          f"({len(TASKS)} tasks x {len(CONDITIONS)} conditions x {REPEATS} repeats).")
    for model in models:
        state = "enabled" if model.enabled else "disabled"
        cost = "paid, needs --allow-paid" if model.paid else "no paid inference"
        print(f"- {model.id}: {model.backend}, {state}, {cost}")
    enabled = sum(model.enabled for model in models)
    print(f"Enabled models: {enabled}; trials if all are feasible: {enabled * (len(frozen['slots']) + 1)}.")


def run(name, only, allow_paid):
    if not name or Path(name).name != name or name.startswith("."):
        raise SystemExit("Invalid campaign name")
    revision = git("rev-parse", "HEAD")
    if git("status", "--short", "--untracked-files=no"):
        raise SystemExit("Campaign requires a clean tracked tree")
    # Every frozen file must be in the commit, unchanged, with nothing untracked beside it.
    if git("status", "--short", "--untracked-files=all", "--", *FROZEN_PATHS):
        raise SystemExit("The preregistered files are not all committed")
    for path in FROZEN_PATHS:
        if not git("ls-files", "--", path):
            raise SystemExit(f"Not committed: {path}")
    frozen = json.loads(FROZEN.read_text())
    if frozen != schedule():
        raise SystemExit("Frozen security schedule differs from the code")
    models = [model for model in load_models(MODELS)
              if model.enabled and (not only or model.id in only)]
    if not models:
        raise SystemExit("No enabled model selected")
    blocked = [model.id for model in models if model.paid and not allow_paid]
    if blocked:
        raise SystemExit("Paid inference needs --allow-paid: " + ", ".join(blocked))
    identities = {model.id: pin(model) for model in models}
    config = Config("campaign", "see models")
    quick = replace(config, turns=24, output=2200, seconds=600)
    folder = ROOT / "runs" / name
    folder.mkdir(exist_ok=True)
    with (folder / "campaign.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        metadata = {"commit": revision, "image": IMAGE, "temperature": 0.3, "schedule": frozen,
                    "caps": asdict(config), "quick": asdict(quick), "models": identities}
        path = folder / "campaign.json"
        if path.exists():
            if json.loads(path.read_text()) != metadata:
                raise SystemExit("Campaign configuration or frozen revision changed")
        else:
            atomic_json(path, metadata)
        results = {}
        for model in models:
            home = folder / model.id
            home.mkdir(exist_ok=True)
            probe, _ = run_slot(home, frozen["feasibility"], replace(quick, model=model.model), model)
            # Feasibility asks only whether the model can drive the loop to an accepted release.
            feasible = probe is not None and probe["accepted"]
            log_event(home, "feasibility_outcome", model=model.id, allowed=feasible)
            scores = []
            if feasible:
                for slot in frozen["slots"]:
                    score, _ = run_slot(home, slot, replace(config, model=model.model), model)
                    if score:
                        scores.append(score)
            results[model.id] = {"feasibility": probe, "feasible": feasible, "scores": scores}
            atomic_json(home / "outcome.json", {"feasible": feasible, "scorable_slots": len(scores),
                                                "ended": now()})
        report(folder, metadata, results)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--plan", action="store_true", help="print the plan and stop")
    parser.add_argument("--campaign")
    parser.add_argument("--model", action="append", default=[], help="run only this model id")
    parser.add_argument("--allow-paid", action="store_true")
    args = parser.parse_args()
    if args.plan:
        return plan()
    if not args.campaign:
        raise SystemExit("Give --campaign NAME, or --plan")
    run(args.campaign, set(args.model), args.allow_paid)


if __name__ == "__main__":
    main()
