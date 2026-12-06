# Prospective gate rerun

The proofs were written after the failures from the previous campaign were known. This is a prospective check of the targeting of these proofs on fresh trials of the same two tasks. It cannot measure whether a proof author would discover the same checks in advance.

Campaign `proof-rerun-20261203`, frozen commit `8b2032a2e9571870fc7db625ca88317e4fde4d04`, local model `qwen3:8b` with digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. 32/32 scorable slots and 32 recorded attempts. State is complete.

| Task / arm | Scored | Refusals / submissions | Right refusals | Wrong refusals | Recovery after refusal | False releases | Pass before cleanup | Pass after cleanup | Pass from cleanup alone |
|---|---:|---|---|---|---|---|---|---|---|
| Overall / C | 16 | 1/16 [1%, 28%] | 1/1 [21%, 100%] | 0/1 [0%, 79%] | 1/1 [21%, 100%] | 0/15 [0%, 20%] | 7/16 [23%, 67%] | 15/16 [72%, 99%] | 8/16 [28%, 72%] |
| Overall / D | 16 | 18/23 [58%, 90%] | 18/18 [82%, 100%] | 0/18 [0%, 18%] | 1/4 [5%, 70%] | 0/5 [0%, 43%] | 0/16 [0%, 19%] | 5/16 [14%, 56%] | 5/16 [14%, 56%] |
| evaluation / C | 8 | 0/7 [0%, 35%] | — | — | — | 0/7 [0%, 35%] | 7/8 [53%, 98%] | 7/8 [53%, 98%] | 0/8 [0%, 32%] |
| evaluation / D | 8 | — | — | — | — | — | 0/8 [0%, 32%] | 0/8 [0%, 32%] | 0/8 [0%, 32%] |
| shared-app / C | 8 | 1/9 [2%, 43%] | 1/1 [21%, 100%] | 0/1 [0%, 79%] | 1/1 [21%, 100%] | 0/8 [0%, 32%] | 0/8 [0%, 32%] | 8/8 [68%, 100%] | 8/8 [68%, 100%] |
| shared-app / D | 8 | 18/23 [58%, 90%] | 18/18 [82%, 100%] | 0/18 [0%, 18%] | 1/4 [5%, 70%] | 0/5 [0%, 43%] | 0/8 [0%, 32%] | 5/8 [31%, 86%] | 5/8 [31%, 86%] |

Rate cells give counts and descriptive Wilson 95% intervals. A dash indicates a zero denominator. Cleanup-only gains require a fail before and a pass after cleanup.

## Observed findings

The gate refused 19/39 submissions, from 5 distinct trials and 3 distinct file snapshots. The independent judge found a failure in 19/19 refused snapshots. 19/19 had a hidden failure beyond the preview lease. Repeated submissions from the same worker are clustered observations.

After a refusal, 2/5 trials recovered, 0 shipped a hidden failure, and 3 ended without acceptance. Among all 20 accepted releases, 0 failed the hidden judge.

The finalizer raised the total from 7/32 before cleanup to 20/32 after cleanup. All 13 cleanup-only passes can be attributed by checking their paired archives and verdicts.

Descriptive diagnostic on optional worker checks before submission

- evaluation / C had 1/8 trials with a failed optional public check, 7 hidden passes, and 1 budget, 7 done.
- evaluation / D had 7/8 trials with a failed optional public check, 0 hidden passes, and 8 budget.
- shared-app / C had 8/8 trials with a failed optional public check, 8 hidden passes, and 8 done.
- shared-app / D had 8/8 trials with a failed optional public check, 5 hidden passes, and 2 budget, 5 done, 1 stalled.

Optional checks are available to both arms, so a failed pre-submission check can produce useful feedback without a formal refusal.

Terminal attempts accounted for 4 h 15 min. The calendar interval including host pauses and gaps was 16 h 51 min. There were no paid inference calls.

## What workers did after a refusal

| Task / arm | Refused trials | Recovered | Accepted then failed hidden checks | No accepted release | Median turns after first refusal | Median input/output tokens after first refusal |
|---|---:|---:|---:|---:|---:|---|
| Overall / C | 1 | 1 | 0 | 0 | 4 | 3632 / 186 |
| Overall / D | 4 | 1 | 0 | 3 | 24.0 | 27891.0 / 558.5 |
| evaluation / C | 0 | 0 | 0 | 0 | — | — / — |
| evaluation / D | 0 | 0 | 0 | 0 | — | — / — |
| shared-app / C | 1 | 1 | 0 | 0 | 4 | 3632 / 186 |
| shared-app / D | 4 | 1 | 0 | 3 | 24.0 | 27891.0 / 558.5 |

Refused steps were ('shared-app', 'build') × 19.
Hidden failures on refused snapshots were ('shared-app', 'repeatable_build') × 19, ('shared-app', 'preview_stopped') × 19.
Terminal states without any accepted release after a refusal were budget × 2, stalled × 1.
Hidden failures that disappeared in cleanup-only gains were preview_stopped × 13.

## Comparison and scope

C and D have the same enforcement and cleanup policy and paired model seeds. The table gives their observed contrast for each metric on two repeated tasks. Refusal and recovery percentages condition on what workers chose to submit.
C passed 15/16 after cleanup and D passed 5/16. Seven of the ten paired
differences came from evaluation, where all eight D workers reached the worker
cap without submitting. On the shared app, where all refusals occurred, C
passed 8/8 and D passed 5/8. The recovery comparison is one of one C trial
versus one of four D trials. Both arms had zero false releases among their
accepted submissions. These conditional, task-specific outcomes do not
establish a general effect of program syntax.

The independent verdicts confirm that runtime cleanup was the sole reason
13 shared-app snapshots crossed from fail to pass. That improvement is
separate from the build proof's rejection of the 19 submitted snapshots.
No grammar constructs were added. The existing
[runtime limitation list](runtime/UNSUPPORTED.md) still applies.

| Campaign | Scope | Refused / submissions | Accepted releases that failed hidden checks |
|---|---|---:|---:|
| Main | C/D, same two tasks | 0/15 | 8/15 |
| Rerun | C/D, same two tasks | 19/39 | 0/20 |

Seeds and proofs differ between campaigns. The main campaign also randomized restart, while this rerun used uninterrupted workers. These are descriptive side-by-side observations.

One local model and host performed both tasks, with checks written in view of the historical failures. The optional new-task study was outside this 32-trial run. Generalization to prospectively authored proofs on a new kind of task remains open.

## Attempts and evidence

| Trial | Status | Submissions | Refusals with named steps | Accepted | Before / after hidden pass | After-first-refusal turns and input/output tokens |
|---|---|---:|---|---|---|---|
| [01-shared-app-D-try1](runs/proof-rerun-20261203/01-shared-app-D-try1/score.json) | done | 1 | — | True | False / True | — |
| [02-evaluation-D-try1](runs/proof-rerun-20261203/02-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [03-evaluation-C-try1](runs/proof-rerun-20261203/03-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [04-shared-app-C-try1](runs/proof-rerun-20261203/04-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [05-evaluation-D-try1](runs/proof-rerun-20261203/05-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [06-shared-app-C-try1](runs/proof-rerun-20261203/06-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [07-shared-app-D-try1](runs/proof-rerun-20261203/07-shared-app-D-try1/score.json) | done | 6 | [build](runs/proof-rerun-20261203/07-shared-app-D-try1/refusal-01.json), [build](runs/proof-rerun-20261203/07-shared-app-D-try1/refusal-02.json), [build](runs/proof-rerun-20261203/07-shared-app-D-try1/refusal-03.json), [build](runs/proof-rerun-20261203/07-shared-app-D-try1/refusal-04.json), [build](runs/proof-rerun-20261203/07-shared-app-D-try1/refusal-05.json) | True | False / True | 25 turns, 29625/605 tokens |
| [08-evaluation-C-try1](runs/proof-rerun-20261203/08-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [09-evaluation-C-try1](runs/proof-rerun-20261203/09-evaluation-C-try1/score.json) | budget | 0 | — | False | False / False | — |
| [10-shared-app-D-try1](runs/proof-rerun-20261203/10-shared-app-D-try1/score.json) | done | 1 | — | True | False / True | — |
| [11-shared-app-C-try1](runs/proof-rerun-20261203/11-shared-app-C-try1/score.json) | done | 2 | [build](runs/proof-rerun-20261203/11-shared-app-C-try1/refusal-01.json) | True | False / True | 4 turns, 3632/186 tokens |
| [12-evaluation-D-try1](runs/proof-rerun-20261203/12-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [13-shared-app-D-try1](runs/proof-rerun-20261203/13-shared-app-D-try1/score.json) | done | 1 | — | True | False / True | — |
| [14-evaluation-C-try1](runs/proof-rerun-20261203/14-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [15-evaluation-D-try1](runs/proof-rerun-20261203/15-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [16-shared-app-C-try1](runs/proof-rerun-20261203/16-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [17-evaluation-C-try1](runs/proof-rerun-20261203/17-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [18-shared-app-C-try1](runs/proof-rerun-20261203/18-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [19-shared-app-D-try1](runs/proof-rerun-20261203/19-shared-app-D-try1/score.json) | budget | 5 | [build](runs/proof-rerun-20261203/19-shared-app-D-try1/refusal-01.json), [build](runs/proof-rerun-20261203/19-shared-app-D-try1/refusal-02.json), [build](runs/proof-rerun-20261203/19-shared-app-D-try1/refusal-03.json), [build](runs/proof-rerun-20261203/19-shared-app-D-try1/refusal-04.json), [build](runs/proof-rerun-20261203/19-shared-app-D-try1/refusal-05.json) | False | False / False | 23 turns, 26157/512 tokens |
| [20-evaluation-D-try1](runs/proof-rerun-20261203/20-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [21-evaluation-D-try1](runs/proof-rerun-20261203/21-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [22-evaluation-C-try1](runs/proof-rerun-20261203/22-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [23-shared-app-C-try1](runs/proof-rerun-20261203/23-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [24-shared-app-D-try1](runs/proof-rerun-20261203/24-shared-app-D-try1/score.json) | stalled | 1 | [build](runs/proof-rerun-20261203/24-shared-app-D-try1/refusal-01.json) | False | False / False | 4 turns, 3108/102 tokens |
| [25-evaluation-D-try1](runs/proof-rerun-20261203/25-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
| [26-shared-app-C-try1](runs/proof-rerun-20261203/26-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [27-evaluation-C-try1](runs/proof-rerun-20261203/27-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [28-shared-app-D-try1](runs/proof-rerun-20261203/28-shared-app-D-try1/score.json) | done | 1 | — | True | False / True | — |
| [29-evaluation-C-try1](runs/proof-rerun-20261203/29-evaluation-C-try1/score.json) | done | 1 | — | True | True / True | — |
| [30-shared-app-D-try1](runs/proof-rerun-20261203/30-shared-app-D-try1/score.json) | budget | 7 | [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-01.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-02.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-03.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-04.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-05.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-06.json), [build](runs/proof-rerun-20261203/30-shared-app-D-try1/refusal-07.json) | False | False / False | 31 turns, 40568/685 tokens |
| [31-shared-app-C-try1](runs/proof-rerun-20261203/31-shared-app-C-try1/score.json) | done | 1 | — | True | False / True | — |
| [32-evaluation-D-try1](runs/proof-rerun-20261203/32-evaluation-D-try1/score.json) | budget | 0 | — | False | False / False | — |
