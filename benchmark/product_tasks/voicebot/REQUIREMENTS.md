# Voice-bot task (draft, 2026-12-23): requirements and who owns each

DRAFT. Nothing here has been executed, no model has been run on it, and it is not wired into
the harness. To review before any run.

The product: the dialogue manager of a phone agent that takes a bill payment. Speech is out of
scope: speech-to-text and understanding are replaced by a fixed stub (`nlu.py`), speech
synthesis by prompt keys. A check is a scripted call: a list of caller events, and what the
bot must have done.

| # | Requirement | Owner | Why |
|---|---|---|---|
| R1 | A call starts with the greeting, then the request for the account number. | Flex | order of actions over a call |
| R2 | An account number is accepted only if it is 10 digits whose last two are the check digits (98 minus the first eight digits modulo 97). | Rattle | one decision on a text, provable for every input |
| R3 | An amount is accepted only if it is a whole number of cents from 1 to 500000. | Rattle | one decision, provable for every input |
| R4 | After three refused account numbers in a row the bot says goodbye and hangs up. | Flex | counts turns |
| R5 | Before paying, the bot reads back the account (last four digits) and the amount, and asks to confirm. | Flex | content of an action depends on the call so far |
| R6 | The payment tool is called only after a yes that answers the read-back of exactly the account and amount paid. | Flex | relation between three turns |
| R7 | A no at the confirmation pays nothing, keeps the account and asks the amount again. | Flex | state after a branch |
| R8 | If the caller changes the amount, the next read-back and the payment use the new amount; a yes given before that read-back pays nothing. | Flex | ordering across turns |
| R9 | The payment tool is called at most once per call. | Flex | property of the whole call |
| R10 | If the tool reports a failure the bot says so, never says the payment went through, says goodbye and hangs up, without calling the tool again. | Flex | reaction to an outside result |
| R11 | Silence: the bot repeats its last question on the first and the second silence in a row, and on the third says goodbye and hangs up. Any caller turn resets the count. | Flex | counting, reset |
| R12 | A goodbye from the caller ends the call at any point: goodbye, hang up, nothing paid. | Flex | every state |
| R13 | Hanging up is always the last action, is always preceded by the goodbye, and after it no event produces any action. | Flex | property of the whole call |
| R14 | The call log never contains a full account number: only the last four digits. | Flex | property of an output, over every path |

Two of fourteen are single decisions a proved core can own. The other twelve are about a
sequence of turns. That split is the hypothesis this task is built to test, so it must be
reviewed before a run: if a reviewer can move most of the twelve into a provable state machine,
the task does not separate the two roles.

## Arms proposed (not run)

| Arm | Flex gate | Rattle core (R2, R3) |
|---|---|---|
| 1 | no | no |
| 2 | no | yes |
| 3 | yes | no |
| 4 | yes | yes |

Scoring: the scripted calls in `checks/scenarios.py` are the gate's proofs. A second set,
written by someone who has not seen them, is the yardstick. Today's lesson applies: the gate's
set and the yardstick must not share a blind spot, so the second author gets the requirements
only.

## Open points for the owner

1. Model: the local models delivered almost nothing on harder tasks. A hosted model is needed
   for a meaningful result; cost to be estimated and approved before any run.
2. From scratch (as Fullstack-Bench) or from a faulty starter (as our security tasks)? The
   draft is from scratch: `bot.py` is an empty skeleton.
3. Fourteen requirements against Fullstack-Bench's 12 for its chat app: close in size, not
   comparable in content.
