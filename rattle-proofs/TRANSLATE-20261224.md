# From Flex clauses to a Rattle specification: translation trial (uncounted)

Written before the translators start.

**Question.** A product engineer writes the requirements as Flex clauses, in product words. Can
a model turn them into a Rattle specification, machine and proofs, and how do we know the
result is complete and faithful?

**What it is not.** The translator is a model, not Flex. `REQUIREMENTS.dl` is the task text's 15
rules wrapped as clauses. The mechanical Flex part is the cover check below.

**Set-up.** Three translators (three models of one family), each alone, given only
`REQUIREMENTS.dl`, `nlu.py`, the Rattle documentation, the `flexcore` program as a syntax
example, and an interface: the signatures of six functions (`action`, `next`, `nextbad`,
`nextquiet`, `validaccount`, `validamount`), the event and action numbers and the phase numbers.
The interface discloses the state layout of the hand-written machine, not its transitions, its
specification or its proofs. The hand-written machine was removed from the build machine.

**Judges, fixed now.**
1. Build: every function proved against its contract by the Rattle build.
2. Cover (the Flex step): a script refuses a translation in which a clause has no proved
   theorem tagged with its number. A second reader then grades each tagged theorem: states the
   clause, weaker than the clause, or not about it.
3. Same machine: exhaustive comparison with the hand-written machine over every phase, counter
   and event; each difference is adjudicated against the text.
4. Wrong machines: the 14 wrong machines of the hand-written trial placed under each
   translator's specification; how many its proofs reject.
5. Behaviour: the reference bot on each translator's machine against the 90 fresh checks.

**Reading.** 14 of 14 rejected with all clauses covered means the model-made specification is as
tight as the hand-written one on this task. Fewer means the product engineer cannot trust the
translation without the outside judges, and which judge caught it is the result.

---

# Results (same day)

Three translators (Fable, Opus, Sonnet), each alone, 12 to 16 minutes each. Three outside judges,
each a different agent from the translator it judged, 10 to 20 minutes each.

| | vbt1 (Fable) | vbt2 (Opus) | vbt3 (Sonnet) |
|---|---|---|---|
| Builds and proves, no axiom | yes | yes | yes |
| Cover check (clauses with a tagged statement) | 14 of 15, refused for R14 | 14 of 15, refused for R14 | 14 of 15, refused for R14 |
| Same machine as the hand-written one, on the 147 transitions that can occur | 0 differences | 0 differences | 0 differences |
| The 14 wrong machines rejected | 14 | 14 | 9; 3 accepted; 2 not expressible |
| ... of which by a clause-level statement in the build output | 14 (8 of the 9 dialogue ones by a whole-call theorem alone) | 9; 5 stopped earlier by a helper invariant | 9, all by whole-call statements |
| Judge's grading of the 15 clauses: states it / weaker / none | 7 / 7 / 1 | 9 / 5 / 1 | not counted the same way; R2, R3, R5 weaker, R14 none |

What the outside judges found that the translators' own reports did not say:

- **vbt3 accepts three wrong validators** (check digits, amount accepts 0, accepts 500001): the
  specification of the two validity functions is a one-line copy of the code. The hand-written
  specification has the same weakness; the earlier test of it changed the code alone, which a
  copy always catches. It was not run under the stricter rule.
- **vbt1 accepts a machine that can never pay** (a valid account leaves the bot on the account
  question while it says ask_amount) and one that returns to the account question after a refused
  amount. Its theorems are almost all "never does X"; none says a correct call reaches a payment.
  It also accepts four wrong models of the held values without any proof edit.
- **vbt2's helper invariants hide the clause statements**: a failure in the helper file stops
  the build before the clause file is checked, so for 5 wrong machines the build did not show
  that a clause statement rejects them (the judge showed it by hand).
- In all three, "exactly that account and amount", "keeps the account", "not remembered" hold in
  an abstract model of the surrounding code, mostly by definition. Nothing ties the model to code.
- All three translators marked several clauses "stated in full" that a second reader graded weaker.
- The three machines differ where the text is silent (a goodbye or a silence while the payment
  tool is running: one ignores it, two hang up). Those events cannot occur in our harness.

## Reading

- A model turned 15 product clauses into a proved Rattle machine in a quarter of an hour, three
  times, with no Rattle written by a person, and the three machines behave as the hand-written
  one does. The writing of the specification is not the bottleneck on this task.
- The build passing told us nothing about completeness. Each translation had a different hole,
  and each hole was found only from outside: by the cover check (R14, all three), by wrong
  machines (validators, the never-pays machine), by a second reader (over-claimed clauses).
- That outside layer is where a delivery language has a job: clause-to-statement cover, a
  wrong-machine pass per clause, and a check that the statement is not a copy of the code.
  Only the first exists as a script (`benchmark/runtime/rattle_cover.py`); the other two were
  done here by agents.

## Limits

One task, one family of models, one run each. The interface given to the translators fixed the
state layout. The wrong machines were applied by agents, each with its own choices; the counts
are not strictly comparable across the three columns. The judge of vbt3 did not try extra wrong
machines; the judge of vbt1 did. Behaviour through the 90 fresh checks: not run yet for the
translations (the exhaustive comparison makes a difference unlikely).

## Added after review

- Behaviour judge, now run: the reference bot on each translated oracle fails 0 of 182 checks
  (this replaces any "not run yet" above).
- The 188 raw differences between translations and the hidden machine are all on events that cannot
  occur; this is the evidence the translators did not copy it.
- Limits: the hand-written machine never faced the stricter judge, so the columns compare judge
  effort as much as translator quality; two translators reported reading outside their allowed list;
  for wrong machines 10 and 11 on `vbt1` the judge edited the definition behind the theorem, the
  build failure was a proof-script failure, and the theorem's falsity came from the judge's simulation.
