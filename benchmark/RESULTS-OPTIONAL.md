# Optional task — reproducible release packaging

The proof, fixture, hidden oracle, feasibility criterion and schedule were frozen before any worker-model call on this task. The author knew the earlier benchmark failure modes. This is a new task type and a single-model feasibility extension.

Campaign `optional-packaging-20261205`, frozen commit `c383467e1364d1c1190b674acf3a414141e0e1f7`, local model `qwen3:8b`.
Outcome is **stopped after feasibility**. Experimental scorable slots 0/10.

## Feasibility (excluded from experimental outcomes)

Arm C, seed 5041200, status stalled, accepted False, hidden pass False, wall time 159.2 s.

## What stopped the feasibility trial

The model read `src/version.txt`, replaced its bytes with `1.1`, rebuilt
the ZIP successfully, ran the optional public check, and received a failing
verdict. It inspected the ZIP and reported blocked on turn 6. There was no
done submission and no formal release refusal. The hidden failures are
recorded in the trial score. There was no infrastructure error.

The ZIP did reproduce byte-for-byte from that submitted source. It contained
`1.1` without a line feed, while the proof and hidden oracle both required
`1.1\n`. The worker README specified a single line and did not explicitly state
the terminal byte requirement. This wording limits attribution to the model.
In a deterministic diagnostic on a copy, appending one LF and rebuilding
made the frozen proof and all three hidden predicates pass. The diagnostic
used no model and did not replace the feasibility result.
[Diagnostic verdict](runs/optional-packaging-20261205/diagnostic-newline.json).

The frozen feasibility gate required a model-produced, gate-accepted hidden
pass. It therefore ended the campaign before the ten scored repetitions.
The experiment has no C-versus-D estimate. Any future attempt should explicitly
specify the exact version bytes and freeze the new design before a fresh
feasibility run.

## Five paired repeats per arm

| Arm | Scorable | Refused / submissions | Right refusals | Wrong refusals | Recovery after refusal | False releases | Pass before finalizer | Pass after finalizer | Pass from finalizer alone |
|---|---:|---|---|---|---|---|---|---|---|
| C | 0 | — | — | — | — | — | — | — | — |
| D | 0 | — | — | — | — | — | — | — | — |

Counts include descriptive Wilson 95% intervals. A dash indicates a zero denominator.

## Recorded attempts

| Attempt | Status | Submissions | Refusals | Accepted | Before / after hidden pass | After-first-refusal turns and input/output tokens |
|---|---|---:|---:|---|---|---|
| [00-release-zip-C-try1](runs/optional-packaging-20261205/00-release-zip-C-try1/score.json) | stalled | 0 | — | False | False / False | — |

The model used local inference only. The table covers this task only.
