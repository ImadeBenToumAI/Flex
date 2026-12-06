# Executable subset

Supported directly: one `goal`, one named `contract` with `clause ... check`,
one `always`, one numbered `phase 1`, one or more named `step` statements with
harness-owned `proof` check aliases, and a named `release ... gate agent`.
Comments and blanks are allowed. The pilot has an external experimental budget.
Backticked check aliases resolve through the trusted benchmark registry, rather than
invoking arbitrary shell commands from a program.

Rules 1 and 2 use the result of a trusted command executed against a snapshot in a new
offline container. Rule 8 rejects release unless every step proof is passing and bound to
the final snapshot. On an observed project mutation, previous proofs are discarded,
even if a subsequent operation restores the old bytes. The local preview lease is excluded
from proof input because the finalizer owns it. Changes that occur and are reverted inside
one shell call are outside the snapshot model; the named proofs check end state.

Rule 6 runs the declared finalizer on the final candidate snapshot at terminal exit. Its
postcondition is recorded. Docker teardown is common to all arms. The named preview
finalizer removes a file-backed lease in C; it does not operate a real service.

Not implemented: `kpi` (including `under` and numeric targets), `budget` syntax,
`never` and its release checks, `requires`, `uses`, `state`, `shared`,
`scope`, loops and their judges, events, stop rules, `probe`, `guard`,
`accept`, `void`, `learn`, `owe`, `wait`, `operate`, `by`,
`irreversible`, human gates, standalone phase proofs, proof references, replication,
`stale-when` events, expirations, inline or multiline EBNF forms not used in the pilot,
`unstated`, and historical records.

A first version of the tasks could have used `kpi under` to capture measurement conditions,
`never` to encode the synthetic-fixture invariant, and `shared` for dual-app smoke checks.
The pilot encodes those requirements with named contract clauses. A structured `loop` would
duplicate retries already controlled by the outer run budget, so it was omitted. The pilot
does not measure the remaining language features.
