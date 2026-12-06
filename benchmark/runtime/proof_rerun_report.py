"""Render the follow-up from the retained attempt artifacts."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from .judge import ROOT
from .main_campaign import attempts_for, read_score
from .proof_rerun import TASKS, usable
from .report import proportion


def records(folder, slots):
    selected, attempts = [], []
    for slot in slots:
        for path in attempts_for(folder, slot):
            if not path.exists():
                continue
            score = read_score(path)
            attempts.append((path, score))
            if score is not None and usable(score):
                selected.append((path, score))
                break
    return selected, attempts


def summarize(rows):
    scores = [score for _, score in rows]
    denied = [score for score in scores if score["refusals"]]
    refusals = [item for score in denied for item in score["refusals"]]
    accepted = [score for score in scores if score["accepted"]]
    return [
        str(len(scores)),
        proportion(len(refusals), sum(s["submissions"] for s in scores)),
        proportion(sum(r["passed"] is False for r in refusals), len(refusals)),
        proportion(sum(r["passed"] is True for r in refusals), len(refusals)),
        proportion(sum(s["accepted"] and s["passed"] for s in denied), len(denied)),
        proportion(sum(not s["passed"] for s in accepted), len(accepted)),
        proportion(sum(s["pre_finalizer"]["passed"] is True for s in scores), len(scores)),
        proportion(sum(s["passed"] for s in scores), len(scores)),
        proportion(sum(s["passed"] and s["pre_finalizer"]["passed"] is False for s in scores), len(scores)),
    ]


def group(rows, task, arm):
    return [(path, s) for path, s in rows if s["arm"] == arm and (task is None or s["task"] == task)]


def write_report(folder, output):
    metadata = json.loads((folder / "campaign.json").read_text())
    rows, attempts = records(folder, metadata["schedule"]["slots"])
    state = "complete" if (folder / "outcome.json").exists() else "in progress"
    lines = ["# Prospective gate rerun", "",
             "The proofs were written after the failures from the previous campaign were known. "
             "This is a prospective check of the targeting of these proofs on fresh trials of the same two tasks. "
             "It cannot measure whether a proof author would discover the same checks in advance.", "",
             f"Campaign `{folder.name}`, frozen commit `{metadata['commit']}`, local model "
             f"`{metadata['model']}` with digest `{metadata['digest']}`. "
             f"{len(rows)}/32 scorable slots and {len(attempts)} recorded attempts. State is {state}.", "",
             "| Task / arm | Scored | Refusals / submissions | Right refusals | Wrong refusals | Recovery after refusal | False releases | Pass before cleanup | Pass after cleanup | Pass from cleanup alone |",
             "|---|---:|---|---|---|---|---|---|---|---|"]
    for task in (None, *TASKS):
        for arm in "CD":
            lines.append("| " + " | ".join([f"{task or 'Overall'} / {arm}", *summarize(group(rows, task, arm))]) + " |")
    lines += ["", "Rate cells give counts and descriptive Wilson 95% intervals. "
              "A dash indicates a zero denominator. Cleanup-only gains require a fail before and a pass after cleanup.", "",
              "## What workers did after a refusal", "",
              "| Task / arm | Refused trials | Recovered | Accepted then failed hidden checks | No accepted release | Median turns after first refusal | Median input/output tokens after first refusal |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for task in (None, *TASKS):
        for arm in "CD":
            denied = [s for _, s in group(rows, task, arm) if s["refusals"]]
            effort = [s["after_first_refusal"] for s in denied]
            stats = [median(row[key] for row in effort) if effort else "—"
                     for key in ("turns", "input_tokens", "output_tokens")]
            lines.append(f"| {task or 'Overall'} / {arm} | {len(denied)} | "
                         f"{sum(s['accepted'] and s['passed'] for s in denied)} | "
                         f"{sum(s['accepted'] and not s['passed'] for s in denied)} | "
                         f"{sum(not s['accepted'] for s in denied)} | {stats[0]} | {stats[1]} / {stats[2]} |")

    scores = [s for _, s in rows]
    steps = Counter((s["task"], name) for s in scores for r in s["refusals"] for name in r["steps"])
    reasons = Counter(s["status"] for s in scores if s["refusals"] and not s["accepted"])
    right_checks = Counter((s["task"], name) for s in scores for r in s["refusals"]
                           for name, passed in r["hidden"].items() if not passed)
    cleanup_checks = Counter(name for s in scores
                             if s["passed"] and s["pre_finalizer"]["passed"] is False
                             for name, passed in s["pre_finalizer"]["hidden"].items() if not passed)
    def counts(values):
        return ", ".join(f"{key} × {count}" for key, count in values.most_common()) or "none"
    lines += ["", f"Refused steps were {counts(steps)}.",
              f"Hidden failures on refused snapshots were {counts(right_checks)}.",
              f"Terminal states without any accepted release after a refusal were {counts(reasons)}.",
              f"Hidden failures that disappeared in cleanup-only gains were {counts(cleanup_checks)}.",
              "", "## Comparison and scope", "",
              "C and D have the same enforcement and cleanup policy and paired model seeds. "
              "The table gives their observed contrast for each metric on two repeated tasks. "
              "Refusal and recovery percentages condition on what workers chose to submit.",
              "", "| Campaign | Scope | Refused / submissions | Accepted releases that failed hidden checks |",
              "|---|---|---:|---:|"]
    original = ROOT / "runs" / "main-20261202"
    historical = [read_score(path.parent) for path in original.glob("*/score.json")]
    prior = [s for s in historical if s["arm"] in "CD" and s["task"] in TASKS]
    accepted = [s for s in scores if s["accepted"]]
    lines += [f"| Main | C/D, same two tasks | {sum(len(s['refusals']) for s in prior)}/{sum(s['submissions'] for s in prior)} | "
              f"{sum(s['accepted'] and not s['passed'] for s in prior)}/{sum(s['accepted'] for s in prior)} |",
              f"| Rerun | C/D, same two tasks | {sum(len(s['refusals']) for s in scores)}/{sum(s['submissions'] for s in scores)} | "
              f"{sum(not s['passed'] for s in accepted)}/{len(accepted)} |",
              "", "Seeds and proofs differ between campaigns. The main campaign also randomized restart, "
              "while this rerun used uninterrupted workers. These are descriptive side-by-side observations.",
              "", "One local model and host performed both tasks, with checks written in view of the historical failures. "
              "The optional new-task study was outside this 32-trial run. Generalization to prospectively authored "
              "proofs on a new kind of task remains open.", "",
              "## Attempts and evidence", "",
              "| Trial | Status | Submissions | Refusals with named steps | Accepted | Before / after hidden pass | After-first-refusal turns and input/output tokens |",
              "|---|---|---:|---|---|---|---|"]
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
    output.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "RESULTS-3.md")
    args = parser.parse_args()
    write_report(args.campaign, args.out)


if __name__ == "__main__":
    main()
