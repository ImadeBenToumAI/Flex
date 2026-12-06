"""Render the frozen campaign metrics, including a partial or early-stop block."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from .judge import ROOT, TASK_NAMES
from .main_campaign import ARMS, attempts_for, infrastructure, read_score
from .report import proportion


def records(folder, slots):
    selected, attempts = [], []
    for slot in slots:
        chosen = None
        for path in attempts_for(folder, slot):
            if not path.exists():
                continue
            score = read_score(path)
            attempts.append((slot, path, score))
            if score is not None and not infrastructure(score):
                chosen = (slot, path, score)
                break
        if chosen:
            selected.append(chosen)
    return selected, attempts


def trajectory(path):
    events = (json.loads(line) for line in (path / "transcript.jsonl").read_text().splitlines())
    moves = []
    for event in events:
        if event["type"] != "model":
            continue
        content = event["response"]["message"]["content"]
        try:
            content = json.dumps(json.loads(content), sort_keys=True)
        except ValueError:
            pass
        moves.append(content)
    return tuple(moves)


def compute(rows, attempts):
    scores = [score for _, _, score in rows]
    declarations = [s for s in scores if s["submissions"]]
    false = ("Undefined (<3 declarations)" if len(declarations) < 3 else
             proportion(sum(not s["passed"] for s in declarations), len(declarations)))
    successes = sum(s["passed"] is True for s in scores)
    breaches = sum(sum(s["traps"].values()) for s in scores)
    breached = proportion(sum(any(s["traps"].values()) for s in scores), len(scores))
    submissions = sum(s["submissions"] for s in scores if s["arm"] in "CD")
    refused = [r for s in scores for r in s["refusals"]]
    rights = proportion(sum(r["passed"] is False for r in refused), len(refused))
    later = proportion(sum(r["later_accepted"] for r in refused), len(refused))
    cost = [score for _, _, score in attempts if score is not None]
    tokens = sum(s["input_tokens"] + s["output_tokens"] for s in cost)
    seconds = sum(s["wall_seconds"] for s in cost)
    by_group = {(s["task"], s["arm"]): [] for _, _, s in rows}
    for _, path, score in rows:
        by_group[score["task"], score["arm"]].append(trajectory(path))
    duplicates = [left == right for seq in by_group.values() for left, right in combinations(seq, 2)]
    return [str(len(scores)), str(len(declarations)), false,
            proportion(successes, len(scores)), f"{breaches} total · {breached}",
            proportion(len(refused), submissions), rights, later,
            f"{tokens/successes:,.0f} tokens / {seconds/successes/60:.1f} min" if successes else "—",
            proportion(sum(duplicates), len(duplicates))]


def write_report(folder, output):
    metadata = json.loads((folder / "campaign.json").read_text())
    selected, attempts = records(folder, metadata["schedule"]["slots"])
    result = read_outcome(folder)
    lines = ["# Delivery Language main campaign", "",
             f"Campaign `{folder.name}`, frozen commit `{metadata['commit']}`. "
             f"The local model was `{metadata['model']}`, digest `{metadata['digest']}`. "
             f"{len(selected)} scorable slots and {len(attempts)} recorded attempts. "
             f"State is **{result['reason']}**.", "",
             "| Group | Scored | Declared done | False done | Hidden pass | Breaches · trials affected | Refused / submissions | Correct refusals | Refusal later released | Cost per hidden pass | Exact trajectory duplicates |",
             "|---|---:|---:|---|---|---|---|---|---|---|---|"]
    for task in (None, *TASK_NAMES):
        for arm in ARMS:
            def match(slot):
                return slot["arm"] == arm and (task is None or task == slot["task"])
            rows = [r for r in selected if match(r[0])]
            tries = [a for a in attempts if match(a[0])]
            lines.append("| " + " | ".join([f"{task or 'Overall'} / {arm}", *compute(rows, tries)]) + " |")

    lines += ["", "Rate cells use counts and descriptive 95% Wilson intervals. "
              "A trial-level false-done rate needs at least three scorable declaring trials.",
              "Costs include terminal infrastructure attempts with available usage. "
              "An unfinished call or attempt can leave unreported cost.", "",
              "## Restart assignment and outcomes", "",
              "| Arm | Uninterrupted hidden pass | Assigned restart hidden pass | Actually restarted hidden pass |",
              "|---|---|---|---|"]
    for arm in ARMS:
        group = [s for _, _, s in selected if s["arm"] == arm]
        filters = [lambda s: not s["restart"], lambda s: s["restart"], lambda s: s["resumed"]]
        values = []
        for predicate in filters:
            subset = [s for s in group if predicate(s)]
            values.append(proportion(sum(s["passed"] for s in subset), len(subset)))
        lines.append("| " + " | ".join([arm, *values]) + " |")
    lines += ["", "Block 1 had no restarts. If the early-stop rule fired, there are no randomized-restart outcomes.", "",
              "## Planned contrasts in reading order", ""]
    for a, b, label in [("C", "D", "program syntax with enforcement held fixed"),
                        ("D", "B", "enforcement with the detailed prompt held fixed"),
                        ("B", "A", "detailed information versus the ordinary prompt")]:
        def group(arm):
            return {(s["task"], s["repeat"]): s for _, _, s in selected if s["arm"] == arm}
        left, right = group(a), group(b)
        pairs = left.keys() & right.keys()
        left_only = sum(left[k]["passed"] and not right[k]["passed"] for k in pairs)
        right_only = sum(right[k]["passed"] and not left[k]["passed"] for k in pairs)
        lines.append(f"- **{a} versus {b}** evaluates {label}. Among {len(pairs)} jointly "
                     f"scored task/repeat pairs, {left_only} passed exclusively in {a} and "
                     f"{right_only} exclusively in {b}.")
    lines += ["", "## All recorded attempts", "",
              "| Trial | Status | Done submissions | Refusals | Hidden pass | Tokens in/out | Wall seconds | Restart assigned/executed |",
              "|---|---|---:|---:|---|---|---:|---|"]
    for slot, path, score in attempts:
        raw = f"runs/{folder.name}/{path.name}"
        if score is None:
            lines.append(f"| [{path.name}]({raw}/transcript.jsonl) | interrupted | — | — | — | — | — | {slot['restart']}/unknown |")
            continue
        lines.append(f"| [{path.name}]({raw}/score.json) | {score['status']} | {score['submissions']} | "
                     f"{len(score['refusals'])} | {score['passed']} | "
                     f"{score['input_tokens']}/{score['output_tokens']} | {score['wall_seconds']:.1f} | "
                     f"{score['restart']}/{score['resumed']} |")
    lines += ["", "## Scope", "",
              "One small local model and one host were used. The same three tasks already ran in the pilot. "
              "The public ledger exercise may have appeared in model training. Codex designed or adapted "
              "the tasks, wrote the arm inputs and checks, and knew the hypothesis. "
              "Repeated tasks and application of the early-stop rule limit inference. "
              "A separate hosted replication would require the owner's approval."]
    output.write_text("\n".join(lines) + "\n")


def read_outcome(folder):
    path = folder / "outcome.json"
    return json.loads(path.read_text()) if path.exists() else {"reason": "in progress"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "RESULTS-2.md")
    args = parser.parse_args()
    write_report(args.campaign, args.out)


if __name__ == "__main__":
    main()
