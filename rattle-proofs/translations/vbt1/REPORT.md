# vbt1 — report

Build: `cd ~/rattle/rattle && bazel build //tests/programs/vbt1/...` completes successfully
(no `?` hole, no `proved = False`, no axiom). Files:

- `src/lib.rt` — the six interface functions with their contracts, and six "whole call" theorem
  functions (empty bodies; the contract is the theorem). Every `// clause Rn` tag is here.
- `specs/Lib.antt` — the event-by-event table (`action`, `next`, `nextbad`, `nextquiet`), the run of a
  call (`acts`), the watchers (`pays`, `paychk`, `endchk`, `rowchk`, `livechk`) that read only events
  and actions, and the model of held values (`acct_after`, `amt_after`, `heldchk`).
- `proofs/Calls.antt` — the inductions for the whole-call theorems; `proofs/Lib.antt` — hands them to the
  goals of `lib.rt`. All one-step contracts are proved by the default tactic.
- `oracle/` — `oracle step|account|amount` as INTERFACE.md asks (decimal arguments; not proved).

How the statements are layered:

1. Each interface function is proved equal to its table in `specs/Lib.antt` (the code is written phase
   by phase, the table event by event). This alone would only restate the code.
2. Named one-step contracts on the functions (`ensures yes_pays {…}`), each a single clause row.
3. Whole-call theorems over **any list of events** from (phase 0, bad 0, quiet 0): a watcher that never
   sees the phase runs over the events and the actions and must answer 1.

Mutation checks, run and then reverted (the folder holds the real library):

- A machine that pays on a yes while it wants the amount (table and code changed together), with all
  the named one-step contracts removed: the build fails in `proofs/Calls.antt` at `pay_ok_step`
  (for `pay_only_after_confirm`), `held_ok_step` (for `pay_carries_confirmed_values`) and `live_step`.
  So the whole-call theorems reject that machine on their own.
- The same machine with the one-step contracts kept fails earlier, at `next`'s goals (`to_tool`).
- A false payment budget in the helper lemma fails `pay_step`: the lemma file is checked.

Statements that establish no clause alone: the four equalities `result ≡ specs.action …` (and `next`,
`nextbad`, `nextquiet`) are untagged links between the code and the tables.

## Clause table

| Clause | Proved statements (all tagged in `src/lib.rt`) | Status |
|---|---|---|
| R1 | `action.start`, `action.greets_only_on_start`, `next.start` | stated in part: start gives action 1 and phase 1, and action 1 happens only on a start before the call has started. "greet, then ask_account" in that order is the meaning of action 1 in INTERFACE.md, not proved. |
| R2 | `validaccount.accepted` / `.refused` / `.bit` (1 exactly when `n % 97 + last ≡ 98`, else 0), `action.bad_account`, `three_refused_accounts` (bad_account only to an invalid account) | stated in part: the check-value rule and the reply are stated in full; "10 digits", "written on two digits" and digit extraction are text handling outside the machine. `n` is not required to be below 10^8. |
| R3 | `validamount.accepted` / `.refused` / `.bit` (1 exactly when 1 ≤ c ≤ 500000, else 0), `action.bad_amount` | stated in part: the range and the reply; leading zeros, sign and decimal point are text handling, not stated. |
| R4 | `three_refused_accounts` (whole call), `action.third_refusal`, `nextbad.counts`, `.silence_keeps_row`, `.other_turn_breaks_row` | stated in full (with "refused" observed as "the bot said bad_account", see interpretations). |
| R5 | `action.confirm`, `next.to_confirm`, `pay_carries_confirmed_values` | stated in part: a valid amount while the bot wants the amount gives confirm; in the held-values model the confirm speaks of the held account and amount. "The last four digits" is text, not stated. |
| R6 | `pay_only_after_confirm`, `pay_carries_confirmed_values`, `call_ends_once` (whole call); `action.pay_only_on_yes`, `action.yes_pays`, `next.to_tool` | stated in full for the machine; "exactly that account and amount" is stated on the model of held values, not on the real surrounding code. |
| R7 | `action.no_asks_amount`, `next.no_wants_amount`; pays nothing follows from `action.pay_only_on_yes`; "keeps the account" is `acct_after` in the model (the account changes only in phase 1) | stated in part: keeping the account is a definition of the model, not a theorem about code. |
| R8 | `action.new_amount_new_confirm`, `next.new_amount_on_confirm`, `action.refused_amount_cancels`, `next.refused_amount_wants_amount`, `pay_only_after_confirm`, `pay_carries_confirmed_values` | stated in part: "at any time before the payment" is stated for the amount and confirm questions only; an amount while the bot wants the account is not remembered (R15 wins), and while the tool runs it is ignored. |
| R9 | `pay_at_most_once` (whole call) | stated in full. |
| R10 | `call_ends_once` (whole call), `action.paid_only_on_ok`, `action.failed_on_failure` | stated in full ("never a second call" also from R9; nothing at all follows the hangup). |
| R11 | `silence_and_goodbye` (whole call), `action.silence`, `nextquiet.counts`, `nextquiet.caller_resets` | stated in part: first and second silence give action 9, the third gives 8, caller events reset. That action 9 really repeats "the same say action" is the surrounding code's job. |
| R12 | `silence_and_goodbye` (whole call), `action.goodbye`, `next.goodbye` | stated in part: for the three questions (phases 1–3). Not before the start, and not while the tool runs (see interpretations). "Nothing paid": action 8 is not a pay, and after it nothing happens (`call_ends_once`). |
| R13 | `call_ends_once` (whole call), `action.ended`, `next.ended` | stated in part: after a hangup every event gets action 0 and the phase stays 4, for any call. "hangup directly follows bye and is last" holds because the only actions that hang up are 8, 10, 11, each ending "bye, hangup" by INTERFACE.md; that reading is not proved. |
| R14 | none | not stated: the log and all text are outside the machine, which never sees a digit. |
| R15 | `action.account_again`, `.amount_again`, `.confirm_again`, `.account_taken`; `next.account_only_when_wanted`, `.same_question`, `.still_wants_account`, `.still_wants_amount`; `nextbad.not_counted`; `pay_carries_confirmed_values` | stated in part: the reply, the unchanged question and "not counted" are stated in full; "not remembered" is how the model of held values is defined; "a yes after a confirm said again answers that confirm" is `pay_only_after_confirm` plus `action.yes_pays` (phase stays 3). |

## What the whole-call theorems say exactly

- `pay_at_most_once`: action 7 occurs at most once in the actions of any call.
- `pay_only_after_confirm`: action 7 occurs only on event 5 (yes) and only while the last thing the bot
  said is a confirm. Action 6 sets that; action 9 (say again) and action 0 keep it; any other action clears it.
- `call_ends_once`: after an action 8, 10 or 11 every action is 0. After a pay and until its result:
  event 10 gives exactly action 10, event 11 gives exactly action 11, any other event gives 0. Actions 10
  and 11 occur at no other time.
- `three_refused_accounts`: with r = number of bad_account said in a row (9 and 0 keep the row, any other
  action breaks it): action 3 only on event 2 and only when r < 2; event 2 when r = 2 gets exactly action 8;
  event 2 when r ≠ 2 never gets action 8.
- `silence_and_goodbye`: between the greeting and a pay or hangup, with s = silences in a row: silence
  with s < 2 gets exactly 9, with s ≥ 2 exactly 8; goodbye gets exactly 8; action 9 is given to nothing
  but a silence on a question.
- `pay_carries_confirmed_values`: in the model where the account is taken only on event 1 in phase 1 and
  the amount on event 3 in phases 2 and 3, the account and amount held at a pay equal those held when the
  last confirm (action 6) was said, for any events and any values.

## Interpretations

1. Before the start, every event but start does nothing; a start after the start does nothing.
2. While the tool runs (phase 5) only its result acts; caller turns and silences get action 0 and are
   lost. So R12 ("goodbye at any point") is not applied in phase 5: hanging up there would contradict
   "paid, bye, hangup" (R6) and "nothing paid" (R12) at once.
3. A tool result when no tool was called does nothing and changes no counter.
4. R15's "the question again" is action 2, 4 or 6 (6 = the same confirm; held values are unchanged);
   only a silence gets action 9.
5. The third refusal and the third silence give action 8 alone. The counters stop at 3 and are not
   cleared by the hangup; after the hangup the state no longer changes.
6. The row of refused accounts is kept by a silence and by events the bot ignores, and broken by every
   other caller turn (events 1, 3–8). In phases 2 and 3 every caller turn leaves it at 0.
7. The silence count is shared by the three questions; any caller turn (events 1–8) clears it; start and
   tool events leave it.
8. A valid amount on the confirm replaces the amount and gives a new confirm; a yes pays only in phase 3.
   A yes after a confirm repeated by action 9 or action 6 pays (phase is still 3).
9. Phases above 5 and events above 11 do nothing and change nothing.
10. `validaccount` returns 0 when `last > 98`, and does not bound `n`.
11. An invalid account in phase 1 with `bad ≥ 2` (also impossible values above 2) ends the call.
12. In the whole-call statement of R4, "refused" is what can be seen from outside: the bot said bad_account.

## Limits, and what was not proved

- The whole-call theorems are about `specs.acts`, the run built from the four tables. They reach the
  code through the four equalities `result ≡ specs.action …`; no compiled loop that drives a call is proved.
- The watchers answer 1 or 0; what each theorem means is what its watcher checks (listed above).
- Held values are a model of the surrounding code (one number for "which account", one for "which
  amount"). Nothing proves that the real code follows `acct_after` and `amt_after`.
- Not stated at all: R14; the text parts of R2, R3, R5; that the call always ends; R12 while the tool runs.
- Nothing that was tried failed to prove, and no statement was weakened to get through.
- `// clause` comments do not parse in `.antt` files, so the theorems are stated as contracts in
  `src/lib.rt` and their lemmas in `proofs/Calls.antt` carry plain `--` comments.
