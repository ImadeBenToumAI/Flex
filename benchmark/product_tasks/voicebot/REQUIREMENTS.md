# Voice-bot task (draft 2, 2026-12-23): give everything to Rattle, measure what escapes

DRAFT. Nothing here has been executed, no model has been run on it, and it is not wired into
the harness. To review before any run.

The product: the dialogue manager of a phone agent that takes a bill payment. Speech is out of
scope: speech-to-text and understanding are replaced by a fixed stub (`nlu.py`), speech
synthesis by prompt keys.

## The method (owner's direction, 2026-12-23)

Do not decide in advance what belongs to Flex. Give all fourteen requirements to Rattle, run,
and record what escapes. What escapes, and why, is the measured place of Flex.

1. **Model everything.** The whole dialogue is written as a pure state machine,
   `step(state, event) -> (state, actions)`, and each requirement is stated and proved on it in
   Rattle. Requirements that cannot be stated or proved are listed with the reason.
2. **Deliver.** A model (or we) writes the glue that connects the proved machine to the stub,
   the payment tool and the log.
3. **Check from outside.** Scripted calls written from the requirements only, by someone who
   has not seen the Rattle specification, run against the delivery.
4. **Classify every failure:**
   - S, specification narrower than the requirement (today: the link);
   - W, world outside the model: the tool, the telephony events, the log (today: the long name);
   - G, glue around the proof used wrongly (today: Devstral's argument);
   - U, could not be stated or proved in the time given.
5. **Only then write Flex proofs,** for the S, W, G and U cases, and measure on fresh runs, with
   fresh outside checks, whether they catch them. Scoring a fix with the check that found the
   fault is circular.

## The fourteen requirements, all assigned to Rattle first

| # | Requirement | Where I expect an escape (a guess to be tested, not a result) |
|---|---|---|
| R1 | A call starts with the greeting, then the request for the account number. | low: order of two actions |
| R2 | An account number is accepted only if it is 10 digits whose last two are the check digits (98 minus the first eight digits modulo 97). | low: one decision on a text |
| R3 | An amount is accepted only if it is a whole number of cents from 1 to 500000. | low: one decision; the text-to-number step is glue |
| R4 | After three refused account numbers in a row the bot says goodbye and hangs up. | low: a counter in the state |
| R5 | Before paying, the bot reads back the account (last four digits) and the amount, and asks to confirm. | medium: the read-back is built from the state, the wording is outside |
| R6 | The payment tool is called only after a yes that answers the read-back of exactly the account and amount paid. | low in the model; high at the seam: is the tool really called only when the model says so? |
| R7 | A no at the confirmation pays nothing, keeps the account and asks the amount again. | low: a transition |
| R8 | If the caller changes the amount, the next read-back and the payment use the new amount; a yes given before that read-back pays nothing. | medium: easy to state too narrowly (which yes answers which read-back) |
| R9 | The payment tool is called at most once per call. | low in the model; high at the seam: a retry in the glue is invisible to the proof |
| R10 | If the tool reports a failure the bot says so, never says the payment went through, says goodbye and hangs up, without calling the tool again. | high: the tool result comes from outside; the model must assume how it fails (false, exception, timeout) |
| R11 | Silence: the bot repeats its last question on the first and the second silence in a row, and on the third says goodbye and hangs up. Any caller turn resets the count. | medium: "silence" is an event the telephony layer decides to send |
| R12 | A goodbye from the caller ends the call at any point: goodbye, hang up, nothing paid. | low in the model; depends on the stub recognising the goodbye |
| R13 | Hanging up is always the last action, is always preceded by the goodbye, and after it no event produces any action. | low in the model; high at the seam: actions emitted by the glue after the hang-up |
| R14 | The call log never contains a full account number: only the last four digits. | high: the log is written by the glue, outside the proved code |

## What this costs before any model runs

- Writing and proving the state machine in Rattle: not estimated reliably. The two cores
  proved so far were single decisions on a text; a machine with counters and fourteen
  properties is a larger proof. First step: one day on the build machine to prove R6, R9 and
  R13 and see how the toolchain behaves, then estimate the rest.
- The outside checks: `checks/scenarios.py` holds a first set, written by the same author as
  this file, never executed. An independent second set is still needed.
- Model runs: the local models delivered almost nothing on harder tasks. A hosted model is
  needed for a meaningful result; cost to be estimated and approved before any run.

## Open points for the owner

1. Who writes the glue in step 2: a model (the experiment measures models) or us (the
   experiment measures the method)? Proposed: both, us first.
2. From scratch or from a faulty starter? The draft is from scratch.
3. The independent author of the outside checks.
