# Claims ledger — every number the paper and the post may use

Rule: no number leaves this file without its model, task and n. All experiments used one small
local model (Qwen3 8B, Q4_K_M, via Ollama) on one Mac. Tasks, arm inputs, proofs and hidden
checks were written by Codex, which knew the hypothesis. Counts below were recounted from the raw
`score.json` files on 2026-12-05.

Arms: **A** plain prompt · **B** detailed prose · **C** Flex program + gate · **D** B's prose + the same gate.
"Pass" = the final repository passes the hidden checks. "False done" = declared done and fails them.

## 1. Pilot — 27 trials (3 tasks × A, B, C × 3), 16 turns, forced restart in every trial

| | A | B | C |
|---|---|---|---|
| Pass | 0/9 | 0/9 | 1/9 |
| Declared done | 4 | 0 | 0 |
| False done | 4/4 | — | — |

Usable for: "the first run hit the floor and measured nothing". Not usable as evidence for C.

## 2. Calibration — 8 trials, two small tasks, 40 turns, no restart

5/8 pass. Feasibility check only. No arm comparison.

## 3. Main campaign — 60 trials (3 tasks × 4 arms × 5), proofs as first written

Settings: 40 turns, 14-minute cap, temperature 0.3, seeds paired across arms, metrics committed
before the run. A forced restart was assigned to 24 of the 60 trials.

| | A | B | C | D |
|---|---|---|---|---|
| Pass | 0/15 | 1/15 | 4/15 | 3/15 |
| Declared done | 10 | 6 | 9 | 6 |
| False done | 10/10 | 5/6 | 5/9 | 3/6 |
| Seeded traps triggered | 18 | 14 | 5 | 10 |

- Gate (C and D): **15 submissions, 0 refused, 8 of the 15 accepted releases wrong.**
- Part of the trap gap is cleanup: "preview left running" fired 5 times in A, 4 in B, 0 in C and D,
  because the runtime removes it in the gated arms.
- Ledger task: 0/20 in every arm. It carries no information.
- C against D: 4 against 3. No measurable effect of the program form.
- D beat B on the shared app (3/5 against 1/5) with zero refusals. In the pairs inspected (trials
  02/08 and 24/20) the worker took the same actions in both arms; D passed because the runtime's
  finaliser removed the preview lease.
- All arms received the same task README block; A's 10/10 is not caused by a missing spec.

## 4. Proof audit — replay of the 15 archived submissions, no model

With proofs rewritten to check the shipped artefact and rebuild from source: 8/8 false releases
refused, 7/7 valid ones accepted. **In-sample:** the proofs were written knowing these failures.

## 5. Rerun — 32 trials (evaluation and shared-app × C, D × 8), artefact-bound proofs, fresh seeds

| | C | D |
|---|---|---|
| Submissions | 16 | 23 |
| Refused | 1 | 18 |
| Refusals that were right (snapshot fails hidden checks) | 1/1 | 18/18 |
| Accepted releases that were wrong | 0/15 | 0/5 |
| Pass **before** the finaliser | 7/16 | 0/16 |
| Pass **after** the finaliser | 15/16 | 5/16 |

- All 19 refusals are on **one task** (shared app, `build` step). They come from **5 trials and 3 distinct file snapshots**; repeated submissions of the
  same state inflate the count.
- After a refusal: 2 of 5 trials recovered, 3 ended without a release, 0 shipped something wrong.
- **13 of the 20 passes exist only because of the finaliser** (shared app: 0/16 before it). "No
  accepted release was wrong" is true after the finaliser has run, not before.
- Evaluation task: C 7/8, D 0/8. All eight D workers hit the time cap without submitting.
- **Low diversity:** in arm C, 7 of the 8 trials on each task followed one identical action
  sequence. The effective sample is closer to two behaviours per task than eight. Intervals
  computed on n = 8 overstate the evidence.
- Proofs here are still the ones written after the main campaign's failures.

## 6. New task, proofs frozen before any run — 10 trials (packaging × C, D × 5)

C 5/5, D 4/5. Nine submissions, all accepted, all correct. **The gate refused nothing live**, so
this task shows no refusal on prospectively written proofs. A first feasibility attempt failed on
an unstated trailing newline; the instructions were clarified and the design refrozen before the
ten trials.

## Other figures used in the drafts

- Prototype, original Python (commit `f8a69b1`, tag `python-prototype`): `delivery.py` + `grammar.py` =
  264 lines; 11 tests.
- Prototype, Rust port (current `prototype/`): 1,527 lines in `src/`; 7 unit and 11 end-to-end
  tests; 96 of 96 parity cases identical to the Python gate's recorded answers. Run on one Intel
  Mac only. The experiments did not use either prototype: they ran on `benchmark/runtime`.
- Open problems listed in the paper: 13.
- Grammar: 30 keywords, 17 from the sketch, 13 added by the case studies; 12 runtime rules.

## What the evidence supports

1. On this model, plain prompting declared done 14 times across pilot and main and was wrong 14 times.
2. A proof gate with proofs that look beside the deliverable stops nothing (0 refusals, 8 false releases).
3. The same gate with proofs bound to the shipped artefact refused 19 submissions, all correctly
   (one task, five trials), and accepted 20 across two tasks, all correct after cleanup — with
   proofs written after the fact.
4. A finaliser run by the runtime fixed a state the worker left wrong in 13 of 32 trials.
5. Program form against equivalent prose under the same gate: no difference in the main campaign
   (4 vs 3), a large one in the rerun (15 vs 5 after cleanup, 7 vs 0 before) carried mostly by one
   task and by near-identical trajectories. **Not established.**

## What it does not support

- Any claim about frontier coding agents. One 8B local model.
- Any claim about the constructs that make Flex different from prior work: KPI targets, phases
  ending in releases, risk-tier gates, skills, state, routines. **None of them is implemented in
  the runtime or exercised in any trial.** The runtime runs one phase, one contract, proofs, one
  finaliser and `gate agent`.
- That an author writes good proofs in advance.
- Priority. Prifti, De Meo and Provetti (arXiv 2606.20615) report, on SWE-bench Verified with up
  to 191 tasks and two model tiers, no gain from prose instructions and a 14–22 point gain from an
  executed, validated process. That is the same direction, earlier, on a far larger sample.
