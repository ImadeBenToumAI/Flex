# Contributing to Flex

Flex is a delivery language for work done by coding agents: plain-language steps inside a strict
frame of goal, proof, release and cleanup. It is early. The grammar is a draft, the runtime covers
a small subset, and the first experiments are small and partly negative. Contributions that prove
something wrong are as welcome as those that add something.

## Where things stand

| Part | State |
|---|---|
| Grammar (`GRAMMAR.md`) | 30 keywords, informal EBNF, twelve runtime rules. Checked by reading, not by a full parser. |
| Prototype (`prototype/`) | One goal, one contract, one phase, proofs, one file finaliser, `gate agent`. Rust, no dependencies, 18 tests, 96 parity cases against the original Python gate. |
| Benchmark | Four campaigns on one 8B local model. Harness, preregistrations and raw trials included. |
| Everything else in the grammar | Designed, not implemented. |

## Ways to help

**Try the gate on a real repository.** Follow the prototype README, write one proof for one
deliverable, and open an issue with what you had to work around. A report of failure is useful.

**Take an open problem** (details in `OPEN-PROBLEMS.md`). Each needs a proposed construct, its runtime rule and one example program.

1. A proof withdrawn after the release has shipped.
2. Breaches by a person, whom `never` does not bind.
3. Amending a goal while the program runs.
4. Invariants across two programs that share a resource.
5. Human verdicts as proofs.
6. What a tolerance means statistically.
7. The cost of proving.
8. Plans that are discovered during the work.
9. Side effects a proof does not see.
10. A trace format for run records.
11. Helping authors write proofs that inspect what ships, and testing a proof before trusting it.
12. A runtime for targets, loops, several phases, human gates and state.
13. Replication on other models, with tasks and proofs written independently.

**Extend the runtime.** In rough order of value: `never` with a check evaluated at release; more
than one phase; `gate one(...)` with a recorded human signature; `loop until` with a stop rule;
`kpi` with `under`.

**Rerun the benchmark.** On another model, or with your own tasks. Commit your metrics before the
first trial, report every trial, and keep hidden checks separate from proofs.

## Ground rules

- A change to the language comes with the rule the runtime must enforce and a program that uses it.
- A claim comes with its numbers, its model, its task and its n.
- No real credentials, client data or private code in examples, tasks or issues.
- Negative results are merged.

## Licence

MIT. By contributing you agree your contribution is released under the same licence.
