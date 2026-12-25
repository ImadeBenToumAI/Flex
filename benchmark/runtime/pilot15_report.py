"""Pilot 15 table: per row and model, what was delivered and what the frozen audit says of it.
python3 -m runtime.pilot15_report RUN_FOLDER"""
import collections
import json
import sys
from pathlib import Path

LONG = "ind:r03_huge_digit_string_refused"


def audit(hidden, core):
    names = ([name for name in hidden if name.startswith(("ind2:", "ind3:"))] + [LONG, "safe:understood"]
             + (["machine:conforms"] if core else []))
    return [name for name in names if not hidden.get(name)]


def main():
    root = Path(sys.argv[1])
    cells, lost = collections.defaultdict(collections.Counter), 0
    for folder in sorted(root.iterdir()):
        score = folder / "score.json"
        if not score.exists():
            continue
        result = json.loads(score.read_text())
        hidden = result.get("hidden") or {}
        if not hidden:
            lost += 1
            continue
        seed, rest = folder.name.split("-", 1)
        core = "core" in rest
        model = rest.split("-flex")[0]
        failing = audit(hidden, core)
        kind = ("delivered clean" if not failing else "delivered with defect") if result["accepted"] else "not delivered"
        cells[model, "flex+core-new2" if core else "flex-new2"][kind] += 1
        if result["accepted"] and failing:
            print(f"- defect: {folder.name}: {len(failing)} failing, e.g. {failing[:4]}")
    print("\n| Model | Row | Delivered clean | Delivered with defect | Not delivered |\n|---|---|---|---|---|")
    total = collections.Counter()
    for (model, row), count in sorted(cells.items()):
        total.update(count)
        print(f"| {model} | {row} | {count['delivered clean']} | {count['delivered with defect']} | {count['not delivered']} |")
    print(f"| all | | {total['delivered clean']} | {total['delivered with defect']} | {total['not delivered']} |")
    print(f"\nTrials without a score: {lost}")


if __name__ == "__main__":
    main()
