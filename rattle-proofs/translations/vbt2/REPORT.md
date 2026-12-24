# vbt2: what is proved of the fifteen clauses

`bazel build //tests/programs/vbt2/...` passes. The Bazel rule allows no axioms.

How it fits together:

- `src/lib.rt`: the six functions, all `#[total]`. `action`, `next`, `nextbad`, `nextquiet` are proved equal to the
  table in `specs/Machine.antt`. That contract restates the code, so it carries no clause tag.
- `specs/Calls.antt`: the vocabulary of the clauses. It reads only a log of (event, action) pairs, and knows no phase
  or counter. `log`, `does` and `after` at its end run the table on any list of events, **newest first**.
- `proofs/Requirements.antt`: the clauses, for every list of events (so at every point of every call).
- `specs/Values.antt`, `proofs/Values.antt`: which account and which amount, in an abstract model of the code around
  the machine. This model is an ASSUMPTION about that code. Nothing proves that the real code follows it.
- `proofs/Tracking.antt`, `proofs/Ending.antt`: lemmas, no clause.
- `oracle/`: not proved, it only parses and prints.

The tags stand in a block comment (`{-`, one `// clause Rn` line per clause, `-}`) directly above the statement,
because AnTT's own line comments start with `--`. In `src/lib.rt` they are plain comment lines.

Files: Q = `proofs/Requirements.antt`, V = `proofs/Values.antt`, L = `src/lib.rt`.

| Clause | Proved statements | Status |
|---|---|---|
| R1 | Q: `greets_at_start`, `greets_only_at_start`, `greets_once`, `greets_before_all` | stated in full |
| R2 | L: `validaccount` (`accepts`, `only`, `refuses`); Q: `takes_account`, `refuses_account` | stated in part: the check value and the answers are; that the text is exactly 10 digits, and how it is split into 8 and 2, is outside the machine |
| R3 | L: `validamount` (`accepts`, `only`, `refuses`); Q: `amount_is_confirmed`, `amount_is_refused` | stated in part: the range 1 to 500000 and the answers are; leading zeros, signs and decimal points are text, outside the machine |
| R4 | Q: `refuses_account`, `third_refusal_ends`, `three_refusals_end`, `silence_keeps_the_row`, `another_turn_breaks_the_row`, `ends_only_for_a_reason` | stated in full |
| R5 | Q: `amount_is_confirmed`, `confirms_only_after_both`; V: `confirm_has_both` | stated in part: a confirm is said with the account and the amount held (model); that it speaks only the last four digits is wording, outside |
| R6 | Q: `pays_only_after_confirm`, `yes_pays`, `success_is_said`, `paid_only_on_success`, `yes_after_repeated_confirm`; V: `pays_what_was_confirmed` | stated in full, "exactly that account and amount" only in the model |
| R7 | Q: `no_asks_amount`; V: `no_keeps_account` | stated in full, "keeps the account" only in the model |
| R8 | Q: `amount_is_confirmed`, `amount_is_refused`, `refused_amount_cancels`, `pays_only_after_confirm`; V: `new_amount_replaces` | stated in full, "replaces the old one" only in the model. An amount before the account is taken falls under R15 |
| R9 | Q: `pays_at_most_once`, `no_second_try` | stated in full |
| R10 | Q: `failure_is_said`, `failed_only_on_failure`, `paid_only_on_success`, `one_outcome`, `no_second_try` | stated in full |
| R11 | Q: `silence_repeats`, `third_silence_ends`, `three_silences_end`, `caller_resets_silence`, `repeats_only_on_silence`, `yes_after_silence`, `ends_only_for_a_reason`; V: `silence_repeats_the_same` | stated in full while a question is open (see 3 below) |
| R12 | Q: `goodbye_ends`, `goodbye_pays_nothing`, `goodbye_adds_no_payment`, `ends_only_for_a_reason` | stated in full, but see 2 below |
| R13 | Q: `hangup_is_last`, `nothing_after_hangup` | stated in full |
| R14 | none | not stated: the machine never holds an account number and writes no log. This is a property of the code around it |
| R15 | Q: `off_topic_asks_again`, `off_topic_is_no_refusal`, `yes_after_repeated_confirm`, `yes_after_silence`, `every_turn_is_answered`, `takes_account`; V: `account_is_kept`, `off_topic_is_forgotten` | stated in full, "not remembered" and "the same confirm" only in the model |

## What had to be interpreted

1. Before the start, every event but the start does nothing, a goodbye too (R12's "at any point" is read as: of a
   call that has started).
2. A goodbye while the tool's result is awaited: bye, hangup (R12 taken literally), and a result that comes later is
   met by nothing (R13). The tool was already called then, so money may have moved. What is proved is that the goodbye
   adds no call of the tool and no "paid". "Nothing paid" is proved without that limit when a question is open.
3. While the tool's result is awaited, no question is open. So silence and any caller turn but a goodbye do nothing,
   and those silences don't count (`nothing_while_paying`, untagged). R11 and R15 don't say.
4. A second start, a tool result when no tool was called, and an unknown event number do nothing, and leave the
   question and both rows as they were (`no_turn_does_nothing`, untagged).
5. "Directly follows a confirm" (R8) means that the confirm is the last thing the bot said, said again included, as
   R15 has it. An event answered by nothing in between doesn't count.
6. "Refused in a row" (R4): any caller turn but a refused account breaks the row, so an amount or an unrecognised
   text while the account is wanted does.
7. For R15 the machine answers with 2, 4 or 6, and keeps 9 for silence. At the confirm, 6 for such a turn has to be
   said with the amount already held. The code around must not take a new amount then (it does so only on event 3).
8. After event 1 the code around must store the account only if the bot wanted it (phase 1). The action number 4 alone
   doesn't tell, since a valid account in phase 2 is answered by 4 as well.
9. `validaccount` refuses an `n` above 99999999, which is no eight-digit number.
10. The counters stop at 3, stay as they are after the end, and phases above 5 do nothing and stay.

## What could not be stated or proved

- Nothing that was tried stayed unproved, and no statement was weakened.
- Not stated: R14, the text parts of R2 and R3, and the wording of the confirm in R5.
- Not proved: that the code around the machine follows `specs/Values.antt`, or passes the right events.

## A check that the statements bite

23 wrong versions were built, and all fail. In 13 a single place was changed: ten in the table, three in the code. In
10 the table was changed consistently, as a plausible wrong machine. Eight of those fail in the clause statements
themselves, for example a yes that pays while the amount is wanted, a fourth refusal instead of a third, or a no that
asks for the account again. Two (a second try after a failure, a second greeting) fail in `Tracking.antt`, whose
invariant includes "at most one payment" and "at most one greeting".
