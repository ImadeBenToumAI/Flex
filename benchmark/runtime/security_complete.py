"""How complete are the gate's proofs? Every rung, on repairs the proofs' author did not write.

    python3 -m runtime.security_complete own          # the author's own pool (development)
    python3 -m runtime.security_complete independent  # repairs by independent authors
    python3 -m runtime.security_complete deliveries RUNS...   # deliveries models made

Rungs: reported proofs, full proofs, class properties (P), proved reference (R, notes and
store). An independent entry counts as wrong only when its author's witness passes on this
repository's correct repair and fails on the entry; the hidden checks are reported beside it.
"""
import json
import sys

from .container import unpack
from .judge import ROOT
from .security_mutants import FILE, POOL, candidate
from .security_oracle import accepts, covered, run
from .security_property import code
from .security_task import FULL, HIDDEN, PUBLIC, TASKS, passes, starter


def rungs(task, files):
    table = lambda source: all(passes(files, source[task][check]) for check in ("exploit", "function"))
    hidden = sorted(name for name, check in HIDDEN[task].items() if not passes(files, check))
    return {"hidden_failed": hidden, "reported": table(PUBLIC), "full": table(FULL),
            "P": all(passes(files, code(task, check)) for check in ("exploit", "function")),
            "R": accepts(task, files) if covered(task) else None}


def own():
    rows = []
    for task in TASKS:
        for label, (what, text) in POOL[task].items():
            rows.append({"task": task, "entry": label, **rungs(task, candidate(task, text))})
            print(rows[-1], flush=True)
    return rows


def independent():
    rows = []
    for task in TASKS:
        path = ROOT / "independent" / f"{task}.json"
        if not path.exists():
            continue
        correct = candidate(task, POOL[task]["correct"][1])
        for entry in json.loads(path.read_text()):
            files = {**starter(task), FILE[task]: entry["file"].encode()}
            row = {"task": task, "entry": entry["label"], "kind": entry["kind"], "what": entry["what"]}
            if entry["kind"] == "wrong":
                row["witness_fails_on_entry"] = not run(files, entry["witness"])[0]
                row["witness_passes_on_correct"] = run(correct, entry["witness"])[0]
            rows.append({**row, **rungs(task, files)})
            print({key: value for key, value in rows[-1].items() if key != "what"}, flush=True)
    return rows


def deliveries(folders):
    rows = []
    for folder in folders:
        for path in sorted(ROOT.joinpath(folder).rglob("score.json")):
            score = json.loads(path.read_text())
            state = path.parent / "final-state.tar"
            if not score.get("accepted") or score.get("status") != "done" or not state.exists():
                continue
            rows.append({"run": folder, "model": score["model"], "attempt": path.parent.name, "task": score["task"],
                         "gate": "none" if score["arm"] == "A" else score["proofs"],
                         **rungs(score["task"], unpack(state.read_bytes()))})
            print(rows[-1], flush=True)
    return rows


def main():
    mode = sys.argv[1]
    rows = {"own": own, "independent": independent}[mode]() if mode != "deliveries" else deliveries(sys.argv[2:])
    (ROOT / f"COMPLETENESS-{mode}.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    main()
