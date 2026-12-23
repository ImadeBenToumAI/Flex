# Discussion record, 2026-12-23: what Flex and Rattle guarantee, and what they do not

Record of a voice discussion with the project owner, written the same day. The numbers are
exploratory: nothing here is preregistered or counted as a campaign result.

## Points raised by the owner

1. **Flex with incomplete proofs is worse than no gate.** In campaign 5, on `notes` and `store`,
   the gate with reported checks gave 8 wrong deliveries of 23 and 4 right, against 5 of 24 and
   10 right with no gate. The gate hands out a false green light. This is an angle of attack on
   Flex, because nothing guarantees that a set of proofs is complete.
2. **Rattle earns its place when the Flex proofs are incomplete.** Replaying the same deliveries
   through the Rattle-proved reference: no gate, 5 wrong becomes 1; reported checks, 8 wrong
   becomes 1. With full proofs it changes nothing (0 wrong either way).
3. **The same objection applies to Rattle.** Nothing guarantees that the formal Rattle proofs
   are complete either. Rattle proves that the reference meets its specification. It does not
   prove that the specification covers every way a repair can be wrong, and it does not prove
   the Python that is delivered. Completeness is not solved by Rattle, it is moved to the
   specification. The owner asked for this to be stated and for an experiment on it.

## The experiment, same day

Three independent authors (Claude subagents with no access to the proofs, the hidden checks
or the existing pool) each wrote 15 wrong repairs and 4 right repairs of one task, from the bug
report and the README only, each wrong repair with a witness input. Scored so far: `notes`
and `store`, 30 wrong repairs, 8 right repairs. All 30 witnesses fail on their entry and pass
on this repository's correct repair.

| Check | `notes` wrong rejected | `store` wrong rejected | Right repairs rejected |
|---|---|---|---|
| Flex, reported checks | 4 of 15 | 4 of 15 | 0 of 8 |
| Flex, "full" proofs (campaign 5) | 12 of 15 | 12 of 15 | 0 of 8 |
| Rattle-proved reference alone | 11 of 15 | 7 of 15 | 0 of 8 |
| Flex "full" proofs + Rattle reference | 14 of 15 | 13 of 15 | 0 of 8 |
| Flex, class-level property proofs (new) | 15 of 15 | 15 of 15 | 0 of 8 |
| Hidden checks (the benchmark's yardstick) | 11 of 15 | 13 of 15 | 0 of 8 |

What this shows:

- **The Rattle reference is not complete.** It lets through 12 of 30 wrong repairs. Its
  specification covers one decision per task (does a name leave the folder; is a sort column
  allowed) and says nothing about the rest of the contract: user lookup, the user id, a missing
  note. The owner's point 3 is confirmed by measurement.
- **The "full" Flex proofs were not complete.** They let through 6 of 30 unseen wrong repairs
  (1 of 28 on the author's own pool).
- **Together they still let 4 through.** Two incomplete checks do not add up to a complete one.
- **Proofs written from the vulnerability class, not from the bug, rejected all 30** and no
  right repair. They were committed (`dbf6c8a`) before the independent files were opened; the
  labels of the entries had been seen.
- **The hidden checks miss 6 of 30.** "Zero wrong deliveries" in campaign 5 means zero failures
  of these hidden checks, which are themselves incomplete.

## Limits

- The independent authors are Claude subagents: a separate context, not a different vendor.
- 15 wrong repairs per task is a sample. "15 of 15" is not "complete".
- `session` and the replay of model deliveries through the new proofs were still being scored
  when this record was written, as was an independent review of the new proofs.

## What follows from it

- No claim that either tool makes a delivery "proved safe". The claim that holds is a measured
  one: this set of proofs rejects N of M wrong repairs written by someone else.
- Completeness has to be measured for every proof set, Flex or Rattle, with repairs from an
  author who has not seen the proofs.
- Proofs should be written per vulnerability class from the contract, not from the reported bug.
