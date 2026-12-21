# Flex

**A delivery language for work done by coding agents.**

You write the steps in plain language. Flex holds the frame around them: the goal, the proof that
each step is done, the release, and the cleanup that runs whatever happens. An agent executes the
steps. It cannot declare "done" without the proof passing.

```
goal "Deliver a reproducible offline kit in release.zip."
contract kit
  clause "The shipped ZIP contains the required files and matches a clean build." check `verify-kit`
always "stop-preview"
phase 1 "Package and verify"
  step archive "Update the version source and regenerate release.zip."
    proof `verify-kit`
  release offline-kit gate agent
```

**Status: early research prototype.** The grammar is a draft. The runtime covers a small subset.
The first experiments are small and partly negative. Read "What is and is not shown" before
relying on anything here.

## Try it in a minute

A Rust toolchain, no dependencies (tested on one Intel Mac so far). The example's own build and
check scripts are Python, so the demo also needs `python3`.

```sh
cd prototype
cargo run --release --example demo
```

The demo submits a stale release and is refused, rebuilds it and is accepted, and removes its
preview marker both times. To try the gate on your own repository, see
[prototype/README.md](prototype/README.md).

## What is in this repository

| Path | What it is |
|---|---|
| [GRAMMAR.md](GRAMMAR.md) | The language: 30 keywords, informal EBNF, twelve rules a runtime must enforce |
| [prototype/](prototype/) | A standalone release gate for the executable subset, in Rust with no dependencies, 18 tests. Ported from the original 264-line Python gate (tag `python-prototype`) and checked against it on 96 cases |
| [RATTLE.md](RATTLE.md) | How a Rattle verification could sit under a Flex proof. Designed, not run |
| [benchmark/](benchmark/) | The experiment harness, its preregistrations, reports and every raw trial record |
| [paper/PAPER.md](paper/PAPER.md) | The preprint draft |
| [paper/CLAIMS.md](paper/CLAIMS.md) | Every number we quote, with its model, task and sample size |
| [OPEN-PROBLEMS.md](OPEN-PROBLEMS.md) | Thirteen open problems |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to help |

## What is and is not shown

All experiments used one small local model (Qwen3 8B) on a handful of small tasks. Full detail and
caveats are in [paper/CLAIMS.md](paper/CLAIMS.md).

**Shown, on that model:**

- With a plain prompt, the agent declared "done" 14 times across 24 runs and was wrong 14 times.
- A proof gate is exactly as good as its proofs. Our first gate accepted 15 of 15 submissions and
  8 were wrong, because the proofs looked beside the deliverable.
- With proofs that check the shipped artefact rebuilt from source, the gate made 19 refusals, all
  justified (one task, five runs), and 20 releases, none wrong after cleanup. Those proofs were
  written after seeing the failures.
- Cleanup run by the runtime fixed what the agent left behind in 13 of 32 runs.

**Not shown:**

- That a Flex program beats the same content written as careful prose. One campaign found no
  difference, one found a large one on a very small effective sample.
- Anything about frontier coding agents.
- That the parts specific to Flex work: measured targets, phases that each end in a release,
  sign-off tiers by risk, skills, state, routines. They are designed in the grammar and **not
  implemented**.
- That Flex is first. Earlier work gates agents on evidence with more data; the paper names it.

## What runs today

One goal, one contract, one phase, steps with proofs, one file finaliser, `release … gate agent`.
Everything else in [GRAMMAR.md](GRAMMAR.md) is design.

## About the benchmark folder

It is published as it was produced, including a pilot that measured nothing. Four notes:

- The reports cite freeze commits. The benchmark's own git history is not included here, so those
  hashes cannot be verified from this repository.
- Its files were written before the language was named and still say "Delivery Language".
- A few reports mention `design-notes/…` files. Those are private working briefs and are not
  published.
- The `ledger` task adapts a public exercise from Exercism (MIT); its licence is kept in
  `benchmark/tasks/ledger/repo/LICENSE`.

## Contributing

Maintainers who try the gate on a real repository, language designers who take an open problem,
people who rerun the benchmark on other models, and critics are all welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## How this was made

Flex was developed by Imade Ben with two AI systems. Claude (Anthropic) drafted the grammar with
the author, designed the experiment and audited the results. Codex (OpenAI) built the runtime and
the benchmark and ran every trial. The author directed the work and is responsible for its
content. Neither company was involved or endorses this project.

## Licence

MIT. See [LICENSE](LICENSE).
