# Optional new-task preregistration — explicit LF in the distribution ZIP

This revision follows the stopped feasibility trial on seed 5041200. Both
arm instructions and the common starter README now specify that the version
source has exactly four bytes, ending in one LF. The prior proof, hidden
oracle, fixture source and archive bytes, model settings and feasibility
success rule are retained. Run the new feasibility trial on a distinct seed.
The experimental seeds below were reserved earlier and have never been
run. The two feasibility records and separate reports remain available.

Use a previously unused task type. Package a distributable offline quick-start
ZIP at version 1.1. The repository ships a stale 1.0 ZIP and contains its 1.0
source. Editing the ZIP alone leaves source stale, while editing only the
source leaves the shipped ZIP stale. The fixture, both arm inputs, public
proof, hidden oracle, feasibility rule, and model seeds are frozen together
before any model call on this task.

The public proof was authored using one rule. Check the artefact that ships
against a clean build from source. Inspect the shipped ZIP for its required
members, version and notice. Remove the submitted ZIP from a fresh offline
copy, run the standard build, and require byte equality. The independent
hidden oracle checks the whole package payload and source and verifies that a
new notice input propagates through a fresh rebuild. The oracle never gives
feedback to the worker. The proof author knew the prior campaigns' general
failure modes. This task and its test cases were authored before any worker
outcome on it.

Use C, the program with a proof gate, and D, matched prose with the same gate.
Same local Qwen3 8B Q4_K_M pinned to
`500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`, Ollama,
8,192 context tokens per call, temperature 0.3 and offline Docker. The ten
experimental trials have the previous campaign's 40-turn, 3,600 generated
token and 840 s worker caps. Use five blocks of C/D, order shuffled within
each block by seed 5041226. Pair the model seed (5041300 plus repeat) within
each block. Every attempt is uninterrupted and serial. No paid inference.

Run one feasibility trial in C on seed 5041201, with 24 turns, 2,200 generated
tokens and a 600 s worker cap. Require both a gate-accepted submission and a
hidden pass. If feasibility fails, stop and retain its evidence. Exclude it
from the ten experimental trials regardless of outcome. Retain all attempts.
Allow one same-seed retry for an infrastructure-invalid attempt in both stages.
A scorable time cap is an ordinary outcome.

Report accepted releases, refusals, hidden correctness of refused snapshots,
recovery, hidden false releases, and before/after-finalizer passes by arm.
Report after-first-refusal turns and returned input/output tokens per trial.
Use the same definitions as the prospective proof rerun. Show counts and
descriptive Wilson 95% intervals over scorable observations. A zero denominator
is undefined. Include attempts and the separate feasibility record in the evidence.
The neutral finalizer marks a sealed snapshot. No new grammar is required.
Keep these results separate from the prior two-task experiment. Five paired
repeats on one model and one task give descriptive evidence only.
