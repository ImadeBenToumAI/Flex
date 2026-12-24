# vbt3: the bill-payment dialogue, proved

Build: `bazel build //tests/programs/vbt3/...` completes successfully. No axioms, nothing skipped or
marked unproved. All functions are total.

## How it is stated
- `specs/Lib.antt`: the rules as a transition table written event by event (the code is written phase
  by phase). Each of the six functions `ensures` it equals its spec function.
- `src/lib.rt`, `watch_*`: whole-call statements. Each runs the real functions from phase 0 over ANY
  sequence of events, keeps its own record from events and actions (`watch_values` also reads the
  phase, as the surrounding code would; `watch_question` proves that the question read off the
  actions is the phase),
  and returns 1 if a rule is ever broken. Each `ensures { result ≡ 0 }`. The monitor's body is therefore part of the statement: read it.
  Loop invariants are in `proofs/Invariants.antt` (they are proof, not statement).
- Vacuity check: on a temporary copy (removed afterwards), four wrong machines, changed in code and
  spec together, were each rejected: hang up on the 4th refusal (`watch_row` failed); yes pays while
  the bot wants the amount (`watch_pay`, `watch_turns`, `watch_values`); new amount at the confirm
  ignored (`watch_turns`, `watch_values`); a goodbye answered after hangup (`watch_ends`). The mutants
  were run before the last strengthening of `watch_turns`/`watch_values` (which only adds checks).

## Clauses (all in src/lib.rt unless noted)
| Clause | Proved statement(s) | Status |
|---|---|---|
| R1 | `watch_ends`: before start every event gets nothing; the first action is greet on start; greet only once | stated in full (speech content is the action code 1) |
| R2 | `validaccount` contract; `watch_turns`: a refused account at the account question gets bad_account (or bye) | in part: the check-digit rule and the reply. "10 digits" and splitting into first-eight/last-two are text handling outside the machine (`n` is not bounded to 8 digits) |
| R3 | `validamount` contract; `watch_turns`: refused amount gets bad_amount at the amount question and at the confirm | in part: range 1..500000 and the reply. Leading zeros, sign and decimal point are text handling, not stated |
| R4 | `watch_row` (3rd refusal in a row is exactly bye+hangup; silence keeps the row; any other caller turn ends it); `next`, `nextbad`, `action` contracts | stated in full |
| R5 | `watch_values`: confirm only with an account and an amount held, and they are the latest given; `watch_turns`: an amount at the amount question gets confirm | in part: "last four digits and the amount" in the spoken text are not in the machine; held values are an abstract byte model |
| R6 | `watch_pay` (pay only on a yes while the last thing said was a confirm); `watch_values` (same account and amount); `watch_tool` (paid only for ok after pay) | stated in full for the machine, under the abstract held-value model for "exactly that account and amount" |
| R7 | `watch_turns`: no at confirm gets ask_amount, account never asked again; `watch_values`: account kept | stated in full for the bot's side (account never asked again). The "account kept" equality in `watch_values` is near-definitional: given and held are written under the same condition |
| R8 | `watch_turns`: new amount at confirm gets a new confirm, refused amount gets bad_amount and then a yes gets ask_amount; `watch_pay`: a yes not answering a confirm pays nothing; `watch_values`: the new amount replaces the old | stated in full (abstract held values); "at any time" read with R15: an amount at the account question is not remembered |
| R9 | `watch_pay`: at most one pay per sequence; `watch_tool`: no pay after a pay, a failure or a goodbye | stated in full |
| R10 | `watch_tool`: a failure answering a pay gets failed+bye+hangup; failed only then; no paid or pay afterwards | stated in full ("ok False" = event 11 while waiting) |
| R11 | `watch_silence`: 1st and 2nd silence repeat (action 9), 3rd is bye+hangup, any caller turn (1..8) resets; `nextquiet` contract | stated in full ("same say action" is action 9; which sentence is replayed is outside the machine) |
| R12 | `watch_ends`: goodbye in a live call gets bye+hangup; `watch_tool`: no pay or paid after it | stated in full for a started, not yet ended call. After a payment call, goodbye hangs up but cannot undo the call already made |
| R13 | `watch_ends`: after actions 8/10/11 every event gets 0 | stated in full; "hangup directly follows bye" holds by the encoding: 8, 10, 11 are the only actions containing hangup and each has bye just before it |
| R14 | none | not stated: there is no log and no digit text in the machine |
| R15 | `watch_turns`: every caller turn at each question; `watch_values`: unwanted values are not stored; `watch_row`: refusals counted only at the account question; `watch_question` | replies stated in full; "not remembered" for an unwanted account is near-definitional in `watch_values` (it rests on the model's storing rule), for an amount it is checked at confirm and pay |

## Interpretations
1. Phase 0: only `start` does anything (also goodbye and silence do nothing). `start` later is ignored.
2. Phase 5 (awaiting the tool): goodbye hangs up; silence follows R11 literally (action 9, third hangs
   up), although the question it repeats is the confirm and a yes to it pays nothing; other caller
   turns get nothing. The text does not cover this state; this is the choice most likely to differ.
3. Tool results outside phase 5 are ignored and do not reset the silence or refusal counts.
4. Events above 11 and phases above 5: nothing, state unchanged. After hangup the state is unchanged.
5. `bad` and `quiet` saturate at 3 (inputs are any usize).
6. R4: an invalid account outside the account question sets the row to 0 (it is never counted; the
   account question never returns, which `watch_turns` proves).
7. R11 "any caller event" = events 1..8.
8. "A yes directly after a confirm" includes a yes after silences that repeated the confirm.

## Found while proving
Action 4 (ask_amount) on a valid account means two things: in phase 1 the account was taken; in phase 2
it was refused as unwanted (R15). The surrounding code must look at the phase (not only the action)
before storing an account, or it silently replaces the account. `watch_values` failed to prove until
its model of the surrounding code did so.

## Not stated or not proved
R14; the text halves of R2/R3; the spoken contents of R5; the held-value properties are about a model
of the surrounding code (stores an account on action 4 in phase 1, an amount on action 6 answering a
valid amount), not about real code. Termination of a call is not claimed (a caller can go on for ever).

## Tried and could not prove
- One monitor checking both the replies and the held values: the default tactic did not prove it
  (cause not diagnosed). Split into `watch_turns` and `watch_values`.
- `watch_values` keyed on the question read off the actions instead of on the phase (tried twice,
  the second time with the question in its invariant): not proved. It reads the phase, and
  `watch_question` separately proves the two agree.
- The phase/question agreement as an extra check inside `watch_turns`: not proved there; proved as the
  separate `watch_question`.

## Isolation
While looking for AnTT documentation I ran `find` over `~/.cache/bazel` and listed one directory of the
AnTT source there (names only, no file opened), and probed `~/rattle/anttl` (absent). Nothing under
`~/hold`, `~/flex*`, the home bundles or other translators' folders was opened. A temporary folder
`tests/programs/vbt3mut` (mutation check) was created and removed by me.
