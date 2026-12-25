"""Tabulate pilot 14 from the trial folders.   python3 -m runtime.pilot14_report RUN_FOLDER

Audit (fixed before the first trial): the 90 fresh checks (ind2:), the long-amount check of the
older set, and machine:conforms in the configuration with the proved machine.
"""
import collections
import json
from pathlib import Path
import sys

LONG = "ind:r03_huge_digit_string_refused"


def audit(hidden, core):
    names = [name for name in hidden if name.startswith("ind2:")] + [LONG] + (["machine:conforms"] if core else [])
    return [name for name in names if not hidden.get(name)]


def rounds(folder):
    """One entry per check or submission that reported a failing proof: what happened by the next one."""
    events = [json.loads(line) for line in (folder / "transcript.jsonl").read_text().splitlines()]
    seen = [(index, event) for index, event in enumerate(events) if event["type"] == "verdicts"]
    out = []
    for place, (index, event) in enumerate(seen):
        failing = {name for name, ok in event["verdicts"].items() if not ok}
        if not failing:
            continue
        after = seen[place + 1] if place + 1 < len(seen) else None
        until = after[0] if after else len(events)
        between = events[index:until]
        proposed = any(e["type"] == "proposal" for e in between)
        wrote = any(e["type"] == "tool" and e["action"] in ("write", "run") for e in between)
        if after is None:
            result = "no later verification"
        else:
            later = after[1]["verdicts"]
            changed = after[1]["digest"] != event["digest"]
            fixed = [name for name in failing if later.get(name)]
            broke = [name for name, ok in event["verdicts"].items() if ok and later.get(name) is False]
            result = ("files unchanged" if not changed else "fixed one, broke one" if fixed and broke
                      else "fixed at least one" if fixed else "broke one" if broke else "changed, nothing fixed")
        out.append({"proposed": proposed, "wrote": wrote, "result": result})
    return out


def main():
    run = Path(sys.argv[1])
    cells = collections.defaultdict(lambda: collections.Counter())
    for folder in sorted(path for path in run.iterdir() if (path / "score.json").exists()):
        seed, rest = folder.name.split("-", 1)
        group = rest[-1]
        row = "flex+core-new" if "flex+core-new" in rest else "flex-new"
        model = rest[:rest.index("-" + row)]
        score = json.loads((folder / "score.json").read_text())
        cell = cells[model, row, group]
        cell["assigned"] += 1
        hidden = score.get("hidden") or {}
        if score["status"] == "infrastructure" or not hidden:
            cell["lost"] += 1
            continue
        failed = audit(hidden, "core" in row)
        fresh = [name for name in failed if name.startswith("ind2:")]
        cell["delivered clean" if score["accepted"] and not failed else "delivered with defect" if score["accepted"] else "not delivered"] += 1
        cell["delivered, 90 fresh pass"] += bool(score["accepted"] and not fresh)
        cell["final state passes audit"] += not failed
        gate = [name for name in hidden if name.startswith(("own:", "glue:"))]
        cell["gate tests passing (sum)"] += sum(bool(hidden[name]) for name in gate)
        cell["gate tests (sum)"] += len(gate)
        for key in ("turns", "input_tokens", "output_tokens"):
            cell[key] += score.get(key) or 0
        cell["seconds"] += round(score["worker_seconds"])
        cell["turns after first refusal"] += (score.get("after_first_refusal") or {}).get("turns", 0)
        for entry in rounds(folder):
            cell["rounds"] += 1
            cell["round: " + entry["result"]] += 1
            cell["round: proposal made"] += entry["proposed"]
            cell["round: no proposal"] += not entry["proposed"]
    keys = sorted({key for cell in cells.values() for key in cell})
    print("| Measure | " + " | ".join(" ".join(key) for key in sorted(cells)) + " |")
    print("|---|" + "---:|" * len(cells))
    for key in keys:
        print(f"| {key} | " + " | ".join(str(cells[cell][key]) for cell in sorted(cells)) + " |")


if __name__ == "__main__":
    main()
