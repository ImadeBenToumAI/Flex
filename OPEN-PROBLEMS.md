# Open problems

Thirteen things Flex cannot do or does not know yet. Each is an invitation: propose a construct,
the rule a runtime must enforce for it, and one example program.

## From writing real projects in the language

1. **A proof withdrawn after shipping.** `void` reopens steps and releases. It says nothing about
   a number already quoted or a build already in users' hands.
2. **Breaches by a person.** `never` binds the agent. A person at the keyboard is outside it. The
   language can record the breach afterwards (`owe`); it cannot prevent or detect it.
3. **Changing the goal.** A scope decision taken mid-project has no statement. The program is
   silently no longer the one that ran.
4. **Invariants across programs.** "Do not break service B while changing service A" involves two
   programs. `shared` covers one program's view only.
5. **Human verdicts.** A listener's or reviewer's judgement is a proof that cannot be replayed,
   has no fingerprint and varies between judges.
6. **Which statistical test.** "Intervals overlap" and "baseline inside the new interval" can give
   opposite verdicts on the same data. The language lets the author write either.
7. **The cost of proving.** Some proofs cost real compute. `budget` covers the work, not the checks.
8. **Plans that are discovered.** Often the real work is finding out what the work is. A program
   written up front does not contain that step.
9. **Side effects.** Two runs can pass the same proof and leave different things behind. "The proof
   is the meaning" is a choice with a price.
10. **Program and record.** Run records need a defined trace format, and a rule for which wins when
    program and record disagree.

## From the experiment

11. **Proof quality.** Our first proofs looked beside the deliverable and the gate released 8 wrong
    results out of 15. How does an author write a proof that inspects what ships, and how is a
    proof tested before it is trusted?
12. **A runtime for the rest of the grammar.** Targets, loops, several phases, human gates, state.
    Today only one phase, a contract, proofs, a file finaliser and `gate agent` run.
13. **Replication.** Other models, especially frontier coding agents; tasks and proofs written by
    people who did not design the language.
