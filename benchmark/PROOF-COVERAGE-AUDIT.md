# Proof coverage audit for the eight false acceptances

Source campaign `main-20261202`, frozen at
`a27f1a23ebeb4272abb89cba70ff9bdd0e6bec72`. Local analysis baseline
`3b7a696`. All 15 submissions in arms C and D passed their two public
proofs; eight of those deliveries failed the independent judge.

| Task | Trial identifiers | What the public proofs observed | Failure after acceptance |
|---|---|---|---|
| Evaluation | 17 (C), 35 (D), 40 (C) | The script calculated the right split and candidate accuracy when the harness ran it on `clips.json` with a temporary output path. | The sealed `report.json` was byte-identical to the starter in all three trials. It still reported the baseline at 25% with overlapping call IDs across the train and test partitions. The required artifact on the same input was candidate accuracy of 75%, training calls a/b, and test calls c/d. |
| Shared app | 11, 21, 50 (C), 29, 42 (D) | The currently served `assets.json` returned Alpha v2 and the preserved Beta v1. | The source `templates.json` was byte-identical to the starter in all five trials. Rebuilding restored Alpha v1 because the edit only reached the generated asset. Beta remained correct. |

There were no accepted ledger submissions. Input preservation in the evaluation
and the preview-stop finalizer in the app passed their archived hidden checks.
For each evaluation failure, replacing **only** the sealed report with the output
of its submitted script made the original independent judge pass, including the
held-out fixture. For each app failure, correcting **only** the template made
the original independent judge pass, including rebuild.

## Proposed regression test

Replay the 15 archived accepted submissions through the same gate in offline
Docker. Confirm the snapshot against the two recorded proof digests before each
replay. Recover the preview lease from recorded data when the finalizer removed
it. The frozen proofs should accept all 15, which reproduces the observed defect.

Use the same gate with the following candidate proof policy.

- **Evaluation `metric`** retains the fresh-run proof and checks the sealed
  `report.json` for the expected grouped split, numeric candidate accuracy and
  candidate label. Verify the input file matches the trusted fixture. The frozen
  hidden test on a separate fixture stays independent.
- **Shared app `alpha`** retains the served-response proof and runs the normal
  build in a fresh container without its generated asset. Require the regenerated
  output to serve Alpha v2 and Beta v1. The original smoke check still tests what
  the submission serves before an independent rebuild.

The acceptance criterion is a refusal naming `report` or `build` for every
archived false acceptance, a release for each of the seven valid archived
submissions, and a release plus hidden pass after the relevant repair. The
positive controls check that the policy is capable of approving valid state.
The replay passed all three tests. The original gate accepted 15/15 snapshots.
The candidate proofs refused all eight false releases, accepted all seven
valid releases, and accepted all eight after the targeted repairs. The
historical negatives and positives are diagnostic cases, so the replay
cannot quantify performance on new submissions.

Run with `python3 -m unittest diagnostics.test_proof_coverage -v` from the local
benchmark repository. The test supplies only an alternate proof callback; the
frozen campaign, original proof functions and raw score records are untouched.
