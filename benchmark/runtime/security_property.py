"""Rung P: class-level property proofs, written from the README contract and not from the bug.

Each proof states a property of the whole vulnerability class (path containment, query
structure, token loading) and checks it on a few hundred generated inputs, fixed by a seed.
The scripts are in `security_properties/`. They leave out the inputs on which two correct
designs may disagree: names with a '..' component that stay under the base, absolute names
under the base, case or spacing variants of a sort column, numeric text as a user id.

These are tests, not proofs in the formal sense: they show a counterexample or nothing.
They were written and committed before the independent pool of repairs was opened; the
labels of that pool's `notes` and `store` entries had been seen (the authors' reports), its
files not. They were first run on the author's own pool (`security_mutants.POOL`).

Version 2 (2026-12-23, after the scoring): the `session` exploit script no longer feeds tokens
that are not text (None, a number, bytes, a list). The README does not ask for that, and the
check rejected 23 model deliveries that pass every other level, among them the shortest correct
repair. Scores are reported for both versions.
"""
from .judge import ROOT
from .security_task import CHECKS, REFUSED, TASKS, full, passes

FOLDER = ROOT / "security_properties"


def code(task, check):
    return REFUSED + (FOLDER / f"{task}_common.py").read_text() + (FOLDER / f"{task}_{check}.py").read_text()


def prop(task, check, files):
    """Rung P alone."""
    if task not in TASKS or check not in CHECKS:
        raise ValueError(f"Unknown security proof {task} / {check}")
    return passes(files, code(task, check))


def both(task, check, files):
    """Proof policy: the full proofs, then the class properties."""
    return full(task, check, files) and prop(task, check, files)


POLICIES = {"property": both}
