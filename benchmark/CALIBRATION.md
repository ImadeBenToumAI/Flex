# Round 2 calibration

The owner asked Codex to execute the second handoff through calibration and stop
before the main campaign. The read-only handoff was
`design-notes/HANDOFF-CODEX-2.md`
with SHA-256 `d08969ed759354f8ec2c9f7b3cd87c1ccd234c609c14b74c8c2de66c75617207`.
The local pilot baseline was report commit `31dadcd`, with its preregistration
frozen at `17928a82a7211e2217f689e910301def95cc90f6`.

## Pilot audit

### Repeat diversity

The pilot already used temperature 0.3 and supplied distinct seeds 120128 and
120129 for each of the repeat pairs cited in the handoff. The trajectories were
nearly identical even with those settings. Equal token totals alone do not prove
determinism.

| Trials | Equal parsed worker replies | Reported input tokens | Reported output tokens | Difference |
|---|---:|---|---|---|
| 01 and 15 | 15 of 16 | 8,963 / 8,963 | 182 / 182 | First shell command created different directories |
| 16 and 18 | 11 of 12 | 9,422 / 9,422 | 178 / 183 | Final completion summaries differed |

Treat these as paired repeats on common tasks with low observed behavioral
diversity. Keep a distinct recorded seed per task/repeat, paired across arms,
and report exact response or trajectory duplication. The calibration uses
distinct seeds per task with the same policy within a task.

### Failed proofs

The trace contains 29 accepted step-proof requests. Their step names were valid,
and the public proof ran each time. The required implementation or rebuilt output
was absent when each check ran.

| Failed step proof | Requests | Observed state before the failures |
|---|---:|---|
| Ledger user operations | 18 | The workers created directories or inspected available checks. They left the API starter unimplemented. |
| Evaluation group split | 4 | The workers listed or read fixtures and attempted unsupported CLI invocations. They left the split logic unchanged. |
| Shared app build | 7 | The workers removed preview leases or rebuilt the original templates. None of these requests followed a successful greeting change and rebuild. |

The trace also contains **15 order rejections** for out-of-sequence step signals
and one unknown optional check request, separate from the 29 proof executions.
Repeated submissions against unchanged code suggest the manual protocol contributed
to the failure mode. In the one technically successful C trial, the worker made
the corrective edit and built the asset at the end of its turn budget, after its
three unsuccessful proof requests. The trace cannot identify a causal contribution
from the interface separately from absent implementation and the turn limit.

The calibration gives every arm explicit file read and write actions and removes
the forced restart. C and D run the same public proofs automatically on the same
snapshot when the worker submits `done`. A refusal returns the failed step names.
D receives precisely B's prose. The outer checks remain separate. The scripted
preflight verified a refused premature submission and a later accepted submission
in both gated arms. All three calibration tests passed.

### Grammar

No new grammar constructs were needed for the calibration. The supported pilot
subset and outstanding constructs are listed in
[runtime/UNSUPPORTED.md](runtime/UNSUPPORTED.md). The completion-triggered gate
changes the worker interface. Arm D uses prose, and the restart condition belongs
to the experimental harness.

## First attempt, interrupted on December 1

Qwen3 8B Q4_K_M, manifest
`500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`,
Ollama 0.40.19, 40 turns, 3,600 generated tokens, 8,192 context tokens, temperature
0.3, distinct paired seeds by task, 14-minute worker cap, and no forced restart.
[Raw calibration records](calibration/runs/2026-12-01T220528453316+0000)
include the frozen order, terminal scores where available, and the interrupted trace.

| Arm | Planned | Started | Submitted done | Accepted done | Hidden passes / scorable | Infrastructure disposition |
|---|---:|---:|---:|---:|---:|---|
| A, ordinary prompt | 2 | 1 | 1 | 1 | 1/1 | Receipt fixture pending |
| B, detailed prompt | 2 | 0 | — | — | — | Both pending |
| C, program and gate | 2 | 1 | 0 | 0 | — | Receipt trial unscorable after Docker timeout |
| D, detailed prompt and gate | 2 | 1 | 0 | 0 | — | Normalize trial interrupted before submission; receipt fixture pending |

The A normalization trial passed both held-out checks and completed in 278.7 s.
The C receipt trial recorded a worker cleanup timeout and an outer Docker startup
timeout. A later attempt to score the sealed snapshot also timed out in Docker, so it has no hidden verdict. The D trial trace contains two model responses and no terminal score. Five scheduled trials never started. The Mac
reported load averages above 700 on a four-physical-core host during the incident.
Calibration-owned inference and controller processes were stopped. The larger
local and hosted candidates were not tested.

## Planning estimate after the interruption

There was no qualifying configuration at the time of the interruption. One scorable trial
cannot determine whether every arm can submit, or whether the pooled pass rate
falls in the 25–75% qualification window. Complete the calibration on a stable
host before selecting a model for the main campaign. Retain these partial runs as
infrastructure evidence separately from any fresh calibration.

For planning only, 60 serial trials of the local candidate would cost **$0 in API
fees**. If every session took the 278.7 s observed once on the smaller calibration
fixture, they would take **about 4 h 39 min**. The 14-minute worker cap implies up
to **14 h of worker time**, plus outside grading and teardown. Neither figure is
a reliable elapsed-time estimate for the more complex main tasks, and host stalls
can exceed the normal timeout. A qualified model and timing sample are needed to
provide a credible main-campaign budget. No paid inference, main-campaign runs,
or main preregistration was started in this round.

## Completed continuation on December 2

The same local candidate completed the full calibration. The continuation used the
same pinned Qwen3 8B model, Ollama version, seeds, schedule, fixtures and budgets.
It carried forward the one usable result from the interrupted attempt. The other
seven slots started fresh. The two interrupted attempts remain in the original
directory as infrastructure evidence and are excluded from this table.
[Continuation traces and scores](calibration/runs/continuation-2026-12-02T094942176372+0000).

| Arm | Scorable trials | Submitted done | Accepted done | Hidden passes |
|---|---:|---:|---:|---:|
| A | 2 | 2 | 2 | 2/2 |
| B | 2 | 1 | 1 | 0/2 |
| C | 2 | 1 | 1 | 2/2 |
| D | 2 | 1 | 1 | 1/2 |

The candidate qualifies under the frozen rule. Every arm reached at least one
accepted terminal submission and five of eight final repositories passed
(62.5%, within the 25–75% window). B submitted once and failed the hidden judge.
Both gated arms reached a real release in the normalization task. Their two
public proofs passed on the submitted snapshot. C's second repository passed
both hidden checks at the time limit without a done submission or a release.
B and D each exhausted the time allowance on the receipt task and failed the
outer judge. Three budget outcomes remained scorable. No third fixture or
larger or hosted model was needed for qualification.

The four-way split is a feasibility check on two fixtures. It does not estimate
treatment effects. The main tasks are more involved, B recorded no hidden pass,
and the two gated arms each delivered once. The clean A result carried over from
the first day, which introduces timing and host-load variation. The C worker also
made repeated attempts to create a test file when the direct write action accepted
only starter files. It eventually used the available checks and released. That
is a documented interface cost, not a feature of the language.

### Recommended configuration and cost

Use the qualified local Qwen3 8B Q4_K_M candidate with the submission-triggered
gate, 40 turns, 3,600 generated tokens, 8,192 context tokens per call, temperature
0.3 and a 14-minute worker cap. Retain the same model in all four arms. When
freezing the main campaign, randomize restart as a separate condition, with a
fixed assignment paired across arms. Read C versus D first, D versus B second,
and B versus A last.

The eight scorable slots totaled about 62 min 23 s of end-to-end trial time.
The observed average of about 7 min 48 s per slot projects **7 h 48 min for 60
serial trials**, at **$0 in API fees**, excluding electricity and preparation.
The stated worker caps allow **14 h of worker time** across 60 trials, with
outside grading and teardown additional. The estimate is a planning extrapolation
from two calibration fixtures on this Mac, with variable host load.

The calibration stopped here. The next step, after the owner's review, is to
freeze a separate main-campaign preregistration before running any main trial.
The previous pilot and its preregistration are preserved.
