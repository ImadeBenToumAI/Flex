# Round 2 calibration protocol

The calibration tasks are new fixtures. They are separate from the three pilot and
planned main-campaign tasks. The 8B candidate runs both tasks once per arm, including
D, with 40 turns, 3,600 generated tokens, 8,192 context tokens per call, temperature
0.3, a distinct recorded seed per task (paired across arms), and a 14-minute worker
cap. Run order is randomized with schedule seed 220126. No forced restart. This is
a feasibility check rather than a comparative experiment. The change bundles more
turns, clearer file tools and completion-triggered gates, so their effects cannot
be separated.

A candidate qualifies if every arm records at least one terminal accepted done
after a submission and the pooled independently judged pass rate is between 25%
and 75% inclusive. Report submissions, accepted terminals, and passes separately.
Use the least costly qualifying configuration. Stop after calibration and report
before any main-campaign run. For a qualified local configuration, a 60-run design
means four arms, three tasks and five repeats. Calibrated times are a planning
proxy; use the approved per-trial wall cap for an upper bound.

Workers see the same offline Docker fixture and tool protocol across arms. B and D
receive identical prose. C receives the program. C and D trigger identical trusted
proofs on the same captured file state upon a done request. A and B have an optional
public check tool, as do C and D. The outside judge is distinct and never feeds the
worker. Two independent hidden conditions per task exercise additional cases. The
calibration only fixes format and interface questions for the next design; it does
not alter the round 1 preregistration or results.

If the initial eight trials produce an accepted submission in every arm but an
above-75% pass rate, run one additional, harder offline API pagination fixture in
each arm with the same configuration. Include all 12 results in the qualification
check. Do not select or drop individual trials. No third fixture is needed for an
initial qualifying sample.

## Continuation after an infrastructure incident

Keep the original campaign directory and its incomplete records intact. In a separate
continuation directory, carry forward only complete, scorable slots without an
infrastructure error. Run the other slots as fresh sessions with the original task,
arm, position, seed, model digest, and limits. Retain the original interrupted attempts
as infrastructure records, apart from the combined qualification sample. Stop the
continuation if infrastructure again prevents a verdict.
