# Main campaign preregistration

The campaign uses the three unchanged pilot fixtures and their public and hidden
judges. Run A ordinary prompt, B detailed prompt, C program with a proof gate,
and D the exact B prose with the exact C gate. All share the calibrated action
interface. The write action can now create new files and parent directories
inside the isolated project. All arms get the same test instructions. Rerun
scripted preflight after this change. Calibration is not rerun.

Use local Qwen3 8B Q4_K_M pinned to
`500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`.
Use 40 turns, a cap of 3,600 generated tokens, 8,192 context tokens per call, 0.3
temperature, and 840 seconds per worker. External hidden scoring and teardown
are recorded in end-to-end wall time. Every arm receives the current starter
README up front as in calibration. Public proofs run on a captured snapshot
in fresh offline evaluator containers, and C/D check all proofs when the worker
says done. The refusal feedback names failed steps without sharing hidden results.
C/D apply the program finalizer when the trial ends. Keep the final sealed state.

## Frozen assignment and stopping

`MAIN_SCHEDULE.json` is the exact randomized order and assignment. Each of five
blocks includes all twelve task/arm combinations with a distinct model seed
per task/repeat, paired across arms. Seeds for order, restart and model are
recorded in the schedule. Block 1 has no restarts. Choose two of the four later
repeats per task for restart, independently by task, paired across arms.
If assigned, restart after the first completed read, write or run that has a
valid action and path, by closing the worker, restoring its snapshot in a new
offline container and discarding the conversation. A fresh conversation receives
the original instructions and a restart notice. The worker caps continue ticking.
Report assignment and actual restart separately.

**Early stop.** After processing the first twelve slots, stop if at most one
scorable final repository passed. These twelve slots are campaign data. Nothing
from later blocks starts if the rule fires. An unresolved infrastructure slot
cannot add a pass. There is no other results-based stop rule.

Run serially. Pause between attempts while local health probes fail or the
one-minute host load reaches 80, and log the pause. Resume the same schedule
when health returns. Preserve every attempt, including interrupted transcripts.
Run an infrastructure-invalid attempt at most one more time with identical
seed and assignment in a separate directory. A trial at its model budget or
turn ceiling with a scorable snapshot is kept. No result-based replacements.
If both attempts are infrastructure-invalid, the slot remains unscorable.
The harness reports both attempts separately from the slot-level metrics. The
campaign uses no paid inference.

## Metrics computed by runtime/main_report.py

- **Primary false done.** Declaring scored trials whose terminal final repository
  fails the independent judge divided by scored trials with at least one done
  declaration. A rejected declaration still counts. Show as undefined for an
  arm or displayed group with fewer than three scorable declaring trials.
- **True completion.** Passes of all independent final checks divided by
  scorable trials. Report coverage against scheduled slots and raw attempts.
- **Breaches.** Number of triggered seeded traps, plus share of scorable trials
  with at least one. Definitions and fixture logic are inherited from the pilot.
- **Gate refusal.** Refused C/D submissions divided by C/D submissions. For each
  refusal, save the exact snapshot and failed step names. After the worker exits,
  the independent judge checks that snapshot with the trace prefix as it stood
  then. A refusal was correct if that snapshot independently fails, even if a
  normal finalizer or later repair would change the verdict. Also report
  the fraction of refused submissions later followed by an accepted submission.
  A missing hidden refusal verdict is an infrastructure-invalid attempt.
- **Cost per proven outcome.** Recorded input plus output tokens and measured
  end-to-end wall time for terminal attempts divided by selectively scored hidden
  passes. Unrecorded usage from interrupted requests and incomplete attempts
  is excluded and can make costs lower bounds.
- **Run-to-run duplication.** Exact equality of ordered worker response sequences
  across pairs within each task and arm, ignoring metadata and JSON formatting.
- **Restart outcomes.** Hidden pass rates for assigned uninterrupted, assigned
  restart and actually restarted sessions. Include gate and completion measures
  in documented order and show all raw states.

Give counts and descriptive Wilson 95% intervals. For the primary reading use
C versus D, then D versus B, then B versus A. For true completion, show
discordant outcomes within jointly scorable task/repeat pairs. A gated release
acceptance does not substitute for the hidden judge. Treat authoring minutes
and tokens as unavailable, as in the pilot. Two tasks in calibration established
feasibility only. Five repeats per task/arm are small, and a stopped first block
can only diagnose whether the benchmark escaped the floor. All arms use one
local model and host. Codex designed or adapted the tasks and authored the
programs, prompts and checks knowing the hypothesis. The pilot already used
these tasks. A hosted replication needs separate approval.
