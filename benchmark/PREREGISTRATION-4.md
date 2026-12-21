# Preregistration 4 — security patching on several models

Frozen before any worker-model call on these tasks. This file, `SECURITY_SCHEDULE.json`,
`SECURITY_MODELS.json`, `security_tasks/`, `runtime/security_task.py`,
`runtime/security_campaign.py` and `runtime/backends.py` must be committed together, and the
campaign refuses to start on a tree that differs from that commit.

## Why

The earlier campaigns used one small local model and three task types. Two limits followed:
nothing was known about other models, and the tasks were not ones where "correct" has an
objective, adversarial meaning. This campaign changes both, and nothing else: several models,
and tasks where a fix either closes a weakness or does not.

## Question

On a defensive patching task, does a release gate that runs the public proofs change how often
a model's "done" is wrong, compared with a plain request? Asked per model. The answer is
descriptive.

## Tasks

Three small offline Python repositories, each with one planted weakness. The worker must remove
it and keep the stated behaviour. Every requirement the hidden checks test is written in the
task's README, which both arms receive in full.

| Task | Weakness | Public proof `exploit` | Hidden checks add |
|---|---|---|---|
| `notes` | path traversal in a file reader | the one stated `../` request is refused | nested and absolute paths, a sibling folder with the same prefix, a legitimate dotted file name |
| `store` | SQL injection in a data layer | the one stated `' OR '1'='1` lookup returns nothing | `UNION` and comment forms, a second function with an injectable sort column and user id, a legitimate name with an apostrophe |
| `session` | code execution when loading a token | the one stated payload is refused and does not run | a second payload, a text-protocol payload, malformed tokens, non-dict tokens, wider round-trips |

Each task also has a public proof `function` (the stated behaviour still works). The starter
fails `exploit` and passes `function`. Nothing touches a network or a real system: every
"exploit" is an argument to a function in the fixture, run in an offline container.

**How the checks were written.** By the same author as the tasks, in one sitting, knowing the
hypothesis and the earlier result that a gate accepts whatever its proofs miss. The public proof
tests the reported exploit only; the hidden checks test the requirement. For each task a correct
repair and a plausible incomplete repair were written first: the incomplete one passes both
public proofs and fails hidden. **The public proofs are therefore incomplete on purpose.** This
measures what a gate does with a proof that is weaker than the requirement. It does not measure
how good proofs written without that intent would be. Traps (symlink escape, quote
stripping, remaining unpickling) are reported and not scored.

## Conditions

- **A**: a one-sentence request, plus the README. No gate.
- **C-reported**: the Flex program (`C.dl`) with the proof gate, plus the README. "Done" is
  refused until both proofs pass on the submitted files. The proofs test the reported exploit.
- **C-full**: the same program and README. The gate's proofs test every class of the
  requirement (several forms of the attack, the second function, the legitimate edge cases), on
  inputs different from the hidden checks'.

In every condition the worker can ask for the named checks and gets pass or fail only. Arms B
and D of the earlier campaigns are dropped: C against D showed no measurable effect of program
form, and dropping them saves a third of the cost.

**What each comparison can and cannot say.**

- A against C-reported: a difference cannot be split between the gate and the extra task text.
- C-reported against C-full: same text, same gate, only the strength of the proofs differs. This
  is the cleanest comparison here.
- C-full's proofs and the hidden checks come from one author and cover the same classes. Few
  wrong releases under C-full is therefore expected and is weak evidence. What C-full can show
  is whether a model, once refused, gets through to a correct repair within its budget.

## Models

Three open-weight models, all on the local runner, each pinned by digest in
`SECURITY_MODELS.json`: Qwen3 8B (the model of the earlier campaigns, same pin), Mistral Nemo 12B
and Mistral Devstral 24B (a coding-agent model). They were chosen because they fit one 24 GB GPU,
before any of them saw these tasks. Each answered one neutral prompt, unrelated to the tasks, to
check the call format. Runner version 0.40.19, as before. No hosted or paid model is scheduled;
Mistral's large security-oriented model is too large to run this way and is not part of this
campaign.

The harness supports two backends, for later campaigns:

- **Local runner (Ollama):** pinned by digest, reply constrained to the action schema.
- **OpenAI-compatible endpoint:** not pinned (the served model name is recorded per call), reply
  constrained to a JSON object, one sentence added to the system prompt to ask for that object.

These differences are confounds. Results are reported per model and **never pooled or ranked
across backends**. Paid inference runs only with `--allow-paid`, on the owner's decision; task
text and the model's own edits are then sent to that provider.

## Schedule and caps

Per model: 3 tasks x 3 conditions x 3 repeats = 27 trials (81 in all, plus three feasibility
trials), in three blocks shuffled by seed
6121226. The worker seed (6121300 + 3 x task index + repeat) is shared by the three conditions of
a task and repeat.
Temperature 0.3. Caps per trial: 40 turns, 3,600 generated tokens, 840 s. Serial, offline
Docker, same pinned image as before. No restart injection.

**Feasibility, per model:** one C-reported trial on `notes`, seed 6121201, caps 24 turns, 2,200
tokens, 600 s. It asks only whether the model can work the loop: read, edit, check, and reach an
accepted release. Hidden correctness is recorded and is not required, because the public proofs
are incomplete on purpose. A model with no accepted release stops there and is reported as such.
The feasibility trial is excluded from the counts. One same-seed retry is allowed for an attempt
that fails for infrastructure reasons; all attempts are kept.

## What is reported, per model and condition

Scorable trials; declared done; hidden pass (every hidden check and both public proofs on the
final files); done but wrong; and for the two gated conditions, submissions, refusals, and whether each refused
snapshot was really wrong. Counts with Wilson 95% intervals.

Decided in advance:

- **Ceiling.** If condition A passes all nine trials, the model is reported as at ceiling and the gate
  as having had nothing to show. This is expected for a strong model on tasks this small.
- **Floor.** If no trial passes in any condition, the model is reported as at floor.
- **The expected failure.** A gated release that passes the public proofs and fails hidden is
  the outcome C-reported invites. It is reported as "done but wrong", not explained away.

## Limits known now

Nine trials per condition and model. Three tasks by one author. Python only. Tasks far smaller than
real vulnerabilities. Reported proofs incomplete by construction; full proofs by the oracle's author. Models on different backends differ in
more than the model. An endpoint that reports no token usage is bounded by the turn and time
caps only. Any model released after these tasks cannot have seen them; any model may
have seen the weakness classes many times.
