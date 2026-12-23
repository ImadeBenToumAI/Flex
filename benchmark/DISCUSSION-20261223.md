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
| Flex "full" proofs + Rattle reference | 13 of 15 | 13 of 15 | 0 of 8 |
| Flex, class-level property proofs (new) | 15 of 15 | 15 of 15 | 0 of 8 |
| Hidden checks (the benchmark's yardstick) | 11 of 15 | 13 of 15 | 0 of 8 |

What this shows:

- **The "full" Flex proofs were not complete.** They let through 6 of 30 unseen wrong repairs
  (1 of 28 on the author's own pool).
- **Proofs written from the vulnerability class, not from the bug, rejected all 30** and no
  right repair. They were committed (`dbf6c8a`) before the independent files were opened; the
  labels of the entries had been seen.
- **The hidden checks miss 6 of 30.** "Zero wrong deliveries" in campaign 5 means zero failures
  of these hidden checks, which are themselves incomplete.
- **The Rattle row above is the wrong question.** It scores Rattle against the whole product
  contract, which it was never specified for. See the next section.

## Positioning agreed in the discussion: two layers, not two gates

- **Flex is the product layer.** It proves a delivery against the product contract: everything
  the README requires, whoever wrote the code and in whatever language.
- **Rattle is the technical layer.** It proves one small technical core against a formal
  specification: here, one decision per task (does a name leave the folder; is a sort column
  one of the three allowed).

Used as a second delivery gate, Rattle only repeats part of what the Flex proofs must already
cover, which is why it adds nothing once those are complete. It must not be extended to user
lookup, user ids or missing notes: that would be rewriting the Flex proofs in Rattle.

### The same 30 wrong repairs, scored by layer

Each wrong repair was put in one of two bins by reading its author's witness: the repair gets
the technical decision wrong (in Rattle's specification), or it gets something else in the
contract wrong (product behaviour). The binning was done by the author of the reference.

| Bin | Wrong repairs | Rattle reference rejects | Flex class-level proofs reject |
|---|---|---|---|
| Technical decision, `notes` (which names are refused) | 12 | 9 | 12 |
| Technical decision, `store` (which sort values are allowed) | 7 | 7 | 7 |
| Product behaviour (user lookup, user id, missing note, error type, read before check) | 11 | 2, by accident | 11 |

- **Inside its specification, the proved decision was never wrong.** The 3 `notes` misses
  (`unnormalised_base_compare`, `relpath_startswith_dotdot`, `one_subfolder_limit`) come from
  the unproved test harness around the reference: one spelling of the base folder, three
  existing files, none deeper than one folder, none starting with two dots.
- **Outside its specification, 9 of 11 pass**, as expected. Those are the product layer's job.
- **Three separate causes of a miss**, to keep apart from now on: the specification does not
  cover it (scope); the inputs did not exercise it (harness); the proof is wrong (none seen).
- **The owner's point stands:** nothing guarantees the Rattle specification is complete. What
  Rattle guarantees is narrower and stronger: the core does what its specification says.

### Experiment that uses Rattle in its own role (proposed, not run)

Today the models rewrite the security decision in Python and Rattle can only test the result.
In its own role, the proved core is shipped in the starter repository and the model wires it
in; Flex then checks the product contract around it. Same gate, same seeds, `notes` and
`store`. It is a different task, not a gate comparison, and the Python glue stays unproved.

## Later the same day: `session`, the models' own deliveries, and an adversarial review

**All three tasks, 45 wrong repairs by independent authors** (and 12 right ones, none rejected by any level):

| Check | Wrong repairs rejected |
|---|---|
| Flex, reported checks | 13 of 45 |
| Flex, "full" proofs (campaign 5) | 32 of 45 |
| Flex, class-level proofs, version 1 | 42 of 45 |
| Flex, class-level proofs, version 2 | 40 of 45 |
| Hidden checks (the benchmark's yardstick) | 32 of 45 |

**The class-level proofs had a defect of their own, found by replaying real deliveries.**
Replayed on the 76 deliveries that models made in campaign 5 and pilot 6, version 1 rejected 24
of the 53 that pass the hidden checks. 23 of them were `session` deliveries refused by one
over-strict check (a token that is not text, which the README never mentions); the shortest
correct repair failed it. Version 2 removes that check. A proof set can be wrong in both
directions, and only real deliveries showed this one: the 12 right repairs of the independent
authors all passed version 1.

**"Zero wrong deliveries" is corrected.** Version 2 still rejects 4 deliveries that pass the
hidden checks. Three are real contract violations: `session` repairs by Mistral Small that add
a delimiter to the token format, so the hand-written checks never reach the decoder, and that
load a list as a session. One was accepted by the full-proof gate in campaign 5
(`mistral-small-24b/11-session-C`), one in pilot 6. So campaign 5 has at least 1 wrong delivery
of 34 under full proofs, not 0; the hidden checks missed it. The fourth is the `notes` delivery
already known (FileNotFoundError for a name that leaves the folder).
All 23 deliveries that fail a hidden check are rejected by the full proofs and by the class proofs.

**An independent reviewer who could read the proofs broke them.** Given the full and class-level
scripts and asked to defeat them, a reviewer produced 25 wrong repairs that pass all of them
(6 `notes`, 8 `store`, 11 `session`), each with a witness: 22 plausible ones and 3 tuned to the
test inputs. The reviewer also produced 4 right repairs that are rejected (`independent/review-findings.json`). Examples:
a symlink inside the folder; a sort value with a trailing newline; a `GLOB` lookup; a token
format the hostile tokens of the proofs never target. Blind authors: 40 of 45 rejected. An
author who can read the proofs: 22 ways through.

## Does Flex cover Rattle's perimeter? The reviewer's escapes, run through Rattle

The owner's doubt: if class-level Flex proofs let none of the 30 blind wrong repairs through,
Flex seems to cover what Rattle covers. Test: the 14 wrong repairs of `notes` and `store` that
the reviewer got past the class-level proofs (`REVIEW-ESCAPES-R.json`; all 14 show their
violation on the repair and not on the correct one).

- **Rattle used as a second gate rejects 1 of the 14** (the one tuned to the test folders). As a
  gate that tests a delivery, it does not see what the Flex proofs miss. On this point the
  doubt is right: as delivery gates, the Rattle reference adds almost nothing to class-level
  Flex proofs on these tasks.
- **What only Rattle gives is a statement about every input, for the core itself.** Two of the
  escapes are sort checks that accept `total` followed by a newline or in another case. Tests
  sample inputs and missed them; the proved `sortable` refuses them by proof, for all inputs.
  That guarantee exists only when the proved code is the code that runs, which is what pilot 8
  tests. A hand-written repair that calls the core shows 13 of these 14 violations gone, but
  about 4 of them thanks to the core and the rest thanks to the unproved code around it.
- **The proved core is still fooled by one of them:** a symlink inside the folder. Its
  specification reads the text of the name and never the disk. The proof holds; the
  specification is incomplete. Same lesson as the public reports of specification bugs in
  Rattle-verified code.

## Limits

- The independent authors are Claude subagents: a separate context, not a different vendor.
- 15 wrong repairs per task is a sample. "15 of 15" is not "complete".
- The class-level proofs are not used in any live gate yet. Version 2 was changed after seeing
  the deliveries it is scored on.

## What follows from it

- No claim that either tool makes a delivery "proved safe". The claim that holds is a measured
  one: this set of proofs rejects N of M wrong repairs written by someone else.
- Completeness has to be measured for every proof set, Flex or Rattle, with repairs from an
  author who has not seen the proofs.
- Proofs should be written per vulnerability class from the contract, not from the reported bug.
- A Rattle reference for `session` is dropped from the open items: that task has no small
  technical core to prove.
