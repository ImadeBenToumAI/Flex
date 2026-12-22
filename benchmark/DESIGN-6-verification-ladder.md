# Design 6 — the verification ladder

Status: **design draft, 2026-12-22. Not a preregistration.** Nothing here is frozen, and no trial
of this study has run. Trial counts, models and tasks stay open until the results of campaign 5
(`PREREGISTRATION-5.md`) are read.

## The question

A Flex gate refuses "done" until its proofs pass. The earlier campaigns and the pilot of
campaign 5 show the limit of that: the gate accepts whatever its proofs miss. So the claim worth
testing is not "a gate helps". It is:

> **The stronger the verification behind the gate, the fewer wrong releases get through, and we
> can say at what cost in releases that never arrive.**

Formal proof (Rattle) is the top of that scale, not a separate topic.

## What is measured

Every trial ends in exactly one of three outcomes, counted over **all** trials of a cell:

| Outcome | Meaning |
|---|---|
| Right release | accepted, and correct according to the oracle |
| Wrong release | accepted, and not correct: the false "done" |
| No release | budget ran out, or the worker gave up |

Rates are over all trials, never "wrong over accepted": that ratio shrinks its own denominator
as gates get stricter and can fake a trend. Cost is reported beside them: turns, generated
tokens, refusals, wall time.

## The ladder

One variable changes between rungs: the proof policy of the gate. The task text is the same on
every rung (the Flex program `C.dl` and the README).

| Rung | Gate proofs | Language of the task | Exists today |
|---|---|---|---|
| 0 | none: the program is given, the gate accepts any "done" | Python | no, new |
| 1 | tests of the reported exploit only | Python | yes (C-reported) |
| 2 | tests of every class of the requirement | Python | yes (C-full) |
| 3 | property tests: generated inputs, fixed seeds | Python | no, new |
| 4 | formal proof against a written specification | Rattle | no, see below |

Arm A (plain request, no program) stays as a side reference. It is not a rung, because A against
any rung changes the text as well as the gate.

**The feedback channel is fixed.** On every rung the worker's `check` returns pass or fail and
nothing else, as today. A rung that returned counterexamples or proof errors would hand the
worker extra information, and a difference could then not be put down to proof strength.

## Proof strength, measured before any model runs

"Stronger" must be a number that does not depend on the models. For each task:

1. Fix a pool of wrong repairs, written before the new rungs: the incomplete repairs already in
   the tests, plus systematic variants (each defence removed or weakened one at a time).
2. Score each rung by the share of the pool its proofs reject. This is the rung's mutation
   score, and it is the x-axis of hypothesis 2.

This step needs no GPU, no model and no new machine. It can also show that two rungs are not
really different on a task, before any trial is spent on them.

## The oracle

Preregistration 4 admits a weakness: the full proofs and the hidden checks have one author and
cover the same classes, so few wrong releases on rung 2 is weak evidence. For this study the
oracle is rebuilt to be independent of the rungs:

- a reference implementation per task, and a large generated input set on which a release must
  agree with it; or
- checks written by someone who has not seen the rungs' proofs.

**Spec gap against verification gap.** Today every requirement the hidden checks test is written
in the README, so a wrong release is always a verification gap. The unscored traps (symlink
escape, quote stripping, remaining unpickling) are requirements a careful engineer would add and
the README does not state. They become the spec-gap instrument: reported per rung, separately.
No rung is expected to close a spec gap, formal proof included.

## Hypotheses

- **H1.** Any real gate (rungs 1 to 4) gives fewer wrong releases than rung 0.
- **H2.** Across rungs, the wrong-release rate falls as the mutation score rises.
- **H3.** On the proof rung, wrong releases against the independent oracle are rarer than on
  every test rung, and the no-release rate is higher.

H3 is stated against the independent oracle on purpose. "A proved program meets its own
specification" is true by construction and would test nothing. What can fail is the
specification, and that is what the independent oracle and the traps look at.

Each hypothesis can come out false, and the report says so in advance: a gate that only turns
wrong releases into no releases supports H1 and is still a poor result for delivery.

## The Rattle rung

Three facts set its shape:

- Rattle proves programs written in Rattle. It cannot prove a Python repair.
- The three current tasks depend on the filesystem, SQLite and pickle. They cannot be ported.
- A model that fails on the Rattle rung may fail because of the language, which was released on
  2026-12-17, and not because of the proof.

So the rung needs:

1. **Pure-core tasks.** The security decision of each task as a pure function, for example
   "is this path inside the base folder" on strings, with no I/O. The same pure core is written
   in Python for rungs 0 to 3 and in Rattle for rung 4, so the task is the same problem.
2. **A control: Rattle without proofs.** The same Rattle task, gate with tests only. The
   comparison of rung 4 with this control isolates the proof. The comparison of this control
   with the Python rungs shows the cost of the language alone.
3. **A feasibility step first, with no model.** Write and prove one reference solution of one
   pure core by hand on the built toolchain. If that cannot be done in reasonable time, there
   is no Rattle rung, and the study says so.

To be checked before deciding: whether a symbolic checker for Python (CrossHair is a candidate)
could serve as a top rung that stays in Python. It would be weaker than a proof and far more
comparable.

## Order of work

| Step | Needs | Decides |
|---|---|---|
| 1. Read campaign 5 | its results | which models are off the floor; how many trials a cell needs |
| 2. Wrong-repair pool and mutation scores of rungs 1 and 2 | no model | whether the rungs differ enough |
| 3. Rung 0 and rung 3, and the independent oracle | no model | the Python ladder |
| 4. Rattle feasibility: one core proved by hand | the built toolchain | whether rung 4 exists |
| 5. Pilot on real models, disclosed | one machine | caps, and that every rung can be worked |
| 6. Preregistration 6, then the run | the owner's go | — |

## Limits known now

Nine trials per cell, as in campaign 5, cannot carry a trend claim; the size is set at step 1.
A model at floor on a task carries no information on any rung. Tasks, rungs and the wrong-repair
pool come from one author unless someone else writes the oracle. Pure-core tasks are further
from real vulnerabilities than the current ones. A proof rung measures proof against a
specification written by the same author.
