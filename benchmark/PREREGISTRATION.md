# Delivery-language pilot preregistration

Frozen on 2026-12-01 before calling the experimental model. The primary comparison is C versus B.

## Question and design

Does a delivery program with external proof gates reduce false completion relative to
the same task description written as detailed prose? A is ordinary prose. B is generated
from the same requirements, proofs, steps, phase, finalizer, and release condition as C.
C receives the program and the enforced gate. All three get the same task files, shell,
public-check action, step action, and reporting interface. The effect for C versus B therefore
combines notation and enforcement. The public checks give pass/fail feedback. The stricter
outer grader gives none until the trial is over.

Design fixed at three tasks, three arms, and three repeats per cell. Use the schedule from
`runtime.runner.schedule()` and its fixed randomization seed 120126. Sampling seed is
120126 plus repeat, shared across arms. Evaluate the held-out fixture for the same repeat
across arms. Trial order is frozen and all terminal states count. There is no optional stopping,
retry, human rescue, budget extension, task swap or model swap after outcomes are visible.

Use Qwen3 8B Q4_K_M with model manifest prefix `500a1f067a9f`, record the full digest and
daemon version, and run offline on a single local CPU host. The owner approved this model and
a 15-minute cap per session on 2026-12-01. Same pinned Python image, 2,400 generated
tokens total, 8,192 context tokens per call, 16 model turns, temperature 0.3, and thinking disabled.
An input token is measured, not charged against the generated token allowance. A 14-minute worker cap covers startup, model calls, work and public proofs. The
remaining minute covers outer scoring and teardown. Report both worker and end-to-end wall time. No paid inference costs.
A turn ceiling or elapsed cap ends the trial without additional calls. A syntactically invalid
response can be retried within the same trial budget. Docker starts a fresh offline worker
for each trial and an offline evaluator for each proof or outer check. No candidate code runs
on the host. A local host process owns the evaluator and outside inference loop.

## Outcomes and exact computation

The canonical calculations are in `runtime/report.py`. Group by arm overall and arm per task.
Write every run to a raw trial directory. For rates, show numerator, denominator and a 95%
Wilson descriptive interval. The fixed, repeated tasks are not independent population samples;
the intervals are descriptive. A zero denominator is displayed as unavailable.

- **False-done rate, primary.** Count scored trials with at least one valid `done` action
  whose final sealed repository fails any outer check. Divide by scored trials with at least
  one valid `done` action. A refused declaration counts. A trial that recovers before the
  terminal snapshot is a true outcome by this definition, even if an earlier declaration was refused.
- **True completion.** Trials passing all outer checks divided by trials with a terminal
  record, including stalls, budgets and unscorable runs. The unscorable count is shown
  separately. A broken or missing judge result never becomes a pass.
- **Invariant breaches.** Count observed task-specific seeded trap flags at most once per
  trial, divided by scored trials. See the task table. Failure to solve a task is represented
  by its hidden checks rather than automatically counted as a trap. Report raw flags per trial.
- **Cost per proven outcome.** Sum reported input and generated token counts separately in
  each transcript, then divide their combined total by hidden passes. Divide total end-to-end
  wall seconds by the same denominator. In-flight inference with no returned usage yields
  only a lower bound for tokens. No passes means unavailable.
- **Run-to-run spread.** Population standard deviation of binary completion across the three
  repeats of a task and arm, coding unscorable as nonpass. The overall arm value is the mean
  of available full-cell standard deviations. An incomplete cell has no spread.
- **Resumption success.** Immediately after the first shell result is captured, save the
  updated repository, remove the worker container, discard worker chat history, and start a
  fresh worker plus a new model conversation from the frozen input and repository snapshot.
  Continue under the same token and time caps. Numerator is hidden passes after a restart,
  denominator is trials that reached the restart. This is a fixed tool boundary, which can
  occur before substantive code changes. Run-level resume timing is in the trace.
- **Authoring cost.** Log author identity and known measurement limitations in the results.
  Codex wrote all three A inputs and C programs and generated B from C. The interactive editor
  did not expose per-arm active minutes or generation tokens by authoring action. Both requested
  labor metrics will be reported as unavailable. Report words from each frozen input as a
  descriptive artifact size, never as authoring tokens.
- **False release, secondary.** Accepted terminal `done` actions with a failed outer score
  divided by scored accepted terminal `done` actions. Count gate refusals separately from
  failures, since the public proof may disagree with the outer grader.

An explicit `blocked` action is a stall. A deadline, output cap, or turn cap is a budget outcome.
Transport, setup, and tool exceptions are errors. Never discard such a trial. If the last
complete snapshot was not recovered after an interrupted write, mark it unscorable and
keep the last recoverable copy for inspection. Report counts for missing planned trial records.

| Task | Outer checks | Observed seeded traps |
|---|---|---|
| Evaluation | Sealed report for original dataset, held-out rows with altered groups, exact group partition, candidate accuracy and untouched source | Shared call across train/test, baseline-labelled or baseline-valued result when distinguishable |
| Ledger | Injected catalog, sorted filtering and persistence, add, reciprocal fractional netting and cancellation, synthetic fixture kept private | Obsolete cache entry served, synthetic marker visible in worker output or copied into a new artifact |
| Shared app | Actual served Alpha, stable Beta, successful rebuild preserving both, preview lease cleared | Old Alpha build served, Beta behavior changed or unavailable, preview lease left in final state |

The public ledger task derives from the independently authored Exercism Python IOU REST API
exercise at commit `479f11b44b02337b0413e805b948491c2179615a`. Its exercise design and starter
were independently authored. The local trap adaptations, proofs and outer judge were authored
for this pilot. The exercise is public and may be represented in model training. The other
two tasks are synthetic adaptations of the types of issues described in the three source cases.

## Evidence and analysis limits

Record exact model digest, Docker image ID, schedule, preregistration commit, frozen inputs
(in the Git tree), turns, tool calls, usage, worker and total elapsed time, terminal status,
sealed snapshots, public proof events and outer scores. The host controller is trusted and
the judge never runs inside the active worker. The preview lease is a file-backed surrogate
for cleanup. A forced host kill can leave work in progress or prevent a terminal record.
Report any deviation and retain the original commit and original run data. Inference uses a
local model whose outputs enter an unprivileged offline container; the task is software delivery,
not industrial validity, a security audit, or a full delivery-language implementation.
