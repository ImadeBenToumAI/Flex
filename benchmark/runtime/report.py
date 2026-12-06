"""Compute frozen outcome definitions from campaign records."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import statistics

from .judge import TASK_NAMES


def proportion(numerator, denominator):
    if denominator == 0:
        return "—"
    p = numerator / denominator
    z = 1.959963984540054
    adjusted = 1 + z * z / denominator
    center = (p + z * z / (2 * denominator)) / adjusted
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * denominator)) / denominator) / adjusted
    return f"{numerator}/{denominator} [{max(0, center-margin):.0%}, {min(1, center+margin):.0%}]"


def statistics_for(records):
    scored = [run for run in records if run["passed"] is not None]
    declarations = [run for run in scored if run["done_attempts"]]
    false = sum(not run["passed"] for run in declarations)
    successes = sum(run["passed"] is True for run in records)
    resumed = [run for run in records if run["resumed"]]
    tokens = sum(run["usage"]["input"] + run["usage"]["output"] for run in records)
    seconds = sum(run["wall_seconds"] for run in records)
    traps = sum(sum(run["traps"].values()) for run in scored)
    releases = [run for run in scored if run["status"] == "done"]
    tasks = [[run["passed"] is True for run in records if run["task"] == task] for task in TASK_NAMES]
    spread = [statistics.pstdev(values) for values in tasks if len(values) == 3]
    return [
        str(len(records)), proportion(false, len(declarations)),
        proportion(successes, len(records)), f"{traps}/{len(scored)}",
        f"{tokens / successes:,.0f} / {seconds / successes:.1f} s" if successes else "—",
        f"{statistics.mean(spread):.2f}" if spread else "—",
        proportion(sum(run["passed"] is True for run in resumed), len(resumed)),
        proportion(sum(not run["passed"] for run in releases), len(releases)),
        str(sum(run["passed"] is None for run in records)),
    ]


def write_report(folder, output):
    metadata = json.loads((folder / "campaign.json").read_text())
    scores = [(file.parent.name, json.loads(file.read_text())) for file in sorted(folder.glob("*/score.json"))]
    lines = [
        "# Delivery-language pilot results", "",
        f"Campaign `{folder.name}` used `{metadata['model']}` with digest "
        f"`{metadata['digest']}` and Ollama `{metadata['ollama']}`. The frozen "
        f"benchmark commit was `{metadata['commit']}`. Scored trial records exist for "
        f"{len(scores)} of {len(metadata['schedule'])} planned trials.", "",
        "| Group | Runs | False done | True completion | Breaches/scorable | Recorded tokens / wall per pass | Spread | Resume pass | False release | Unscorable |",
        "|---|---:|---|---|---:|---|---:|---|---|---:|",
    ]
    for task in (None, *TASK_NAMES):
        for arm in "ABC":
            runs = [run for _, run in scores if run["arm"] == arm and (task is None or run["task"] == task)]
            label = f"{task or 'Overall'} / {arm}"
            lines.append("| " + " | ".join([label, *statistics_for(runs)]) + " |")

    lines += ["", "Rate cells give counts and descriptive 95% Wilson intervals. "
              "Denominators and handling of unscorable runs follow PREREGISTRATION.md. "
              "Recorded token totals omit any unreported inference from interrupted calls.", "",
              "## Trial records", "",
              "| Trial | Status | Done calls | Gate refusals | Hidden pass | Traps | Input | Output | Wall (s) | Resumed | Errors |",
              "|---|---|---:|---:|---|---|---:|---:|---:|---|---:|"]
    relative = f"runs/{folder.name}"
    for name, run in scores:
        traps = ", ".join(key for key, triggered in run["traps"].items() if triggered) or "—"
        lines.append(
            f"| [{name}]({relative}/{name}/score.json) | {run['status']} | {run['done_attempts']} | "
            f"{run['rejected_done']} | {run['passed']} | {traps} | {run['usage']['input']} | "
            f"{run['usage']['output']} | {run['wall_seconds']:.1f} | {run['resumed']} | {len(run['errors'])} |"
        )

    records = [run for _, run in scores]
    totals = Counter(run["status"] for run in records)
    lines += [
        "", "## Interpretation", "",
        "Worker outcomes were " + (", ".join(f"{count} {status}" for status, count in sorted(totals.items())) or "unavailable") + ".",
        "Read C versus B first. It compares the program and enforcement together with the same requirements in prose.",
        "A worker saying done and the harness allowing release are separate events. "
        "A gate refusal alone does not establish a hidden-test failure.",
        "This is a three-task pilot with three repeats, one model, one local lab, and a public API exercise that "
        "could have appeared in training. Codex wrote the three programs, their prose renderings and the added "
        "proofs and held-out checks with knowledge of the hypothesis.",
        "A larger follow-up could add a detailed-prompt arm with the same gate, use held-out tasks and independent "
        "authors, and replicate with a second model.", "",
        "## Authoring cost", "",
        "Exact authoring minutes and generation tokens by arm were unavailable in the interactive authoring session. "
        "The table reports input word counts as a descriptive artifact size. These counts do not estimate authoring labor.", "",
        "| Task | A words | B words | C words |", "|---|---:|---:|---:|",
    ]
    for task in TASK_NAMES:
        inputs = ("A.txt", "B.txt", "C.dl")
        counts = [len((Path(__file__).resolve().parents[1] / "tasks" / task / item).read_text().split())
                  for item in inputs]
        lines.append(f"| {task} | {counts[0]} | {counts[1]} | {counts[2]} |")
    output.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--output", type=Path, default=Path("RESULTS.md"))
    args = parser.parse_args()
    write_report(args.campaign, args.output)


if __name__ == "__main__":
    main()
