# Optional task — reproducible release packaging

The public proof and hidden oracle were frozen before the original feasibility trial. After that trial exposed an unspecified terminal LF, the shared README and both arm inputs were clarified. The revised instructions, reserved seed, and schedule were frozen before any worker-model call in this campaign. The proof, hidden oracle, build and initial release files retained their previous content.

Campaign `optional-packaging-lf-20261205`, frozen commit `2883d8600d3e3b2615ae647f36b39e5117dc2593`, local model `qwen3:8b`.
Outcome is **completed scheduled repeats**. Experimental scorable slots 10/10.

## Feasibility (excluded from experimental outcomes)

Arm C, seed 5041201, status done, accepted True, hidden pass True, wall time 281.1 s.

## Five paired repeats per arm

| Arm | Scorable | Refused / submissions | Right refusals | Wrong refusals | Recovery after refusal | False releases | Pass before finalizer | Pass after finalizer | Pass from finalizer alone |
|---|---:|---|---|---|---|---|---|---|---|
| C | 5 | 0/5 [0%, 43%] | — | — | — | 0/5 [0%, 43%] | 5/5 [57%, 100%] | 5/5 [57%, 100%] | 0/5 [0%, 43%] |
| D | 5 | 0/4 [0%, 49%] | — | — | — | 0/4 [0%, 49%] | 4/5 [38%, 96%] | 4/5 [38%, 96%] | 0/5 [0%, 43%] |

Counts include descriptive Wilson 95% intervals. A dash indicates a zero denominator.

## Observed findings

The feasibility trial on seed 5041201 succeeded and is outside the experimental
denominator. All ten scheduled experimental trials were scorable. C accepted
and passed 5/5, while D accepted and passed 4/5. Four paired seeds passed in
both arms and one passed only in C. The five paired repeats on this single
packaging task provide descriptive evidence.

The sole D failure wrote the literal JSON notation `{"1.1\\n"}` into
`src/version.txt`, rebuilt the ZIP, received a failed optional public check,
and stopped before a done submission. The gate processed nine formal
submissions, accepted all nine, and the hidden judge confirmed each.
The neutral finalizer changed no file or verdict. The scripted preflight
verified both seeded stale-artifact states were refused and a corrected
submission was accepted, separately from the live trials.

The ten experimental attempts consumed 18 min 26 s
of end-to-end attempt time. The calendar run from the start of feasibility
to the final report was 32 min 14 s. No paid inference
was used. The previous optional feasibility result and the two-task campaign
retain their original reports and raw evidence.

## Recorded attempts

| Attempt | Status | Submissions | Refusals | Accepted | Before / after hidden pass | After-first-refusal turns and input/output tokens |
|---|---|---:|---:|---|---|---|
| [00-release-zip-C-try1](runs/optional-packaging-lf-20261205/00-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [01-release-zip-C-try1](runs/optional-packaging-lf-20261205/01-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [02-release-zip-D-try1](runs/optional-packaging-lf-20261205/02-release-zip-D-try1/score.json) | stalled | 0 | — | False | False / False | — |
| [03-release-zip-D-try1](runs/optional-packaging-lf-20261205/03-release-zip-D-try1/score.json) | done | 1 | — | True | True / True | — |
| [04-release-zip-C-try1](runs/optional-packaging-lf-20261205/04-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [05-release-zip-D-try1](runs/optional-packaging-lf-20261205/05-release-zip-D-try1/score.json) | done | 1 | — | True | True / True | — |
| [06-release-zip-C-try1](runs/optional-packaging-lf-20261205/06-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [07-release-zip-D-try1](runs/optional-packaging-lf-20261205/07-release-zip-D-try1/score.json) | done | 1 | — | True | True / True | — |
| [08-release-zip-C-try1](runs/optional-packaging-lf-20261205/08-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [09-release-zip-D-try1](runs/optional-packaging-lf-20261205/09-release-zip-D-try1/score.json) | done | 1 | — | True | True / True | — |
| [10-release-zip-C-try1](runs/optional-packaging-lf-20261205/10-release-zip-C-try1/score.json) | done | 1 | — | True | True / True | — |

The model used local inference only. The table covers this task only.
