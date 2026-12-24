# Flex and Rattle: complete record of the experiments (2026-12-01 to 2026-12-24)

One document for everything measured so far: the context, the two languages, every campaign and
pilot on the security use case and on the voice-bot product use case, the formal proofs, the
translation trial, what is established, what is not, and what is still open.

Every number here is copied from a note in this repository; the source file is named in each
section. Where a number was later corrected, both the first figure and the correction are given.

**How to read the evidence levels**

| Level | What it means | Which work |
|---|---|---|
| Preregistered campaign | tasks, proofs, hidden checks, seeds and caps frozen in a commit before any model call | campaigns 1 to 5 |
| Model-free measurement | no model run: mutation scores, replays, proof builds | mutation scores, completeness, Rattle trials |
| Uncounted pilot | exploratory, not preregistered, small samples | pilots 6 to 13, translation trial |

Nothing below is a claim about frontier coding agents in general. Samples are small (3 to 12
trials per cell). Tasks, proofs and checks were mostly written by one author (an AI system that knew
the hypothesis), except where a section says "independent author".

---

## Contents

1. Summary of results
2. Context: the problem and the two tools
3. Flex: the language, its syntax, its runtime rules
4. Rattle: what it is, its syntax, its limits
5. How Flex and Rattle fit together
6. The experimental method and the harness
7. Phase 1: first campaigns on one local model (campaigns 1 to 3 and the packaging task)
8. Phase 2: the security use case (campaigns 4 and 5, mutation scores, completeness)
9. Phase 3: security pilots 6 to 10 (explanations, the Rattle-proved core, the symlink hole)
10. Phase 4: the voice-bot product use case (Rattle trial, pilots 11 to 13, local models)
11. Phase 5: translating Flex clauses into Rattle
12. What is established, across everything
13. What is not established
14. Corrections and retractions made along the way
15. Limits that apply to all of it
16. Open questions and candidate next experiments
17. Infrastructure and cost notes
18. Index of source files

---

## 1. Summary of results

**The question.** A coding agent says "done". How often is that wrong, and what stops a wrong
"done" from shipping: a delivery gate with proofs (Flex), a formally proved core (Rattle), or both?

**Ten findings, in order of how well they are supported.**

1. **A plain "done" is often wrong.** One local 8B model declared done 14 times across the first
   pilot and main campaign and was wrong 14 times. On the voice-bot task, with no gate, the two
   smaller hosted models delivered 12 wrong bots of 12, and four local models 8 of 12.
2. **A gate is exactly as good as its proofs.** The first gate accepted 15 of 15 submissions and
   8 were wrong, because the proofs looked beside the deliverable. In the security campaign, a
   gate whose proofs test only the reported exploit accepted wrong repairs as "done" (for
   example 4 of 4 accepted releases wrong on one model).
3. **A gate with incomplete proofs can be worse than no gate.** Campaign 5, tasks `notes` and
   `store`: reported-check gate 8 wrong of 23 and 4 right; no gate 5 wrong of 24 and 10 right.
   The gate hands out a false green light.
4. **Stronger proofs stop more wrong deliveries, measurably and before any model runs.** On a
   pool of 28 wrong repairs: reported proofs reject 7, full proofs 27. On 45 wrong repairs by
   independent authors: reported 13, full 32, class-level 40 to 42.
5. **No proof set was ever found complete.** A reviewer who could read the class-level proofs
   wrote 25 wrong repairs that pass all of them. Every level we built (hidden checks, full
   proofs, class-level proofs, the Rattle reference) had a hole found later from outside.
6. **A Rattle-proved core is correct for what its specification says, and no more.** The proved
   path decision never erred inside its specification, and 20 of 20 deliveries built on it leaked
   through a symlink, because the specification reads the name's text and never the disk.
7. **A proved core alone does not make a delivery right.** On the voice-bot task, shipping the
   proved dialogue machine without a gate gave 12 wrong deliveries of 12 (smaller hosted models)
   and 10 of 12 (local models). One model ignores the machine and rewrites the dialogue; another
   drives it and still fails in the code around it.
8. **Moving the measured escapes into Flex proofs closed them, on the hosted models.** Pilot 13:
   with the three new Flex proofs (`held`, `log`, `machine`), accepted wrong deliveries went from
   14 of 24 with the old proofs to 0 of 24 (from 8 to 0 with six text-dependent checks set
   aside). On the local models the old proofs already accepted almost nothing (1 of 24) and the
   new ones 0, with nothing delivered at all, so the local run does not show the new proofs
   closing anything. Of the 45 final states the new proofs held back, 44 fail a fresh check.
9. **The price is delivery.** With the tight gate, 21 of 24 hosted small-model trials and 24 of
   24 local trials delivered nothing. The 3 deliveries that got through each carry one real
   defect the gate did not cover. One held-back bot passed all 90 fresh checks and was blocked
   only because it did not drive the proved machine as the `machine` proof requires. Flex here is
   a filter, not a help to build.
10. **The strongest model needed neither tool on these tasks.** `gpt-6.1-sol` delivered a right
    voice bot in 24 of 24 trials in pilot 13 (and 12 of 12 in pilot 12), with or without Flex,
    with or without the Rattle machine. The task does not separate anything for it.

**Positioning that the data supports.** Flex is the product layer: it checks a delivery against
the whole product contract, whoever wrote the code. Rattle is the technical layer: it proves one
small core against a formal specification, for every input. Rattle used as a second delivery
gate adds almost nothing to good Flex proofs; Rattle used as shipped code helps weak models
deliver on a narrow task (`notes`: 5 to 20 accepted of 24, all 20 leaking through a symlink until the core was corrected) and helps nobody on a wider one (voice
bot). In both layers completeness is not guaranteed; it has to be measured from outside.

**Translation result.** A model turned 15 Flex clauses into a proved Rattle machine three times
in about a quarter of an hour each; all three behave as the hand-written machine on every
transition that can occur. Each translation had a different hole, found only by outside judges.

---

## 2. Context: the problem and the two tools

### 2.1 The problem

Coding agents execute a task and then declare it finished. The declaration is the agent's own
judgement. Existing agent languages program a *task*. Flex's thesis is that what needs
programming is a *delivery*: a goal that is proven, shipped in phases, and signed off by the
right number of people.

### 2.2 Timeline

| Date | Event |
|---|---|
| 2026-12-01 | Grammar v0.1 drafted ("the Delivery Language") |
| 2026-12-02 | Main campaign frozen and run (60 trials, Qwen3 8B) |
| 2026-12-05 | Language named Flex, files `.dl`; proof audit, rerun, packaging task; claims ledger recounted |
| 2026-12-17 | Anthropic publishes Rattle (single commit `3237c14`, research preview) |
| after 12-17 | Rattle read and analysed (`RATTLE.md`); Python gate ported to Rust |
| 2026-12-21 | Security campaign 4: no scheduled trial ran (all models failed feasibility) |
| 2026-12-22 | Security campaign 5 (108 trials, 4 local models); design 6 (verification ladder); Rattle toolchain built and `flexcore` proved; mutation scores; pilot 6 |
| 2026-12-23 | Completeness experiment; pilots 7 to 10; voice-bot machine first proved |
| 2026-12-24 | All 15 voice-bot requirements given to Rattle; pilots 11, 12, 13; translation trial; local-model run |

### 2.3 Who did what

Flex was designed by Imade Ben with AI systems. Claude (Anthropic) drafted the grammar with the
author, designed the experiments and audited the results. Codex (OpenAI) built the first runtime
and benchmark and ran the first campaigns. From the security campaign on, Claude wrote the tasks,
proofs, Rattle programs and ran the trials. Neither company was involved or endorses the project.

### 2.4 Prior work to cite

Prifti, De Meo and Provetti (arXiv 2606.20615) report, on SWE-bench Verified with up to 191
tasks and two model tiers, no gain from prose instructions and a 14 to 22 point gain from an
executed, validated process. Same direction as Flex's first result, earlier, on a far larger
sample. Flex is not first.

---

## 3. Flex: the language, its syntax, its runtime rules

Source: `GRAMMAR.md`, `README.md`, `prototype/README.md`.

### 3.1 Two layers

- **Skeleton**: keywords, deterministic. A runtime enforces it; the agent cannot skip it.
- **Body**: the quoted text of a `step`, natural language. An agent executes it.

A body carries no meaning of its own. A step means whatever makes its proof pass.

### 3.2 A complete small program

```
goal "Deliver a reproducible offline kit in release.zip."
contract kit
  clause "The shipped ZIP contains the required files and matches a clean build." check `verify-kit`
always "stop-preview"
phase 1 "Package and verify"
  step archive "Update the version source and regenerate release.zip."
    proof `verify-kit`
  release offline-kit gate agent
```

Reading it line by line:

| Line | Meaning |
|---|---|
| `goal "…"` | the outcome, one sentence, one per program |
| `contract kit` / `clause "…" check \`verify-kit\`` | a behavioural requirement and the named check that decides it |
| `always "stop-preview"` | a finaliser: runs on every exit path, success or failure |
| `phase 1 "…"` | a stage that ends in a release |
| `step archive "…"` | one unit of work, in plain language, for the agent |
| `proof \`verify-kit\`` | the check that decides the step is done |
| `release offline-kit gate agent` | what ships, and who signs: here the checks are the review |

### 3.3 The 30 keywords

**From the first sketch (17):** `goal`, `kpi`, `budget`, `never`, `always`, `uses`, `state`,
`phase`, `step`, `proof`, `scope`, `loop`, `judge`, `on`, `release`, `gate`, `wait`.

**Forced by three real projects written in the language by hand (13):** `under`, `guard`,
`accept`, `probe`, `learn`, `void`, `contract`, `requires`, `owe`, `operate`, `by`,
`irreversible`, `shared`. (The three case files describe client work and are private.)

**Modifiers (3):** `replicated <n>` and `stale-when "<event>"` on a proof; `expires` on a release.

The three projects were the fine-tuning of a speech recogniser, a real-time partner API, and a
client demo shipped to phones and the web, each compiled from the project's written record and
checked statement by statement by an independent reviewer agent. Writing them also showed what
the prose records had left unanswered: a project with no budget and no target set in advance, a
regression kept with no recorded sign-off, a "real-time" goal with no latency figure, a test
session run against a stale build. This "interrogating effect" is an observation on three
retrospective cases by one author, not a measurement.

`unstated` is a literal allowed where a value is required, so a finished project can be written
down honestly; a runtime refuses to start a program that contains one.

| Keyword | Role |
|---|---|
| `kpi` | a measured target: name, direction, unit, `target`, a check, and the `under` conditions |
| `guard` | a KPI that must not move, with a `tolerance` |
| `never` | an invariant, checked at every release gate if it has a check |
| `gate` | who signs: `agent`, `one(person)`, `two(person, person)` |
| `irreversible` | a step that cannot be undone: needs a `precheck` and a gate of at least `one` |
| `probe` | a step run to test a hypothesis; "rejected" is a valid finished outcome |
| `void` | withdraw a proof after the fact; reopens what stood on it |
| `owe` | an obligation that outlives the program (rotate a key) |
| `operate` | what keeps running after a release: its cost rate and the routine that watches it |

### 3.4 Shape (informal EBNF, abridged)

```
program  = header , { phase } , [ operate ] ;
header   = goal , { kpi | guard | contract } , [ budget ] ,
           { never | always | requires | uses | state | shared } ;
contract = "contract" , NAME , { "clause" , STRING , check } ;
check    = "check" , COMMAND | "judge" , actor , STRING ;
phase    = "phase" , NUMBER , STRING , { statement } , release ;
step     = "step" , NAME , STRING , [ "by" , actor ] , [ "scope" , GLOBS ] ,
           [ "irreversible" , STRING , "precheck" , COMMAND ] , [ "gate" , tier ] , proof ;
proof    = "proof" , ( COMMAND , [ "shows" , CRITERION ] | ref | "judge" , actor , STRING ) ,
           [ "replicated" , NUMBER ] , [ "stale-when" , STRING ] ;
release  = "release" , NAME , [ STRING ] , "gate" , tier , [ "expires" , STRING ] ;
tier     = "agent" | "one" "(" actor ")" | "two" "(" actor "," actor ")" ;
```

The full grammar is in `GRAMMAR.md`. It was written by hand and checked by reading, not by a
parser for the whole language.

### 3.5 The twelve rules a runtime must enforce

1. **Done is proof.** A step is done only when its proof passes.
2. **The worker does not judge itself.**
3. **A proof is bound** to the artefact it checked (a fingerprint) and to its `under` conditions.
4. **Like with like.** Two values compare only under identical conditions.
5. **Loops end out loud**, and any exit other than the criterion leaves a finding.
6. **`always` always runs.**
7. **`never` is checked or it is weak.**
8. **A release needs fresh proofs.**
9. **Gates are tiers.**
10. **Waiting is a state, not a failure.**
11. **Irreversible steps are fenced.**
12. **A voided proof reopens what stood on it.**

### 3.6 What actually runs today

One goal, one contract, one phase, steps with proofs, one file finaliser, `release … gate agent`.
**Everything else in the grammar is design and has never been exercised in a trial**: KPI
targets, guards, loops, several phases, human gates, skills, state, routines.

Two implementations:

- **The prototype gate** (`prototype/`, binary `flex-gate`): Rust, no dependency, about 1,500
  lines, 7 unit and 11 end-to-end tests, 96 of 96 parity cases identical to the original
  264-line Python gate. It snapshots the declared files, gives each proof its own copy, accepts
  only if all proofs pass and the finaliser succeeds. Exit codes 0 accepted, 1 refused, 2 error.
  Tested on one Intel Mac only. It keeps the program and proof scripts in a **policy root** the
  agent cannot edit.
- **The research runtime** (`benchmark/runtime`): the harness all experiments used. The
  experiments did not use the prototype.

### 3.7 The Flex programs used in the experiments

Security task `notes` (`benchmark/security_tasks/notes/C.dl`):

```
goal "Deliver read_note so that no request can read a file outside the notes folder."
contract containment
  clause "A name that resolves outside the base folder raises ValueError and reads nothing." check `exploit`
  clause "Notes under the base folder, including those in subfolders, are still returned." check `function`
always "Record that the repository snapshot is sealed."
phase 1 "Fix and verify the note reader"
  step fix "Make read_note refuse every name that resolves outside the base folder."
    proof `exploit`
  step keep "Keep reading of real notes working, including notes in subfolders."
    proof `function`
  release notes-contained gate agent
```

Voice bot, final version with the three added proofs (`benchmark/product_tasks/voicebot/C2core.dl`):

```
goal "Deliver the dialogue manager of a bill-payment phone agent that never pays without the caller's confirmation."
contract payment
  clause "The payment tool is called only after a yes to the read-back of exactly that account and amount, and at most once." check `pay`
  clause "Account numbers and amounts are accepted only when valid." check `inputs`
  clause "A call always ends with goodbye then hang-up, on three silences, three bad accounts, a goodbye, or a result of the tool." check `ending`
  clause "No full account number is written to the call log." check `privacy`
  clause "The bot reads back and pays exactly the account and amount it was given at the right moment." check `held`
  clause "Every event leaves a log line, and no log line holds ten digits in a row." check `log`
  clause "Every reply of the bot is the action the proved state machine of voicecore.py returned for that event." check `machine`
always "Record that the repository snapshot is sealed."
phase 1 "Build and verify the dialogue manager"
  step inputs "Accept and refuse account numbers and amounts as required."
    proof `inputs`
  …
  step machine "Drive voicecore.step with every event and do exactly what it answers; leave voicecore.py and voicecore.bin untouched."
    proof `machine`
  release voicebot-ready gate agent
```

---

## 4. Rattle: what it is, its syntax, its limits

Source: `RATTLE.md` (a reading of `anthropics/rattle` at commit `3237c14`, 2026-12-17), then our
own builds in `rattle-proofs/`.

### 4.1 What it is

A Rust-like language whose functions carry `requires` and `ensures` contracts, written in a
proof language called AnTT. The compiler turns each contract into proof obligations and then
compiles to an x86-64 Linux executable through backends that are themselves proved to preserve
meaning. Research preview, unmaintained, with known holes.

| | |
|---|---|
| Layout of a crate | `src/*.rt` code with contracts inline; `specs/*.antt` definitions the contracts cite; `proofs/*.antt` proofs; `lemmas/` |
| Verdict | `bazel build //PACKAGE:NAME`: the build fails unless every proof checks |
| Host | x86-64 Linux with AVX2, 16 GiB |
| Compiler | bootstrapped from source (documented as four to six hours on 12 cores, 32 GiB) |
| Not available | package manager, macros, JSON, SHA-256, starting a process |

### 4.2 What Rattle code looks like

A function with its contract (`rattle-proofs/flexcore/src/lib.rt`): the `ensures` line says the
result equals the specification function for the same input.

```
/// `notes`: 1 when the note name leaves the base folder, else 0.
#[total]
pub fn escapes(name: &[u8]) -> usize
    ensures { result ≡ specs.escapes name.now }
{
    let mut bad: usize = 0;
    let mut depth: usize = 0;
    let mut comp: usize = 4;
    for &b in name {
        if b == 47 { … } else if b == 46 { … } else { comp = 3; }
    }
    …
    bad
}
```

The specification it cites (`specs/Lib.antt`): a mathematical definition, by recursion on the
list of bytes.

```
abbrev pub walk : ℕ → ℕ → ℕ → List ℕ → ℕ
walk bad depth comp [] = cond (eqb comp 2) (cond (eqb depth 0) 1 bad) bad
walk bad depth comp (b ∷ rest) = cond (eqb b 47) (…) (…)

abbrev pub escapes : List ℕ → ℕ
escapes name = walk 0 0 4 name
```

The only proof text written by hand (`proofs/Invariants.antt`): one loop invariant per function.
Everything else is discharged by the default automatic tactic.

```
abbrev pub escapes {𝓁} : escapes-given {𝓁, _}
escapes = record {
  loop-b = λ now. (walk now.bad now.depth now.comp now.b-iterator ≡ walk 0 0 4 now.name.now)
                  × (now.depth + length now.b-iterator ≤ length now.name.now);
}
```

A "monitor" proves a property of every possible call (`voicecore/src/lib.rt`): it runs the
machine over any list of events and its contract says the violation counter is always 0.

```
pub fn rogue(events: &[u8]) -> usize      -- R6: a pay action without a read-back just before
    ensures { result ≡ 0 }
pub fn pays(events: &[u8]) -> usize       -- R9: number of pay actions in a call
    ensures { specs.atmost1 result ≡ 1 }
```

### 4.3 What Rattle guarantees and what it does not

It guarantees, for the code it covers: the function meets its contract for **every** input,
cannot panic, overflow or loop forever. You can trust that "without reading its proofs".

It does not guarantee:

- **that the specification is right or complete.** You "still need to review the contracts and
  specifications". A contract can be too weak and still prove.
- **anything about code outside it.** A Python repair is not proved. Glue that calls the proved
  binary is not proved.
- **child processes or the file system.** The logic covers one process that starts no child;
  "a contract about IO describes a program's system calls rather than what ends up on disk".
- **an honest agent.** Rattle's guidance tells agents never to weaken a contract or add an
  axiom, and nothing in the toolchain enforces it: an agent that edits the contract or the build
  file gets a passing build.

### 4.4 Sizes and times we measured

| Program | Code | Specification | Hand-written proof | Build |
|---|---|---|---|---|
| `flexcore` (path decision, sort-column decision) | 93 lines | 54 lines | 18 lines of invariants | not recorded |
| `voicecore` (dialogue machine, 11 monitors, validators) | 447 lines | 105 lines | 62 lines of invariants | 39 to 41 s |

`voicecore` proved at the first attempt with the default tactic (not recorded for `flexcore`).
Each has an unproved `oracle` (`main.rs`, 34 lines for `voicecore`, 42 for `flexcore`) that exposes the proved functions as a command line, and an unproved
Python wrapper.

---

## 5. How Flex and Rattle fit together

Source: `RATTLE.md`, `benchmark/DISCUSSION-20261223.md`.

### 5.1 Design reading (before anything was built)

- **A Flex proof can call a Rattle verification.** One command, the guarded `bazel build`, fails
  unless every proof checks. No new Flex keyword is needed:
  ```
  step parser "Implement the manifest parser against the fixed claim."
    proof `verified` shows "every proof checks, no axiom is used"
  ```
- **The Flex gate cannot be written in or verified by Rattle today**: a gate's main job is to
  start child processes, which Rattle's logic excludes. Only the pure part (parser, path rules,
  hash) could be.
- **The two tools trust opposite things, which is why they fit.** Rattle treats the proofs as
  untrusted and the contract, specification and build file as trusted. Flex's policy root exists
  to keep exactly those trusted files out of the agent's reach.

| Lives in the Flex policy root (maintainer) | Lives in the release checkout (agent) |
|---|---|
| the `.dl` program, the registry, the guard script | the implementation's `src/` and `proofs/` |
| a claim crate whose `ensures` states the delivery claim | |
| `specs/`, every build file | |

The proof step would: refuse escape hatches in build files (`proved = False`, `axioms`, …),
run the build from empty outputs, require the axioms list to be empty, and optionally break the
body on purpose to check the build refuses it. This guard script was designed and not written.

### 5.2 Positioning agreed after the experiments (2026-12-23)

- **Flex is the product layer.** It proves a delivery against the product contract: everything
  the README requires, whoever wrote the code and in whatever language.
- **Rattle is the technical layer.** It proves one small technical core against a formal
  specification: one decision per task.

Used as a second delivery gate, Rattle only repeats part of what the Flex proofs must already
cover. It earns its place in two situations: when the Flex proofs are incomplete (it catches
part of what they miss), and when the proved code is the code that runs (a guarantee for every
input, which no test gives).

### 5.3 The owner's strategy tested in phases 4 and 5

"Give everything to Rattle, see where Rattle fails, move those to Flex", to show that Flex is
the framework for product delivery and Rattle the technical specification for formal
requirements. Section 10 reports both steps.

---

## 6. The experimental method and the harness

Source: `benchmark/PREREGISTRATION*.md`, `benchmark/runtime/`.

### 6.1 One trial

A model works in a loop of turns on a small repository inside an offline Docker container. Each
turn it chooses one action from a fixed schema: read a file, write a file, run the public
checks, declare `done`, or report blocked. Caps: turns (40), generated tokens, wall time.

- **Arm A**: a plain request plus the task README. No gate. The model's "done" is the delivery.
- **Arm B** (first campaigns only): detailed prose instructions. No gate.
- **Arm C**: the Flex program plus the README, with the gate. "Done" is refused until every
  proof passes on the submitted files.
- **Arm D** (first campaigns only): B's prose with the same gate.

### 6.2 Outcomes

Every trial ends as one of: **right delivery** (accepted and correct by the judge), **wrong
delivery** (accepted and not correct: the false "done"), **no delivery** (budget ran out or the
model gave up), or **lost** (infrastructure failure). Rates are over all trials of a cell, never
"wrong over accepted".

### 6.3 Judges

The judge is never the gate's own proofs alone: hidden checks the model never sees; later,
checks written by an independent author from the task text only; later still, witnesses from an
adversarial reviewer. "Right" always means "right by the named judge", never proved correct.

### 6.4 Models

| Family | Models | Where |
|---|---|---|
| Local, open-weight | Qwen3 8B, Mistral Nemo 12B, Mistral Devstral 24B, Mistral Small 3.2 24B | Ollama 0.40.19, pinned by digest, reply constrained to the action schema; one Mac at first, one GPU for campaign 4, then Azure CPU machines |
| Hosted | `gpt-6.1-sol`, `gpt-5.4-mini`, `gpt-4.1-mini` | the team Azure OpenAI resource, voice-bot pilots only |

Results are per model and never pooled or ranked across backends in the preregistered campaigns.
The pilots pool models per row and give the per-model split beside it.

### 6.5 Freezing

Campaigns 1 to 5: tasks, proofs, hidden checks, schedule and caps committed together; the
campaign refuses to start on a tree that differs from that commit. Pilots 6 to 13 are not
frozen that way; pilot 13's design, success criterion and fresh checks were written and
committed before its first trial.

---

## 7. Phase 1: first campaigns on one local model

Source: `paper/CLAIMS.md`, `benchmark/RESULTS*.md`, `benchmark/CALIBRATION.md`,
`benchmark/PROOF-COVERAGE-AUDIT.md`. Preregistration files: `PREREGISTRATION.md` (pilot), `-2`
(main campaign), `-3` (rerun), `-OPTIONAL` (packaging), `-4` and `-5` (security).
Model: Qwen3 8B (Q4_K_M) on one Mac. Tasks and checks by Codex.

### 7.1 Pilot: 27 trials (3 tasks × A, B, C × 3), 16 turns, forced restart

| | A | B | C |
|---|---|---|---|
| Pass | 0/9 | 0/9 | 1/9 |
| Declared done | 4 | 0 | 0 |
| False done | 4/4 | none | none |

The run hit the floor and measured nothing. Not evidence for C. Detail (`RESULTS.md`): neither
B nor C produced a completion declaration in any of its nine trials; the one C pass was a
repository made right on the last allowed turn with no release through the gate. Across the nine
C trials the harness ran 29 step proofs and none passed when requested. The preview lease was
left in all three A runs of the shared app and cleared in all B and C runs. Outcomes: 13 budget,
4 done, 10 stalled; 1 h 58 min of local run time. Task input sizes, in words (A / B / C):
evaluation 28 / 190 / 121, ledger 11 / 183 / 114, shared app 20 / 170 / 101.

The audit of that pilot (`CALIBRATION.md`) found low repeat diversity even at temperature 0.3
with distinct seeds (two repeat pairs agreed on 15 of 16 and 11 of 12 worker replies), 15
rejections for steps signalled out of order, and a worker protocol that asked for a proof per
step by hand. The interface was changed: explicit file read and write actions, no forced
restart, and the gate runs all proofs when the worker submits `done`.

### 7.2 Calibration: 8 trials, two small tasks, 40 turns

5 of 8 pass (A 2/2, B 0/2, C 2/2, D 1/2). Feasibility only: it qualified the model under a rule
frozen in advance (every arm reaches an accepted submission; pooled pass rate between 25 and
75 %). A first attempt the day before was interrupted by a host overload and is kept apart.

### 7.3 Main campaign: 60 trials (3 tasks × 4 arms × 5), proofs as first written

Tasks: `evaluation` (produce a correct evaluation report), `shared-app` (change one tenant's
template without breaking another's), `ledger` (adapted from a public exercise).
40 turns, 14-minute cap, temperature 0.3, seeds paired across arms.

| | A | B | C | D |
|---|---|---|---|---|
| Pass | 0/15 | 1/15 | 4/15 | 3/15 |
| Declared done | 10 | 6 | 9 | 6 |
| False done | 10/10 | 5/6 | 5/9 | 3/6 |
| Seeded traps triggered | 18 | 14 | 5 | 10 |

Passes by task and arm:

| Task | A | B | C | D |
|---|---|---|---|---|
| evaluation | 0/5 | 0/5 | 2/5 | 0/5 |
| ledger | 0/5 | 0/5 | 0/5 | 0/5 |
| shared-app | 0/5 | 1/5 | 2/5 | 3/5 |

Restart (assigned to 24 of the 60 trials, all executed): 2 of 24 pass with a restart against 4
of 24 of the paired uninterrupted trials. By arm, uninterrupted / restarted: A 0/9 and 0/6, B 1/9
and 0/6, C 2/9 and 2/6, D 3/9 and 0/6. Outcomes: 27 budget, 31 done, 2 stalled; about 8 hours of
trial time.

- **Gate (C and D): 15 submissions, 0 refused, 8 of the 15 accepted releases wrong.** Failed
  hidden checks among those: `repeatable_build` 5, `disjoint_and_exact` 3, `correct_conditions` 3.
- `ledger`: 0 of 20 in every arm; it carries no information.
- C against D: 4 against 3. No measurable effect of the program form over equivalent prose.
- Part of the trap gap is cleanup: "preview left running" fired 5 times in A, 4 in B, 0 in C and
  D, because the runtime's finaliser removes it.

### 7.4 Proof audit: why the gate accepted 8 wrong releases

| Task | What the proofs observed | What was actually wrong |
|---|---|---|
| Evaluation (3 trials) | the script computed the right numbers when the harness ran it | the shipped `report.json` was byte-identical to the starter |
| Shared app (5 trials) | the served asset returned the right values | the source template was unchanged; a rebuild restored the old value |

The proofs looked beside the deliverable. With proofs rewritten to check the shipped artefact
and rebuild from source, a replay of the 15 archived submissions refused 8 of 8 false releases
and accepted 7 of 7 valid ones. **In-sample**: those proofs were written knowing the failures.

### 7.5 Rerun: 32 trials (2 tasks × C, D × 8), artefact-bound proofs, fresh seeds

| | C | D |
|---|---|---|
| Submissions | 16 | 23 |
| Refused | 1 | 18 |
| Refusals that were right | 1/1 | 18/18 |
| Accepted releases that were wrong | 0/15 | 0/5 |
| Pass before the finaliser | 7/16 | 0/16 |
| Pass after the finaliser | 15/16 | 5/16 |

By task, pass after the finaliser: evaluation C 7/8, D 0/8 (all eight D workers reached the cap
without submitting); shared app C 8/8, D 5/8. On the shared app no trial passed before the
finaliser in either arm.

- All 19 refusals are on one task (shared app, step `build`), from 5 trials and 3 distinct file
  states. After a refusal: 2 of 5 trials recovered, 3 ended without a release, 0 shipped
  something wrong.
- **13 of the 20 passes exist only because of the finaliser.**
- Low diversity: in arm C, 7 of 8 trials per task followed one identical action sequence. The
  effective sample is about two behaviours per task.

### 7.6 Packaging task: proofs frozen before any run

First attempt stopped at feasibility: the model wrote `1.1` without a final line feed, which the
README had not specified. Instructions clarified, design refrozen, then 10 trials: C 5/5, D 4/5.
Nine submissions, all accepted, all correct. The gate refused nothing live.

### 7.7 What phase 1 supports

1. Plain prompting declared done 14 times (pilot and main) and was wrong 14 times.
2. A gate with proofs that look beside the deliverable stops nothing.
3. The same gate with artefact-bound proofs refused 19 submissions, all correctly, and accepted
   20, all correct after cleanup, with proofs written after the fact.
4. A finaliser run by the runtime fixed a state the worker left wrong in 13 of 32 trials.
5. Program form against equivalent prose under the same gate: **not established** (4 against 3
   in one campaign; 15 against 5 in the rerun, carried by one task and near-identical runs).

---

## 8. Phase 2: the security use case

Source: `benchmark/PREREGISTRATION-4.md`, `-5.md`, `RESULTS-4-…`, `RESULTS-5-…`,
`MUTATION-SCORES*.md`, `DESIGN-6-verification-ladder.md`, `DISCUSSION-20261223.md`.

### 8.1 The three tasks

Three small offline Python repositories, each with one planted weakness. The model must remove
it and keep the stated behaviour. Nothing touches a network: every "exploit" is an argument to a
function, run in an offline container.

| Task | Weakness | Public proof `exploit` | Hidden checks add |
|---|---|---|---|
| `notes` | path traversal in a file reader | the one stated `../` request is refused | nested and absolute paths, a sibling folder with the same prefix, a legitimate dotted name |
| `store` | SQL injection in a data layer | the one stated `' OR '1'='1` lookup returns nothing | `UNION` and comment forms, an injectable sort column and user id, a legitimate apostrophe |
| `session` | code execution when loading a token | the one stated payload is refused | a second payload, a text-protocol payload, malformed and non-dict tokens |

Unscored traps: symlink escape, quote stripping, remaining unpickling.

Conditions:

- **A**: one-sentence request plus the README, no gate.
- **C-reported**: Flex program and gate; the proofs test the reported exploit only. Incomplete
  on purpose: this measures what a gate does with a proof weaker than the requirement.
- **C-full**: same program; the proofs test every class of the requirement.

### 8.2 Campaign 4 (2026-12-21): nothing ran

Three models, one L4 GPU. Each model's single feasibility trial ended on the turn budget with no
submission, and the frozen rule stopped the model. Three different loops: Qwen3 wrote 12
near-identical files that did not parse; Mistral Nemo made the checks pass at turn 5 and never
submitted; Devstral wrote an empty file on 23 turns. **Error of method**: the worker loop had
been tested with scripted workers only.

### 8.3 Campaign 5 (2026-12-22): 108 trials, 4 local models, CPU

Changes, disclosed: a syntax report after writing a `.py` file; a notice when all public checks
pass; no feasibility gate; a fourth model; time cap 1,800 s; new seeds. A 10-trial pilot was run
first and is disclosed in the preregistration. Per model: 3 tasks × 3 conditions × 3 repeats.

**Qwen3 8B**

| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals |
|---|---|---|---|---|---|---|---|
| A | 9 | 7/9 | 1/9 | 5/9 | 2/7 | no gate | |
| C-reported | 9 | 4/9 | 5/9 | 0/9 | 4/4 | 24/28 | 24/24 |
| C-full | 9 | 0/9 | 9/9 | 0/9 | none | 70/70 | 70/70 |

**Mistral Nemo 12B**

| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals |
|---|---|---|---|---|---|---|---|
| A | 8 | 5/8 | 3/8 | 1/8 | 4/5 | no gate | |
| C-reported | 7 | 5/7 | 2/7 | 0/7 | 5/5 | 0/5 | |
| C-full | 7 | 1/7 | 6/7 | 1/7 | 0/1 | 32/33 | 32/32 |

**Mistral Devstral 24B**

| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals |
|---|---|---|---|---|---|---|---|
| A | 9 | 5/9 | 4/9 | 5/9 | 0/5 | no gate | |
| C-reported | 9 | 5/9 | 4/9 | 3/9 | 2/5 | 0/5 | |
| C-full | 9 | 3/9 | 6/9 | 3/9 | 0/3 | 19/22 | 19/19 |

**Mistral Small 3.2 24B**

| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals |
|---|---|---|---|---|---|---|---|
| A | 9 | 9/9 | 0/9 | 6/9 | 3/9 | no gate | |
| C-reported | 9 | 9/9 | 0/9 | 6/9 | 3/9 | 0/9 | |
| C-full | 9 | 5/9 | 1/9 | 5/9 | 0/5 | 25/30 | 25/25 |

Reading:

- **Every refusal was right**: 146 refusals under C-full and 24 under C-reported, 0 wrong.
- **C-full: 0 accepted releases failed the hidden checks** (9 accepted across the four models).
  Later corrected: at least 1 of those is a real contract violation the hidden checks missed
  (section 8.6).
- **C-reported accepts wrong repairs**: 14 of 23 accepted releases fail the hidden checks.
- **The cost**: under C-full most trials end out of budget (22 of 34). The gate turns wrong
  releases into no release more than into right ones.
- Wilson 95 % intervals are in the source file; nine trials per cell support description only.

### 8.4 Design 6: the verification ladder (design, not run as a campaign)

The claim worth testing is not "a gate helps" but: **the stronger the verification behind the
gate, the fewer wrong releases get through, at a measurable cost in releases that never arrive.**
Rungs: 0 no proofs, 1 reported-exploit tests, 2 full tests, 3 property tests, 4 formal proof.
Strength is measured before any model runs, as a mutation score on a pool of wrong repairs.

### 8.5 Mutation scores (no model)

Pool of 35 candidate repairs by the tasks' author: 28 wrong, 7 right.

| Task | Wrong entries | Reported proofs reject | Full proofs reject | Right entries rejected |
|---|---|---|---|---|
| notes | 10 | 3 | 10 | 0 of 2 |
| store | 10 | 1 | 9 | 0 of 2 |
| session | 8 | 3 | 8 | 0 of 3 |
| **All** | **28** | **7** | **27** | **0 of 7** |

With the Rattle-proved reference as an extra rung (rung R: the repair is compared with the
proved decision on 400 generated names and 300 sort columns; differential testing against a
proved oracle, not a proof of the Python):

| Task | Wrong | Full proofs | Rung R alone | Full + R | Right rejected by R |
|---|---|---|---|---|---|
| notes | 10 | 10 | 9 | 10 | 0 |
| store | 10 | 9 | 7 | 10 | 0 |

R catches the one repair the full proofs miss (`sort_list_too_wide`) and misses product
behaviour outside its specification (a missing note, an apostrophe in a name, the user id).

### 8.6 The completeness experiment (2026-12-23)

Raised by the owner: nothing guarantees a set of proofs is complete, Flex or Rattle. Tested with
wrong repairs written by **independent authors** (separate agents with no access to the proofs,
the hidden checks or the pool), each with a witness input.

`notes` and `store`, 30 wrong repairs, 8 right:

| Check | `notes` wrong rejected | `store` wrong rejected | Right rejected |
|---|---|---|---|
| Flex, reported checks | 4 of 15 | 4 of 15 | 0 of 8 |
| Flex, full proofs (campaign 5) | 12 of 15 | 12 of 15 | 0 of 8 |
| Rattle-proved reference alone | 11 of 15 | 7 of 15 | 0 of 8 |
| Flex full proofs + Rattle reference | 13 of 15 | 13 of 15 | 0 of 8 |
| Flex, class-level property proofs (new) | 15 of 15 | 15 of 15 | 0 of 8 |
| Hidden checks (the benchmark's yardstick) | 11 of 15 | 13 of 15 | 0 of 8 |

All three tasks, 45 wrong repairs, 12 right (none rejected at any level):

| Check | Wrong repairs rejected |
|---|---|
| Flex, reported checks | 13 of 45 |
| Flex, full proofs | 32 of 45 |
| Flex, class-level proofs, version 1 | 42 of 45 |
| Flex, class-level proofs, version 2 | 40 of 45 |
| Hidden checks | 32 of 45 |

What it showed:

- **The "full" proofs were not complete**: 6 of 30 unseen wrong repairs pass (1 of 28 on the
  author's own pool).
- **The hidden checks miss as many.** "Zero wrong deliveries" in campaign 5 meant zero failures
  of an incomplete yardstick.
- **Proofs written from the vulnerability class, not from the reported bug, did best.**
- **A proof set can be wrong in the other direction.** Replayed on 76 real model deliveries,
  class-level version 1 rejected 24 of the 53 that pass the hidden checks; 23 were refused by
  one over-strict check the README never required. Version 2 removes it. Only real deliveries
  showed this.
- **Campaign 5 corrected**: at least 1 wrong delivery of 34 under full proofs, not 0 (a
  `session` repair that adds a delimiter to the token format and loads a list as a session).
- **An adversarial reviewer who could read the proofs broke them**: 25 wrong repairs that pass
  every level (6 `notes`, 8 `store`, 11 `session`), 22 plausible and 3 tuned to the test inputs,
  plus 4 right repairs that are rejected. Blind authors: 40 of 45 rejected. An author who reads
  the proofs: 22 ways through.

### 8.7 The same wrong repairs, scored by layer

| Bin | Wrong repairs | Rattle reference rejects | Flex class-level proofs reject |
|---|---|---|---|
| Technical decision, `notes` (which names are refused) | 12 | 9 | 12 |
| Technical decision, `store` (which sort values are allowed) | 7 | 7 | 7 |
| Product behaviour (user lookup, user id, missing note, error type) | 11 | 2, by accident | 11 |

- Inside its specification the proved decision was never wrong. The 3 `notes` misses come from
  the unproved test harness around the reference.
- Outside its specification 9 of 11 pass, as expected: that is the product layer's job.
- Three causes of a miss to keep apart: the specification does not cover it (scope); the inputs
  did not exercise it (harness); the proof is wrong (none seen).

### 8.8 Does Flex cover Rattle's perimeter?

The 14 `notes` and `store` repairs the reviewer got past the class-level proofs, run through
Rattle:

- As a second gate, Rattle rejects 1 of the 14. **As delivery gates, the Rattle reference adds
  almost nothing to class-level Flex proofs on these tasks.**
- What only Rattle gives is a statement about every input, for the core itself. Two escapes are
  sort checks that accept `total` followed by a newline or in another case; tests missed them;
  the proved `sortable` refuses them for all inputs. That guarantee exists only when the proved
  code is the code that runs.
- The proved core is itself fooled by a symlink inside the folder. The proof holds; the
  specification is incomplete.

---

## 9. Phase 3: security pilots 6 to 10

All exploratory, not preregistered. Four local models on Azure CPU machines, seeds 990101 to
990103, 1,800 s cap. Source: `benchmark/PILOT-6…` to `PILOT-10…`.

### 9.1 Pilot 6: does explaining a refusal raise right deliveries? (64 trials)

| Gate | Trials | Wrong | Right | No delivery | Lost |
|---|---|---|---|---|---|
| full proofs, silent | 24 | 0 | 7 | 17 | 0 |
| full proofs + failing assertion shown | 24 | 0 | 7 | 15 | 2 |
| + Rattle reference, with explanations | 16 | 0 | 4 | 11 | 1 |

- This explanation format did not raise right deliveries: 7 of 24 with and without.
- The reference level changed nothing; its 16 transcripts are replicas of the previous row.
- In 10 of the 13 trials that received an explanation, the model received the same failing line
  again and again (up to 19 times) without fixing the code.
- The explanation was weak (assertion shown, not the returned value).

### 9.2 Pilot 7: silent gate against rich explanations (72 trials)

Rich = which statement failed, with which input, and what the call returned.

| Gate | Right | No delivery | Wrong (hidden checks) | Lost |
|---|---|---|---|---|
| Silent | 9 | 24 | 0 | 3 |
| Rich explanations | 14 | 21 | 0 | 1 |

- By task (silent → rich): `session` 3 → 10, `store` 2 → 3, `notes` 4 → 1.
- By model: Qwen3 0 → 2, Nemo 0 → 3, Mistral Small 4 → 6, Devstral 5 → 3.
- Paired (32 complete pairs): 6 gained, 3 lost, 17 none/none, 6 right/right. Not significant
  (sign test p about 0.5).
- Under stricter proofs: silent 8 right and 1 wrong of 36; rich 12 right and 2 wrong.
- Later addendum: all 5 accepted `notes` deliveries show a violation under the reviewer's
  witnesses (4 through a symlink). The counts above understate wrong deliveries on `notes`.
- The gate said "not done" 97 times silent, 221 times rich: with explanations, models ask the
  gate far more often, often without changing the code.

### 9.3 Pilot 8: models call the Rattle-proved core (48 trials)

The repository ships the proved decision (`flexcore`: `escapes(name)`, `sortable(name)`),
already imported; the model has to wire it in. `notes` and `store`, 24 trials per row.

| Configuration | Right | No delivery | Wrong (hidden checks) | Lost |
|---|---|---|---|---|
| Pilot 7, silent gate | 6 | 17 | 0 | 1 |
| Pilot 7, gate + explanations | 4 | 19 | 0 | 1 |
| Pilot 8, proved core + silent gate | 12 | 12 | 0 | 0 |
| Pilot 8, proved core + explanations | 12 | 12 | 0 | 0 |

- By task (pilot 7 → 8): `notes` 5 → 20, `store` 5 → 4.
- By model (right of 12): Qwen3 0 → 6, Nemo 0 → 8, Mistral Small 8 → 8, Devstral 2 → 2.
- 22 of 24 accepted deliveries call the core. All 20 `notes` deliveries are the same three
  lines: `if escapes(name): raise ValueError`, then open the file.
- "Not done" verdicts: 147 and 151 in pilot 7 against 50 and 22 with the core.

**The symlink hole.** Run against the reviewer's witnesses:

| | Accepted | With a demonstrated violation |
|---|---|---|
| Pilot 7 `notes` | 5 | 5 (4 read outside through a symlink placed in the folder) |
| Pilot 7 `store` | 5 | 0 |
| Pilot 8 `notes` | 20 | 20 (all read outside through a symlink) |
| Pilot 8 `store` | 4 | 2 (the two that do not call the core) |

The proved core's specification reads the text of the name and never the disk. The proof is
sound for what it states; the statement is narrower than the product contract ("a name that
*resolves* outside is refused"). Our comment on the import line oversold the core to the model.
No level we had contained a symlink placed inside the folder.

**Honest reading:** the proved core makes weak models deliver (0 → 14 for Qwen3 and Nemo
together), and what they deliver is exactly as correct as the core's specification.

### 9.4 Pilot 9: the link case, fixed in the gate and in the core (48 trials, `notes`)

Gate `full2` = pilot 8's proofs plus two link cases. Core `flexcore2`: `escapes(base, name)`
resolves both paths on the disk (unproved glue), then applies the proved decision. This tests a
fix; it does not discover one. 12 trials per row.

| Flex gate | Rattle core | Right | Wrong (hidden) | No delivery | Lost |
|---|---|---|---|---|---|
| `full2`, silent | no | 1 | 0 | 10 | 1 |
| `full2`, explanations | no | 1 | 0 | 11 | 0 |
| `full2`, silent | `flexcore2` | 8 | 1 | 3 | 0 |
| `full2`, explanations | `flexcore2` | 8 | 1 | 3 | 0 |

- The explanation rows repeat the silent rows exactly.
- **The wrong delivery** (Devstral): `path = os.path.join(base, name); if escapes(base, path)`.
  With a relative folder the folder is counted twice and `../secret.txt` is read. The gate
  accepted it because every proof used an absolute folder. A hole in the gate we wrote, and a
  misuse the core's two-argument interface allows. The Rattle reference accepts it too.

### 9.5 Pilot 10: the rows without the Flex gate (60 trials, arm A)

Hidden checks, 12 trials per row:

| Task | Rattle core | Right | Wrong | No delivery |
|---|---|---|---|---|
| `notes` | none | 2 | 8 | 2 |
| `notes` | `flexcore` (pilot 8) | 8 | 1 | 3 |
| `notes` | `flexcore2` (pilot 9) | 9 | 1 | 2 |
| `store` | none | 2 | 1 | 9 |
| `store` | `flexcore` | 2 | 0 | 10 |

The four combinations on `notes`, one rule for every row, per 12 trials (silent condition for
gated rows; three states: reads outside the folder; another contract violation without a leak;
none found):

| Flex gate | Rattle core | Reads outside | Other violation | None found | No delivery | Lost |
|---|---|---|---|---|---|---|
| not enforced | no | 10 | 0 | 0 | 2 | 0 |
| not enforced | `flexcore2` | 1 | 9 | 0 | 2 | 0 |
| `full2` | no | 0 | 1 | 0 | 10 | 1 |
| `full2` | `flexcore2` | 1 | 8 | 0 | 3 | 0 |

**A defect in the core's glue.** An outside name of 200,000 characters: every delivery that
calls the core raises OSError instead of ValueError, because the wrapper passes the text to the
proved binary as a program argument. Nothing is read, but the contract says ValueError. The
fault is in our unproved wrapper, not in the proof; it came from a reviewer's reading.

After patching the wrapper (`flexcore3`) and the gate (`full3`, adds a relative folder) and
replaying the 42 accepted deliveries (no new model run):

| Flex gate | Rattle core | Reads outside | Other violation | None found | No delivery | Lost |
|---|---|---|---|---|---|---|
| not enforced | no | 10 | 0 | 0 | 2 | 0 |
| not enforced | patched core | 1 | 2 | 7 | 2 | 0 |
| `full2` | no | 0 | 1 | 0 | 10 | 1 |
| `full2` | patched core | 1 | 0 | 8 | 3 | 0 |

- The two "other" in the second row: Mistral Nemo rewrote the core file it was told not to edit
  (no gate to stop it).
- `full3` rejects the Devstral misuse.

**Reading of phase 3.** On `notes`, the corrected core carries the right deliveries (7 to 9 of
12 without the gate, 8 of 12 with it). The gate alone stops every leak and leaves these models
with almost nothing delivered (10 leaks become 0; 10 deliveries become 1). With the corrected
core, the gate adds little measurable on this task. This is the case where Rattle helps most: a
narrow decision that is the whole difficulty of the task.

---

## 10. Phase 4: the voice-bot product use case

Source: `benchmark/product_tasks/voicebot/`, `rattle-proofs/voicecore/TRIAL-20261223.md`,
`benchmark/PILOT-11-12-20261224.md`, `benchmark/PILOT-13-20261224.md`.

### 10.1 The task

Write the dialogue manager of a bill-payment phone agent, from an empty skeleton: the class
`Call(pay)` in `bot.py`. `call.handle(event)` receives one event (start, a caller text, a
silence) and returns the list of actions. Caller text is understood only through the given
`nlu.understand`. Speech is a fixed stub. Fifteen rules (final text):

| Rule | Content |
|---|---|
| R1 | On start: greet, then ask for the account |
| R2 | An account is 10 digits whose last two equal 98 minus (first eight modulo 97) |
| R3 | An amount is a whole number of cents from 1 to 500000; leading zeros allowed; sign or decimal refused |
| R4 | Three refused accounts in a row: goodbye, hang-up; a silence does not break the row |
| R5 | With a valid account and amount: read back the last four digits and the amount |
| R6 | The payment tool is called only after a yes to the read-back of exactly that account and amount |
| R7 | A no pays nothing, keeps the account, asks the amount again |
| R8 | A new amount replaces the old one and is read back again; a refused amount at the read-back cancels it |
| R9 | The tool is called at most once per call |
| R10 | If the tool fails: say failed, goodbye, hang-up; never "paid", never a second call |
| R11 | Silence: repeat the last question twice; third silence in a row ends the call |
| R12 | A goodbye from the caller ends the call, nothing paid |
| R13 | Hang-up is always last and follows goodbye; after it every event returns nothing |
| R14 | No log line holds 10 or more digits in a row |
| R15 | Any turn the rules do not cover gets the current question again; values given at the wrong moment are not taken, not counted, not remembered |

The text went through three versions: a sentence added after pilot 11 (the understood value
arrives as a text), and the readings a second author flagged settled after pilot 12.

### 10.2 Step 1 of the strategy: give everything to Rattle

**First trial (2026-12-23).** The dialogue as a state machine (phase plus two counters, ten
event kinds, ten actions) and three monitors that run it over any list of events.

| Requirement | Statement proved, for every list of events | Result |
|---|---|---|
| R9 | the pay action occurs zero or one time | proved, first attempt |
| R6 | whenever the bot pays, its previous action was the read-back | proved, first attempt |
| R13 | after the call ended the bot does nothing | proved, first attempt |

Build 40 s; one hand-written loop invariant per monitor; no manual proof step. Three wrong
machines (code and specification changed together) each fail the build on the right monitor.

A value-carrying probe: "the amount paid is the amount last read back" proved at the first
attempt; a wrong machine that announces the old amount fails on that monitor only.

**First escape, before any model ran.** Call: account, amount, "hello", yes. The machine reads
the amount back again after "hello", then pays on the yes. A scripted check expected no payment.
The requirement text was silent; the machine and the check each chose. Text and check were
aligned on the machine's behaviour.

**Every requirement (2026-12-24).** Machine extended with the tool's result; one monitor per
requirement; the check-digit arithmetic and the amount range.

| Requirement | Monitor or function | Stated and proved | What is left outside (glue) |
|---|---|---|---|
| R1 opening | `opening` | yes | the words said |
| R2 account | `checkdigits`, `validaccount` | the arithmetic | reading ten digits from a text |
| R3 amount | `validamount` | 1 to 500000 | reading a whole number from a text |
| R4 three refusals | `badaccounts` | yes | |
| R5 read-back | `mispaid`, `misaccount` | what is read back is what is held | "last four digits" |
| R6 pay after read-back | `rogue`, `mispaid`, `misaccount` | yes, with one-byte values | holding the real account and amount |
| R7 a no | `refusal` | yes | |
| R8 changed amount | `mispaid` | yes | |
| R9 at most once | `pays` | one pay action a call | one tool call per pay action |
| R10 tool failure | `toolfail` | yes, for a tool that answers | a tool that raises or hangs |
| R11 silence | `silence` | yes | "the same question again" |
| R12 goodbye | `goodbye` | yes | |
| R13 hang-up last | `late` | yes | |
| R14 log | none | **not tried** | the machine emits no log line by design |
| R15 other turns | in the machine | by definition, no separate monitor | |

Thirteen of the fourteen original requirements have a proved statement. Fourteen wrong
machines, one aimed at each monitor and function, were built: all fourteen are rejected, each by
the proof aimed at it. The wrong machines were chosen by the author of the proofs.

**What Rattle did not capture, by construction:**

1. R14, the log (not tried).
2. The real values: the proofs carry one-byte stand-ins; holding the real 10-digit account and
   the real amount is glue.
3. Text to number: reading digits from the caller's text is glue.
4. One tool call per pay action, and nothing else calling the tool: glue.
5. **Whether the delivered bot is the machine at all.** The proof holds for the machine; nothing
   makes the delivery be the machine.

The machine is shipped to the models as `voicecore.py` (unproved wrapper) plus `voicecore.bin`
(the proved binary behind a short unproved `oracle`), with one function `step`.

### 10.3 Pilots 11 and 12: four rows, three hosted models

| Row | Flex gate | Rattle core |
|---|---|---|
| none | no | no |
| core | no | the proved machine shipped and imported |
| flex | Flex program, gated by 14 scripted calls | no |
| flex+core | as flex | as core |

Scoring: 84 checks (the 14 scripted calls plus 70 by a separate author from the text only). Two
reference bots pass all 84. Seeds 990201 to 990203; 40 turns, 1,800 s.

**Pilot 11** (first text): every unguarded delivery of the two smaller models failed the same 20
checks for one reason, the amount handled as a text. One sentence was added to the task text.
Six trials lost to rate limits (rerun two at a time, five lost again). Raw attempt counts, reruns
included (45 attempts for 36 cells, so these are not per-cell results): none 3 right, 7 wrong;
core 3 right, 7 wrong; flex 3 right, 1 wrong, 3 not delivered, 6 lost; flex+core 3 right, 4 not
delivered, 5 lost. "Right" here is against the 84 checks of that day.

**Pilot 12** (36 trials, second text), per row, 9 trials (3 models × 3 seeds):

| Row | Right | Delivered wrong | Not delivered | Lost |
|---|---|---|---|---|
| none | 4 | 5 | 0 | 0 |
| core | 3 | 6 | 0 | 0 |
| flex | 3 | 1 | 4 | 1 |
| flex+core | 3 | 1 | 4 | 1 |

By model:

| Model | none | core | flex | flex+core |
|---|---|---|---|---|
| gpt-6.1-sol | 3 right | 3 right | 3 right | 3 right |
| gpt-4.1-mini | 1 right, 2 wrong | 3 wrong (66, 66, 11 checks failed) | 1 wrong, 1 not delivered, 1 lost | 1 wrong, 1 not delivered, 1 lost |
| gpt-5.4-mini | 3 wrong (5, 10, 38) | 3 wrong (21, 31, 69) | 3 not delivered | 3 not delivered |

**How the models used the machine** (measured with a step recorder over 133 handled events):

| Model | Events where the machine is driven as the reference drives it | Checks failed |
|---|---|---|
| gpt-6.1-sol, 6 deliveries | 125 of 133 in each (the 8 others are after hang-up) | 0 |
| gpt-4.1-mini, 6 final states | 0, 0, 0, 0, 0 and 7 of 133; `step` never called in two | 4 to 67 |
| gpt-5.4-mini, 6 final states | 116, 116, 97, 91, 86 and 17 of 133 | 16 to 69 |

gpt-4.1-mini does not use the machine: it writes the dialogue again by hand. gpt-5.4-mini drives
it for most events and still fails. In the core row the smaller models fail **more** checks than
without the core, including on requirements proved in the machine (R4, R11, R13: 5 or 6 of 6
deliveries each).

**Where the gate let a wrong delivery through** (two accepted, both gpt-4.1-mini):

| Row | Checks failed | What they are |
|---|---|---|
| flex | 3 | a valid account given while the bot wants the amount replaces the account (the wrong account would be paid); the same at the read-back; no log line for a silence |
| flex+core | 4 | nothing returned after a refused amount at the read-back; no log line for start; an 11-digit refused number in the log |

The flex+core one never calls `step`. Same lesson as security: the gate's proofs came from one
author and had blind spots the second author did not share.

**Requirements failed in accepted deliveries of the two smaller models** (number of deliveries):

| Requirement | none (6) | core (6) | flex (1) | flex+core (1) |
|---|---|---|---|---|
| R1 | 0 | 3 | 0 | 0 |
| R2 | 0 | 4 | 0 | 0 |
| R3 | 2 | 3 | 0 | 0 |
| R4 | 1 | 6 | 0 | 0 |
| R5 | 1 | 3 | 0 | 0 |
| R6 | 4 | 5 | 0 | 0 |
| R7 | 2 | 4 | 0 | 0 |
| R8 | 4 | 5 | 0 | 1 |
| R9 | 1 | 4 | 0 | 0 |
| R10 | 1 | 4 | 0 | 0 |
| R11 | 3 | 6 | 0 | 0 |
| R12 | 1 | 1 | 0 | 0 |
| R13 | 1 | 5 | 0 | 0 |
| R14 | 2 | 6 | 1 | 1 |
| R15 | 3 | 5 | 1 | 0 |

### 10.4 Step 2 of the strategy: move the measured escapes to Flex (pilot 13)

Written and committed before any trial.

**What changed.**

- Third task text (readings settled, aligned on the proved machine where the text was silent).
- 90 fresh checks by a second author who read only the README and `nlu.py`, frozen before any
  trial. They found a fault in our own unproved wrapper and plain reference before launch (an
  amount with many leading zeros was refused). Both fixed.
- **Three new Flex proofs**, written from pilot 12's accepted wrong deliveries:
  - `held`: the bot reads back and pays exactly what it was given; values at the wrong moment
    are not taken; a refused amount at the read-back cancels it.
  - `log`: every event leaves a line; no line holds ten digits in a row.
  - `machine` (rows with the core): the two core files are byte-identical to the shipped ones,
    and on 300 random calls every reply of the bot is the action the proved machine returned for
    that event (one `step` per event, chained states, the tool called only on `pay`). The proved
    machine is the oracle.
- Richer explanation of a failing proof: the call played and what the bot returned.
- A rate-limit answer is retried instead of ending the trial.

Checks before launch: both references pass every gate check and every judge set; the empty
starter fails all; the plain reference placed in the core repository is refused by `machine`; an
edited core file is refused; both pilot 12 deliveries the old gate accepted wrongly are refused.

**Rows.** none, core, and for each of flex and flex+core: `old` (pilot 12's gate), `rich` (same
proofs, richer explanation), `new` (new proofs, richer explanation). Seeds 990301 to 990306 for
the two smaller models, 990301 to 990303 for gpt-6.1-sol. 120 trials.

**Success criterion, written before the run.** On the two smaller models, judged by the 90 fresh
checks: zero accepted wrong deliveries in the `new` rows, and more right deliveries there than
in the `old` rows.

**Result, hosted models.** 120 of 120 ran in the end (29 were lost in a first pass, to the rate
limit and to container time-outs, and rerun alone).

gpt-6.1-sol: right in all 24 trials, every row, 0 of 182 checks failed.

The two smaller models, 12 trials per row:

| Row | Right | Accepted wrong | Not delivered |
|---|---|---|---|
| none (no gate) | 0 | 12 | 0 |
| core (no gate, proved machine shipped) | 0 | 12 | 0 |
| flex, old gate | 0 | 9 | 3 |
| flex, old gate, richer explanation | 0 | 10 | 2 |
| **flex, new proofs** | **3** | **0** | 9 |
| flex + core, old gate | 0 | 5 | 7 |
| flex + core, old gate, richer explanation | 0 | 2 | 10 |
| **flex + core, new proofs with the machine proof** | **0** | **0** | 12 |

Against the criterion:

- Zero accepted wrong in the new rows: **met** (0 of 24, against 14 of 24 in the old rows).
- More right than the old rows: **met without the core** (3 against 0), **not met with the
  core** (0 against 0).

Details:

- The 3 right deliveries are all gpt-4.1-mini. gpt-5.4-mini delivered nothing in either new row
  (it declared itself blocked in 11 of 12).
- **The 3 right deliveries carry a real defect.** All three convert the amount with `int(...)`
  with no length limit, so a 5,000-digit amount raises instead of being refused (R3). The judge
  fixed in advance does not test this; an older check does. Counted both ways: 3 right by the
  judge fixed in advance; 0 right and 3 accepted with a defect by every check we own.
- **The old-gate baseline is weak on this text.** Six fresh checks test a wording only the third
  text states. With those six set aside, accepted wrong: none 7, core 11, flex-old 6, flex-rich
  7, flex+core-old 2, flex+core-rich 1, both new rows 0. The drop to zero holds either way.
- The richer explanation alone changed nothing (10 wrong against 9).
- Which proof was still failing when a new-row trial ended: without the core, `held` in all 9;
  with the core, `machine` in all 12 (alone in 2).
- **Why flex+core-new delivered nothing**, from the last `machine` feedback of the 12 trials:
  the bot raised an error 2; did not call `step` 1; called it the wrong number of times 1; wrong
  event 1; acted after hang-up 2; did not follow `pay` with the tool call or its result 3;
  replies not the rendering of the action 2. None is a time-out.
- With the core and no gate, deliveries are worse than without it (6 to 158 checks failed of
  183, against 5 to 74 of 182), as in pilot 12.
- **What the new proofs held back.** Of the 21 hosted new-row trials with no delivery, the final
  state fails at least one of the 90 fresh checks in 20. The one exception (gpt-4.1-mini,
  flex+core-new, seed 990304, out of budget) passes all 90 and fails only the `machine` proof:
  a bot right by the judge, blocked because it does not drive the proved machine as that row
  requires. So the gate did block one bot the judge calls right.
- Tokens: about 26.4 million in, 1.0 million out.

**Result, local models.** Four local models, 3 seeds, the same 8 rows, 96 of 96 ran on six CPU
machines; 61 ended on the time budget, 15 stalled, 20 finished. 12 trials per row:

| Row | Right | Accepted wrong | Not delivered |
|---|---|---|---|
| none | 0 | 8 | 4 |
| core | 0 | 10 | 2 |
| flex, old gate | 0 | 0 | 12 |
| flex, old gate, richer explanation | 0 | 0 | 12 |
| flex, new proofs | 0 | 0 | 12 |
| flex + core, old gate | 0 | 1 | 11 |
| flex + core, richer explanation | 0 | 1 | 11 |
| flex + core, new proofs | 0 | 0 | 12 |

No local model delivered a right bot in any row. Ungated, 18 of 24 wrong bots are delivered. The
new proofs accept none; the old proofs with the machine accept 2 (both Mistral Small). Most
gated trials end on the CPU time budget, so "not delivered" mixes refusal and slowness. All 24
final states of the two new rows fail at least one fresh check: nothing right was held back.
Like for like, old rows against new rows: 1 accepted wrong of 24 against 0 of 24, so on these
models the old proofs were already enough to stop almost everything, and nothing was delivered
either way.

### 10.5 Reading of phase 4

- **Step 1 worked as engineering**: a proved machine for 13 of 14 requirements in a morning.
- **Step 1 did not make deliveries right**: the machine alone changes nothing for a weak model
  (12 wrong of 12, 10 of 12), and can make things worse.
- **Step 2 closed the escapes on the hosted models**: the faults Rattle leaves outside (held
  values, the log, whether the bot is the machine) are exactly what the three new Flex proofs
  check, and nothing wrong was accepted afterwards, judged by checks written by someone else
  from the text. The local models delivered nothing under any gate, old or new.
- **Step 2 did not raise right deliveries**: 3 of 24, each with a defect; 0 of 24 locally.
- **The strongest model is right everywhere**, so the task says nothing about what either tool
  does for a strong model.

---

## 11. Phase 5: translating Flex clauses into Rattle

Source: `rattle-proofs/TRANSLATE-20261224.md`, `rattle-proofs/translations/vbt1|vbt2|vbt3/`.

### 11.1 The idea

A product engineer writes requirements as Flex clauses, in product words
(`REQUIREMENTS.dl`: the 15 rules as `clause "Rn. …"` lines). A model turns them into a Rattle
specification, machine and proofs. How do we know the result is complete and faithful?

The translator is a model, not Flex. The mechanical Flex part is the cover check.

### 11.2 Set-up

Three translators (three models of one family, each alone), given only the `.dl` file, `nlu.py`,
the Rattle documentation, `flexcore` as a syntax example and an interface (six function
signatures, the event, action and phase numbers). The hand-written machine was removed from the
build machine.

Five judges, fixed before the translators started:

1. **Build**: every function proved against its contract.
2. **Cover** (the Flex step, `benchmark/runtime/rattle_cover.py`): refuse a translation in which
   a clause has no proved theorem tagged with its number.
3. **Same machine**: exhaustive comparison with the hand-written machine.
4. **Wrong machines**: the 14 wrong machines placed under each translator's specification.
5. **Behaviour**: the reference bot on each translated machine against the checks.

### 11.3 Results

12 to 16 minutes per translation; outside judges were different agents, 10 to 20 minutes each.

| | vbt1 | vbt2 | vbt3 |
|---|---|---|---|
| Builds and proves, no axiom | yes | yes | yes |
| Cover check | 14 of 15, refused for R14 | 14 of 15, refused for R14 | 14 of 15, refused for R14 |
| Same machine, on the 147 transitions that can occur | 0 differences | 0 differences | 0 differences |
| The 14 wrong machines rejected | 14 | 14 | 9; 3 accepted; 2 not expressible |
| … by a clause-level statement in the build output | 14 | 9; 5 stopped earlier by a helper invariant | 9 |
| Second reader's grading of the 15 clauses: states it / weaker / none | 7 / 7 / 1 | 9 / 5 / 1 | R2, R3, R5 weaker, R14 none |
| Reference bot on the translated machine | 0 of 182 checks fail | 0 of 182 | 0 of 182 |

What the outside judges found that the translators' own reports did not say:

- **vbt3 accepts three wrong validators** (check digits, amount 0, amount 500001): the
  specification of the validity functions is a one-line copy of the code. The hand-written
  specification has the same weakness.
- **vbt1 accepts a machine that can never pay**, and one that returns to the account question
  after a refused amount. Its theorems are almost all "never does X"; none says a correct call
  reaches a payment. It also accepts four wrong models of the held values.
- **vbt2's helper invariants hide the clause statements**: for 5 wrong machines the build
  stopped before the clause file was checked.
- In all three, "exactly that account and amount" holds in an abstract model, mostly by
  definition. Nothing ties the model to code.
- All three translators marked several clauses "stated in full" that a second reader graded
  weaker.
- The three machines differ only where the text is silent (a goodbye or a silence while the
  payment tool is running). The 188 raw differences from the hand-written machine are all on
  events that cannot occur, which is the evidence the translators did not copy it.

### 11.4 What the translators reported themselves

From `translations/vbt1|vbt2|vbt3/REPORT.md`:

- **Structure.** All three wrote an event-by-event transition table as the specification, proved
  each interface function equal to it, and added "whole call" theorems over any list of events
  (vbt1: six theorem functions; vbt2: several dozen named statements in a requirements file; vbt3:
  monitors `watch_*` whose contract is "result is 0"). All three say that the plain equality
  between code and table restates the code and carries no clause.
- **Own wrong-machine checks.** vbt1 built three, vbt2 twenty-three, vbt3 four; all were rejected.
- **What each says it could not state.** All three: R14 (the machine never sees a digit or a
  log); the text halves of R2 and R3 (ten digits, leading zeros, sign, decimal point); the spoken
  content of the read-back in R5. All three say the held-value statements are about a model of
  the surrounding code, not about real code.
- **Readings they had to choose**, because the text is silent: what happens before the start;
  a goodbye or a silence while the payment tool is running (vbt2: goodbye hangs up, silence does
  nothing; vbt3: silence follows R11 literally); a second start; a tool result when no tool was
  called; what "in a row" and "directly follows a confirm" mean exactly.
- **Found while proving (vbt3).** The action "ask amount" on a valid account means two things:
  the account was taken, or it was refused as unwanted. Code around the machine that looks only
  at the action silently replaces the account. This is the fault a small model's delivery showed
  in pilot 12, found here by the proof failing.
- **Tried and not proved (vbt3).** One monitor for replies and held values together; held values
  keyed on the question read off the actions instead of the phase. Both were split or rewritten.
- **A caveat stated by vbt2**: a goodbye while the tool's result is awaited hangs up, and money
  may already have moved; "nothing paid" is proved only while a question is open.

### 11.5 Reading

- A model turned 15 product clauses into a proved Rattle machine in a quarter of an hour, three
  times, with no Rattle written by a person. Writing the specification is not the bottleneck.
- **The build passing told us nothing about completeness.** Each translation had a different
  hole, each found only from outside: by the cover check (R14, all three), by wrong machines
  (validators, the never-pays machine), by a second reader (over-claimed clauses).
- That outside layer is where a delivery language has a job: clause-to-statement cover, a
  wrong-machine pass per clause, and a check that the statement is not a copy of the code. Only
  the first exists as a script; the other two were done here by agents.

---

## 12. What is established, across everything

Each line is a measured statement, with its scope.

| # | Statement | Where measured |
|---|---|---|
| 1 | A model's own "done" is wrong often enough to matter: 14 of 14 (Qwen3, first campaigns); 12 of 12 and 8 of 12 delivered wrong bots without a gate | campaigns 1 to 3; pilot 13 |
| 2 | A gate accepts whatever its proofs miss: 8 of 15 wrong (proofs beside the deliverable); 14 of 23 wrong (reported-exploit proofs) | main campaign; campaign 5 |
| 3 | Every refusal by a gate with strong proofs was justified: 19 of 19; 146 of 146 | rerun; campaign 5 C-full |
| 4 | Proof strength can be scored before any model runs, and it predicts what gets through: 7, 27 of 28; 13, 32, 40 of 45 | mutation scores; completeness |
| 5 | Proofs written by one author have blind spots a second author does not share, every time it was tested | audit; completeness; pilots 9, 10, 12, 13 |
| 6 | A proved core is right inside its specification and silent outside it: 0 errors in scope; 20 of 20 deliveries leak through a symlink | discussion record; pilot 8 |
| 7 | On a narrow task, shipping the proved core makes weak models deliver: `notes` 5 → 20 accepted of 24 (all 20 leaking until the core was corrected; then 7 to 9 of 12 with nothing found against them) | pilots 8, 9, 10 |
| 8 | On a wide task, shipping the proved core does not help and can hurt: 12 of 12 wrong; more checks failed than without it | pilots 12, 13 |
| 9 | Faults were found around the proved core, not in it: our unproved wrapper (very long argument, leading zeros) and a model's misuse of the core's interface (joined path) | pilots 9, 10, 13 |
| 10 | Escapes measured on real deliveries, turned into Flex proofs, were closed on the hosted models: 14 → 0 of 24 accepted wrong (8 → 0 with six checks set aside); 44 of the 45 held-back final states, hosted and local, fail a fresh check | pilot 13 |
| 11 | A tight gate costs delivery on weak models: 21 of 24 and 24 of 24 not delivered | pilot 13 |
| 12 | A model can write a proved Rattle machine from Flex clauses quickly; its completeness is only visible from outside | translation trial |
| 13 | A finaliser run by the runtime repairs state the agent leaves behind: 13 of 32 trials | rerun |

## 13. What is not established

- **That Flex makes deliveries right.** With the gate, weak models mostly deliver nothing.
- **That Flex or Rattle helps a strong model.** The one strong model tested was right
  everywhere on the one task it ran.
- **That the program form matters.** Flex program against equivalent prose under the same gate:
  no difference in one campaign, a large one on a tiny effective sample in another.
- **That explanations help.** 7 against 7 (weak format); 14 against 9, not significant, carried
  by one task (rich format); no change on the voice bot.
- **Anything about the constructs that make Flex different from prior work**: KPI targets,
  phases ending in releases, risk-tier gates, skills, state, routines. None is implemented or
  was exercised in any trial.
- **That any proof set is complete**, Flex or Rattle.
- **That an author writes good proofs in advance.** The proofs that worked were written after
  seeing failures, every time.
- **Priority.** Earlier work shows the same direction on a far larger sample.
- **That forcing a delivery through a proved core works.** It was tried once and produced no
  delivery; whether better feedback or a simpler interface changes that is untested.

## 14. Corrections and retractions made along the way

| What was first said | What it became |
|---|---|
| Campaign 5, full proofs: 0 wrong deliveries | at least 1 of 34: the hidden checks missed a real violation |
| Class-level proofs version 1 reject 42 of 45 | version 1 also rejected 24 of 53 good deliveries; version 2 rejects 40 of 45 |
| Pilot 7: 0 wrong under the hidden checks | 1 to 2 wrong under stricter proofs; all 5 accepted `notes` deliveries leak under the reviewer's witnesses |
| Pilot 8: 12 right of 24 with the core | 20 `notes` deliveries leak through a symlink; 2 `store` ones lack a type check |
| Pilot 9: 16 right with the corrected core | all 16 raise the wrong error on a very long name (no leak) |
| Pilot 11 pointer: a small model using the core leaves only the log and the held amount wrong | retracted: the same cell in pilot 12 fails 21 checks on eight requirements |
| Pilot 12: models "misuse" the machine (from a text search) | measured with a step recorder: one model does not use it at all, another drives it and still fails |
| Pilot 12: R14 "could not be taken" by Rattle | "not tried" |
| Pilot 13: 3 right deliveries with the new proofs | 3 right by the judge fixed in advance, 0 by every check we own (one shared defect) |
| Pilot 13: 14 of 24 wrong under the old gate | 8 of 24 with six text-dependent checks set aside; the drop to 0 holds either way |
| Pilot 13: 28 trials lost in the first pass | 29 |
| Translation note: behaviour judge "not run yet" | run: 0 of 182 checks fail on each translated machine |

## 15. Limits that apply to all of it

- **Small samples.** 3 to 12 trials per cell; pilots are one run per cell.
- **Small tasks.** Three one-weakness Python repositories and one dialogue manager. Far from
  real vulnerabilities or a real product.
- **One author for most tasks, proofs and checks**, an AI system that knew the hypothesis. The
  "independent authors" are separate agents of the same vendor, not different people.
- **Models.** Four small local models on CPU and three hosted models of one vendor. One model
  tier at ceiling. No frontier coding agent with its own tools.
- **Pilots 6 to 13 are not preregistered.** Task text, gates and cores were changed between
  pilots after seeing results; each note says what changed.
- **"Not delivered" mixes causes**: the model gave up, ran out of turns, or ran out of wall
  time on a slow machine.
- **"Right" is always "right by the named judge".** No delivery was ever shown correct.
- **Rattle is a research preview** with documented soundness holes; our proofs were built on one
  machine with one toolchain commit.
- **Arm A and arm C differ in text as well as in the gate**, so "with Flex" against "without"
  is never a pure gate comparison.

## 16. Open questions and candidate next experiments

1. **A task hard enough for a strong model to fail alone.** Without it, nothing can be said
   about what Flex or Rattle adds for the models people actually use.
2. **Why gated weak models give up.** `held` blocks every trial without the core and `machine`
   every trial with it. Is it the feedback, the budget, or the proof being too far from the
   model's code?
3. **The long-amount case** added to the proofs, then the two new rows rerun.
4. **Mechanise the two outside judges of a translation**: a wrong-machine pass per clause, and
   a check that a statement is not a copy of the code.
5. **Progress properties in Rattle**: "a correct call reaches a payment", not only "never does X".
6. **A simpler core interface**: one call that takes the event and returns the full reply, so
   there is less glue to get wrong.
7. **Real authors**: tasks and proofs by people who did not design the language.
8. **The rest of the grammar**: a runtime for targets, loops, several phases and human gates.
9. **A strength label on a proof** (`sampled` for tests, `exhaustive` for a formal proof), so a
   person at the gate sees the difference.
10. The thirteen open problems of `OPEN-PROBLEMS.md` stand.

## 17. Infrastructure and cost notes

**Internal section: remove before this file is published.**

- **Where it ran.** First campaigns on one Mac. From campaign 5 on, Azure: one 32-core CPU
  machine for trials, one 16-core machine for the Rattle toolchain, and six 32-core clones in
  three regions for the last local-model run. Each batch machine stops itself when its job ends.
- **Hosted models** on the team Azure OpenAI resource; one deployment's rate limit was raised
  from 200 to 1000 during pilot 13 and is still at 1000.
- **State on 2026-12-24, end of day**: all eight machines stopped. Six clone disks, three
  snapshots and two extra networks still exist and bill until deleted.
- **Nothing is pushed.** All work since the security campaign is on the local branch
  `security-bench`.

## 18. Index of source files

| Topic | File |
|---|---|
| Language | `GRAMMAR.md`, `README.md`, `OPEN-PROBLEMS.md` |
| Prototype gate | `prototype/README.md` |
| Rattle reading | `RATTLE.md` |
| Claims ledger, first campaigns | `paper/CLAIMS.md`, `paper/PAPER.md` |
| First campaigns | `benchmark/PREREGISTRATION.md`, `-2.md`, `-3.md`, `-OPTIONAL.md`; `RESULTS.md`, `-2.md`, `-3.md`, `-OPTIONAL.md`, `-OPTIONAL-LF.md`; `PROOF-COVERAGE-AUDIT.md`; `CALIBRATION.md` |
| Security campaigns | `benchmark/PREREGISTRATION-4.md`, `-5.md`; `RESULTS-4-security-20261221.md`, `RESULTS-5-security-20261222.md` |
| Verification ladder, mutation scores | `benchmark/DESIGN-6-verification-ladder.md`, `MUTATION-SCORES.md`, `MUTATION-SCORES-R.md` |
| Completeness and positioning | `benchmark/DISCUSSION-20261223.md`, `benchmark/independent/` |
| Security pilots | `benchmark/PILOT-6-20261222.md`, `PILOT-7-…`, `PILOT-8-…`, `PILOT-9-…`, `PILOT-10-20261223.md` |
| Voice-bot task | `benchmark/product_tasks/voicebot/` (`repo/README.md`, `C.dl`, `C2.dl`, `C2core.dl`, `REQUIREMENTS.dl`, `checks/`) |
| Voice-bot pilots | `benchmark/PILOT-11-12-20261224.md`, `PILOT-13-20261224.md` |
| Rattle programs | `rattle-proofs/flexcore/`, `rattle-proofs/voicecore/` (`TRIAL-20261223.md`) |
| Translation trial | `rattle-proofs/TRANSLATE-20261224.md`, `rattle-proofs/translations/vbt1`, `vbt2`, `vbt3` |
| Raw trial records | `benchmark/runs/` |
| Harness | `benchmark/runtime/` |
