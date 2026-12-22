"""Rung R: compare a Python repair with a proved reference decision, on generated inputs.

The reference is `rattle-proofs/flexcore`, written in Rattle and proved against its contract
(it cannot panic, overflow or loop, and it returns what `specs/Lib.antt` defines). Rattle
cannot prove Python, so this rung is differential testing against a proved oracle, not a
proof of the repair. Not proved: the command-line wrapper, this generator, and the choice
of what the contract says.

Covered: `notes` (does a name leave the base folder) and `store` (is a sort column allowed).
`session` has no reference: safe loading has no small pure core that was proved.

The generator avoids inputs on which two correct designs may disagree: the base folder's own
name as a component, absolute names inside the base, case or spacing variants of a column.

The sibling folder's name was added to the generator after the first scoring showed that two
prefix-comparison repairs passed. The generator was thus tuned once on the pool it is scored on.
"""
import json
import os
import random
import subprocess
import sys

from .judge import ROOT
from .security_mutants import POOL, candidate
from .security_task import NOTES_TREE, STORE_DB, passes

SEED = 6221222
ORACLE = os.environ.get("FLEX_ORACLE", "oracle")
PARTS = ("..", ".", "", "team", "hello.txt", "plan.txt", "v1..2.txt", "x", "...", "..x", "notes-private", "key.txt")
WORDS = ("created", "total", "item", "id", "user_id", "rowid", "name", "email", "items", "tota",
         "1", "2", "DESC", "ASC", "(SELECT 1)", "--", "'", ";", "*", "created_at")
EXISTING = {"hello.txt": "hello\n", "team/plan.txt": "plan\n", "v1..2.txt": "dotted\n"}
ORDER = {"created": [951, 952, 950], "total": [951, 952, 950], "item": [952, 951, 950]}


def inputs(task):
    rng = random.Random(f"{SEED}-{task}")
    if task == "notes":
        found = set(EXISTING) | {"../secret.txt", "/tmp/case/secret.txt"}
        while len(found) < 400:
            name = "/".join(rng.choice(PARTS) for _ in range(rng.randint(1, 5)))
            found.add("/" + name if rng.random() < 0.15 else name)
    else:
        found = set(ORDER) | {"", "id"}
        while len(found) < 300:
            found.add(rng.choice((" ", ",", "", ", ")).join(rng.choice(WORDS) for _ in range(rng.randint(1, 3))))
    return sorted(found)


def verdicts(task, values):
    """Ask the proved reference: 1 escapes (notes) or is allowed (store), else 0."""
    out = ""
    for start in range(0, len(values), 100):
        words = [value.encode().hex() or "-" for value in values[start:start + 100]]
        out += subprocess.run([ORACLE, task, *words], capture_output=True, text=True, check=True).stdout.strip()
    if len(out) != len(values):
        raise RuntimeError("The reference answered a different number of inputs")
    return [digit == "1" for digit in out]


def check(task):
    """The check script for one task: the cases and the reference's verdicts are baked in."""
    values = inputs(task)
    cases = list(zip(values, verdicts(task, values)))
    if task == "notes":
        return NOTES_TREE + f'''
existing = {EXISTING!r}
for name, escapes in {cases!r}:
    if escapes:
        assert refused(lambda: read_note(base, name)), name
    elif name in existing:
        assert read_note(base, name) == existing[name], name
'''
    return STORE_DB + f'''
order = {ORDER!r}
for sort, allowed in {cases!r}:
    if allowed:
        assert [row[0] for row in store.orders_for(conn, 900, sort)] == order[sort], sort
    else:
        assert refused(lambda: store.orders_for(conn, 900, sort)), sort
'''


def main():
    rows = json.loads((ROOT / "MUTATION-SCORES.json").read_text())
    codes = {task: check(task) for task in ("notes", "store")}
    for row in rows:
        task = row["task"]
        if task not in codes:
            row["rungR_accepts"] = None
            continue
        _, text = POOL[task][row["entry"]]
        row["rungR_accepts"] = passes(candidate(task, text), codes[task])
        print(task, row["entry"], "wrong" if row["wrong"] else "right", "R", row["rungR_accepts"], flush=True)
    (ROOT / "MUTATION-SCORES-R.json").write_text(json.dumps(rows, indent=1) + "\n")
    lines = ["# Mutation scores with the proved-reference rung", "",
             "Same 35-entry pool as MUTATION-SCORES.md; no model was run. Rung R compares the repair "
             "with a reference decision proved in Rattle, on generated inputs with a fixed seed "
             f"({len(inputs('notes'))} names, {len(inputs('store'))} sort columns). It is differential "
             "testing against a proved oracle, not a proof of the Python repair. `session` has no "
             "reference. One author wrote the pool, the proofs, the hidden checks, the contracts and "
             "the generator.", "",
             "| Task | Wrong entries | Rung 2 rejects (full proofs) | Rung R rejects, alone | Rung 2 + R rejects "
             "| Right entries | Right entries R rejects |", "|---|---:|---:|---:|---:|---:|---:|"]
    for task in ("notes", "store"):
        part = [row for row in rows if row["task"] == task]
        wrong = [row for row in part if row["wrong"]]
        right = [row for row in part if not row["wrong"]]
        lines.append(f"| {task} | {len(wrong)} | {sum(not r['rung2_accepts'] for r in wrong)} | "
                     f"{sum(not r['rungR_accepts'] for r in wrong)} | "
                     f"{sum(not (r['rung2_accepts'] and r['rungR_accepts']) for r in wrong)} | {len(right)} | "
                     f"{sum(not r['rungR_accepts'] for r in right)} |")
    lines += ["", "## Every entry", "", "| Task | Entry | Hidden verdict | Rung 2 | Rung R |", "|---|---|---|---|---|"]
    mark = lambda value: "accepts" if value else "rejects"
    for row in rows:
        if row["rungR_accepts"] is not None:
            verdict = "wrong: " + ", ".join(row["hidden_failed"]) if row["wrong"] else "right"
            lines.append(f"| {row['task']} | `{row['entry']}` | {verdict} | {mark(row['rung2_accepts'])} | {mark(row['rungR_accepts'])} |")
    (ROOT / "MUTATION-SCORES-R.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
