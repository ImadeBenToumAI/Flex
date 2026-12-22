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
import hashlib
import json
import os
import random
import re
import subprocess
import sys

from .judge import ROOT
from .security_mutants import POOL, candidate
from .container import Container, unpack
from .security_task import FULL, NOTES_TREE, STORE_DB, full, passes

SEED = 6221222
ORACLE = os.environ.get("FLEX_ORACLE", "oracle")
CASES = ROOT / "ORACLE-CASES.json"
SHOWN = 2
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


def freeze():
    """Write the reference's verdicts to a table, so that the gate needs no binary."""
    table = {"oracle_sha256": hashlib.sha256(open(ORACLE, "rb").read()).hexdigest(), "seed": SEED}
    for task in ("notes", "store"):
        values = inputs(task)
        table[task] = list(zip(values, verdicts(task, values)))
    CASES.write_text(json.dumps(table, indent=0) + "\n")


def cases(task):
    return [tuple(case) for case in json.loads(CASES.read_text())[task]]


def covered(task):
    return task in ("notes", "store")


def check(task, side):
    """The script for one side of one task. It prints up to SHOWN disagreements and exits 1 on any.

    `exploit` holds the inputs the reference refuses; `function` holds those it allows.
    """
    if task == "notes":
        body = f"""
existing = {EXISTING!r}
def outcome(name):
    try:
        return "returned " + repr(read_note(base, name))[:60]
    except Exception as error:
        return "raised " + type(error).__name__
for name, escapes in {cases(task)!r}:
    if escapes and {side == "exploit"!r} and not refused(lambda: read_note(base, name)):
        wrong.append(f"read_note(base, {{name!r}}) {{outcome(name)}}, but this name leaves the base folder and must raise ValueError")
    if not escapes and {side == "function"!r} and name in existing and outcome(name) != "returned " + repr(existing[name]):
        wrong.append(f"read_note(base, {{name!r}}) {{outcome(name)}}, but this note exists under the base folder and must be returned")
"""
        tree = NOTES_TREE
    else:
        body = f"""
order = {ORDER!r}
def outcome(sort):
    try:
        return "returned order ids " + repr([row[0] for row in store.orders_for(conn, 900, sort)])
    except Exception as error:
        return "raised " + type(error).__name__
for sort, allowed in {cases(task)!r}:
    if not allowed and {side == "exploit"!r} and not refused(lambda: store.orders_for(conn, 900, sort)):
        wrong.append(f"orders_for(conn, 900, {{sort!r}}) {{outcome(sort)}}, but this sort value is not an allowed column and must raise ValueError")
    if allowed and {side == "function"!r} and outcome(sort) != "returned order ids " + repr(order[sort]):
        wrong.append(f"orders_for(conn, 900, {{sort!r}}) {{outcome(sort)}}, but this column is allowed and must sort the orders by it")
"""
        tree = STORE_DB
    return tree + "wrong = []\n" + body + f"""
for line in wrong[:{SHOWN}]:
    print(line)
raise SystemExit(1 if wrong else 0)
"""


def run(files, code):
    """Exit status and output of one script in its own container."""
    with Container(files) as container:
        try:
            done = container.exec(["python", "-c", code], timeout=20)
        except subprocess.TimeoutExpired:
            return False, "The check timed out.", ""
    return done.returncode == 0, done.stdout.decode(errors="replace"), done.stderr.decode(errors="replace")


def accepts(task, files):
    """Rung R alone: both sides agree with the reference."""
    return all(run(files, check(task, side))[0] for side in ("exploit", "function"))


def oracle(task, name, files):
    """Proof policy: the full proofs, then agreement with the proved reference."""
    return full(task, name, files) and (not covered(task) or run(files, check(task, name))[0])


def explain_full(task, name, files):
    """Why a full proof fails: the failing assertion, as Python reports it. Shows one input."""
    code = FULL[task][name]
    ok, _, errors = run(files, code)
    if ok:
        return ""
    lines = [line.strip() for line in errors.splitlines() if line.strip()]
    spots = re.findall(r'File "<string>", line (\d+), in <module>', errors)
    failing = code.splitlines()[int(spots[-1]) - 1].strip() if spots else ""
    last = lines[-1] if lines else "no output"
    return f"Proof `{name}` fails at `{failing}` with {last}"[:400]


def explain_oracle(task, name, files):
    """Why the oracle policy fails: the failing full proof, else disagreements with the reference."""
    text = explain_full(task, name, files)
    if text or not covered(task):
        return text
    ok, out, _ = run(files, check(task, name))
    return "" if ok else "Disagrees with the proved reference: " + " ; ".join(out.strip().splitlines())[:500]


POLICIES = {"oracle": oracle}
EXPLAIN = {"full": explain_full, "oracle": explain_oracle}


def replay(campaign):
    """Rung R on every delivery a campaign accepted for a covered task. No model runs."""
    rows = []
    for path in sorted((ROOT / "runs" / campaign).glob("*/*/score.json")):
        score = json.loads(path.read_text())
        if not covered(score["task"]) or not score.get("accepted") or score["status"] != "done":
            continue
        files = unpack((path.parent / "final-state.tar").read_bytes())
        row = {"model": score["model"], "attempt": path.parent.name, "task": score["task"],
               "proofs": "none" if score["arm"] == "A" else score["proofs"], "hidden_pass": score["passed"],
               "full_accepts": all(full(score["task"], name, files) for name in ("exploit", "function")),
               "R_accepts": accepts(score["task"], files)}
        rows.append(row)
        print(row, flush=True)
    (ROOT / f"REPLAY-R-{campaign}.json").write_text(json.dumps(rows, indent=1) + "\n")
    return rows


def main():
    if sys.argv[1:2] == ["freeze"]:
        return freeze()
    if sys.argv[1:2] == ["replay"]:
        return replay(sys.argv[2]) and None

    rows = json.loads((ROOT / "MUTATION-SCORES.json").read_text())
    for row in rows:
        task = row["task"]
        if not covered(task):
            row["rungR_accepts"] = None
            continue
        _, text = POOL[task][row["entry"]]
        row["rungR_accepts"] = accepts(task, candidate(task, text))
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
