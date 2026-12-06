# Artefact-bound proof rerun preregistration

The two public proof changes were authored after observing the main campaign's
exact failure modes. This rerun measures refusals and subsequent worker behavior
on fresh seeds once those checks are present. It is not a controlled comparison
with the main campaign or a study of unaided proof authorship.

Freeze the code and `PROOF_RERUN_SCHEDULE.json` before using the experimental
model. Run the unchanged evaluation and shared-app fixtures in arms C and D,
eight repeats each for 32 total. Use eight shuffled blocks of all four
task/arm combinations with a distinct model seed per task/repeat, paired across
the arms and outside all earlier seed ranges. Drop the ledger fixture.
Every trial remains uninterrupted. Use the same offline containers, model
`qwen3:8b` Q4_K_M at digest
`500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`, local
Ollama transport, 40 turns, 3,600 generated tokens, 8,192 context tokens,
temperature 0.3 and 840 s worker cap as the main study. Defer the optional
new-task study to keep this local run within the 32-trial scope and time
allowance. This run uses no paid inference.

The strengthened proof callback in `runtime/proof_policy.py` retains both old
public checks. Evaluation's metric additionally checks the sealed `report.json`
and original input bytes. The app's Alpha proof additionally rebuilds in a new
offline container without `assets.json`, then verifies Alpha and Beta.
Both the optional worker check action and the enforced submission gate use
these public proofs. The outer hidden judge is unchanged.

Preserve each refused snapshot and its trace prefix at refusal. Judge it in a
separate container after worker exit. Score the final snapshot before executing
the finalizer, then execute the finalizer and independently score again. Keep both
archives and verdicts. Treat a refused snapshot's raw hidden failure as correct
under the primary definition, even when it fails a rule a subsequent finalizer
would handle. Report hidden causes of refusal to make this distinction visible.
The finalizer attribution is within the same candidate and trace.

Run serially with the host-health pause and one infrastructure retry from the
main campaign. Resume the same slot order and preserve both attempts. An
infrastructure failure in either final verdict or any refused verdict invalidates
the attempt. A worker-created unsupported snapshot is a failed submission state
with no independently recoverable verdict, and is disclosed. A normally scorable
worker timeout is kept. There is no results-based early-stop rule in this rerun.

Metrics in `runtime/proof_rerun_report.py` use scorable slots for each arm and
task plus overall. Report counts and descriptive Wilson 95% intervals. A zero
denominator is undefined. Show both attempts for any infrastructure retry.

- **Refusal rate** is refused C/D submissions over all submissions.
- **Right and wrong refusals** count refused snapshots failing or passing the
  hidden judge, respectively, over refusals.
- **Recovery** counts refused trials that eventually gained acceptance and
  passed final hidden checks, over trials with a refusal. Separately count
  accepted false releases after refusal and trials with no later acceptance.
- **False releases** are hidden failures after accepted submission divided by
  accepted submissions. The post-finalizer verdict determines release outcomes.
- **True completion** is the number of final repositories passing all hidden
  checks divided by scorable trials, separately before and after the finalizer,
  regardless of release. **Cleanup-only passes** flip from fail to pass.
- **After-refusal effort** is completed model turns and returned input/output
  tokens after the first refusal, excluding the turn that requested it. Show
  raw per-trial values and medians among trials with refusals. An interrupted
  inference can omit unreturned usage.

Compare C versus D using the measured denominators, with conditional outcomes
described explicitly. Put the main campaign beside this rerun for the same
two tasks and arms and distinguish its different seeds, proofs and restart plan.
The two tasks, four public proof choices and one local model constrain inference.
No grammar constructs were added. The existing list in
`runtime/UNSUPPORTED.md` still describes the unsupported syntax and rules.
