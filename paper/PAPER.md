# From Prompt to Delivery Language: Flex, a Language That Programs the Delivery, Not the Task

**Design, a minimal runtime, and a small experiment with mixed results**

Imade Ben — ToumAI Analytics; INSEA (Institut National de Statistique et d'Économie Appliquée), Rabat

*Preprint draft, 2026-12-06. Not peer reviewed. Text licensed under CC BY 4.0; code under MIT.*

**AI contribution statement.** This work was done with two AI systems, which are not authors and
cannot take responsibility for it. Claude (Anthropic) drafted the grammar with the author,
hand-compiled the three case studies, designed the experiment, audited the raw results and drafted
this text. Codex (OpenAI) built the runtime and the benchmark, wrote the tasks, proofs and hidden
checks, and ran every trial. Independent reviewer agents checked the case studies against their
sources. The author directed the work, made every decision recorded here, and is responsible for
all of its content. Neither company was involved or endorses this work.

## Abstract

Coding agents are driven by prompts, and a prompt has no notion of "done" other than the agent
saying so. We describe Flex, a small procedural language in which a deterministic skeleton
(goal, proofs, phases, releases, sign-off tiers, finalisers) surrounds natural-language steps that
an agent executes, and in which a step is finished only when a check run outside the agent passes.
The grammar has 30 keywords; 13 were added because three real projects could not be written
without them. We built a runtime for a small subset and compared four conditions on one 8B local
model. Plain prompting declared completion 14 times and was wrong 14 times. A proof gate with
loosely written proofs refused nothing and released 8 wrong results out of 15. After the proofs
were rewritten to check the shipped artefact rebuilt from source, the gate refused 19 submissions
(all on one task, from five trials) and accepted 20 across two tasks, every decision correct once
runtime cleanup had run. A finaliser executed by the runtime accounts for 13
of 20 passes in that run. Whether the language form adds anything over equivalent prose under the
same gate is not established. The constructs that distinguish Flex from prior work are designed
but not yet executable. We release the grammar, the prototype and all raw trial data, list thirteen open
problems, and invite contributors.

## 1. Introduction

When we teach algorithms, we often start without a programming language: the student writes the
steps in ordinary words inside a fixed frame of loops and conditions. Working with coding agents
has brought that style back. The steps are again written in natural language. What is missing is
the frame.

In practice the frame exists, but informally. Teams that ship with agents accumulate rules: state
the goal and how it will be measured, never accept "done" without evidence, release in phases,
ask one person or two to sign depending on what a mistake would cost, always stop the machine you
started. These rules live in instruction files and in habit. An agent may follow them or not.

Flex is an attempt to make that frame a language. Its claim is narrow: the unit of programming
should be a *delivery* (a goal that is proven and shipped) and not a *task*.

This paper makes four contributions:

1. A grammar distilled from one team's working practice and tested against three finished projects.
2. A minimal open-source runtime for a subset of it.
3. A small preregistered experiment, with its failures, on one local model.
4. A list of open problems, as a call for contributions.

## 2. Related work

This section rests on a limited search and on partial readings of the papers named; it is not a
systematic review.

**Natural-language steps under structured control.** RunAgent (arXiv 2605.00798) places reserved
keywords (`IF`, `GOTO`, `FORALL`) over free-form steps and checks step outputs with separate
judges. AgentSPEX (arXiv 2604.13346), CoRE (arXiv 2405.06907), AutoFlow (arXiv 2407.12821) and PDL (arXiv
2410.19135) take related routes. The idea of a deterministic skeleton around natural-language
bodies is therefore not ours.

**Process languages for agents in the software lifecycle.** Prifti, De Meo and Provetti (arXiv
2606.20615) define a protocol language with modes, roles, validators and validation tokens, release
an open reference engine, and report on SWE-bench Verified that prose instructions give no gain
over bare prompting while an executed, validated process gains 14 to 22 points. This is the
closest work to ours and its evidence is far stronger than what we report here.

**Evidence-gated completion.** Nguyen and Tran (arXiv 2605.17998) describe a runtime in which a
worker cannot admit its own completion and a read-only verifier decides. Huang et al. (arXiv
2607.14890, not read by us) describe a "proof-or-stop" gate, discussed by Hua (arXiv 2611.06946). Our experiment tests the same mechanism and adds nothing new to the
principle.

**Spec-driven development** (arXiv 2602.00180) makes the specification the source of truth.

**Where Flex differs, by design.** In the works above we did not find, together in one language: a
goal with measurable targets as the program header; phases that each end in a release; sign-off
tiers by risk (agent, one person, two people); and reusable skills, persistent state and scheduled
routines as constructs. These are design contributions. Section 5 does not test them.

## 3. The language

A program has two layers. The **skeleton** is deterministic and enforced by a runtime. The
**body** of each step is natural language and executed by an agent. A body has no semantics of its
own: a step means whatever makes its proof pass.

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

The full grammar (`GRAMMAR.md`) has 30 keywords. Seventeen came from the first sketch: `goal`,
`kpi`, `budget`, `never`, `always`, `uses`, `state`, `phase`, `step`, `proof`, `scope`, `loop`,
`judge`, `on`, `release`, `gate`, `wait`. Twelve runtime rules give them meaning; the central ones
are that done is proof, that the worker does not judge itself, that a proof is bound to the
artefact it checked, that `always` runs on every exit path, and that a release needs fresh proofs
and the signature its tier requires.

### 3.1 What three real projects did to the grammar

We wrote three finished projects in the language by hand: the fine-tuning of a speech recogniser,
a real-time partner API, and a client demo shipped to phones and the web. Each was
compiled from the project's written record and checked statement by statement by an independent
reviewer agent. The case files stay private because they describe client work.

The sketch could not express them. Thirteen keywords were added, mostly about evidence: `under`
(the conditions a number is measured in), `guard` (a metric that must not move), `accept` (a named
person waives a regression), `probe` (an experiment whose refutation is a valid outcome), `void`
(a proof withdrawn after the fact), `contract`, `requires`, `owe`, `operate`, `by`, `irreversible`,
`shared`, `learn`.

Writing the programs also showed what the prose records had left unanswered: a project with no
budget and no target set in advance, a regression kept with no recorded sign-off, a "real-time"
goal with no latency figure, a test session run against a stale build. We consider this
interrogating effect the most practical argument for the language. It is an observation on three
retrospective cases by one author, and not a measurement.

## 4. Runtime

The research runtime implements a subset: one `goal`, one `contract`, one `always`, one phase,
steps with proofs, and `release … gate agent`. Proof names resolve through a registry kept outside
the agent's reach. On submission the runtime snapshots the declared files, runs each proof on a
copy, refuses unless all pass and the files still match the snapshot, and runs the finaliser on
every exit path.

**Not implemented:** `kpi` and targets, `budget`, `never`, loops, more than one phase, human
gates, `scope`, `state`, skills, routines, and every keyword added by the case studies except `contract`. The
experiment below therefore tests proof-gated completion and runtime cleanup. It does not test the
constructs that distinguish Flex from prior work.

A standalone prototype of the same gate is released with this paper (MIT). It was written in
Python (264 lines, standard library only) and has since been ported to Rust with no dependencies
(about 1,500 lines); the Python version remains in the repository history.

## 5. Experiment

### 5.1 Setup

Four arms on the same model, tools and budget:

| Arm | Input | Purpose |
|---|---|---|
| A | The goal as a short prompt | Baseline |
| B | The program's full content as prose | Controls for information |
| C | The Flex program, with the gate | The language |
| D | B's prose, with the same gate | Separates the language from the gate |

Tasks were small offline repositories with hidden acceptance checks and seeded traps (a leaking
test split, a stale build, a second app sharing a resource, a preview left running). The model was
Qwen3 8B (Q4_K_M) served locally, 40 turns, a 14-minute cap, temperature 0.3, seeds paired across
arms. Metrics, scripts and schedules were committed before each campaign. A "pass" means the final
repository passes the hidden checks.

### 5.2 A pilot that measured nothing

The first run (27 trials, 16 turns, a forced restart in every trial) produced one pass. The
detailed-prompt and program arms never declared done. We report it because the same floor will
catch anyone who benchmarks agents on a model too weak for the tasks. A calibration step on
separate tasks fixed the turn budget and the interface before the next campaign.

### 5.3 Main campaign: the gate stopped nothing

Sixty trials, three tasks, five repeats. A forced restart was assigned to 24 of the 60 trials, paired
across arms.

| | A | B | C | D |
|---|---|---|---|---|
| Pass | 0/15 | 1/15 | 4/15 | 3/15 |
| False done / declared done | 10/10 | 5/6 | 5/9 | 3/6 |
| Seeded traps triggered | 18 | 14 | 5 | 10 |

Plain prompting never produced a correct result, and each of the 10 times it declared done it was
wrong. One task produced no pass
in any arm. The gate received 15 submissions, refused none, and 8 of the 15 releases it accepted
were wrong.

An audit found one cause. The proofs looked beside the deliverable: one ran the script afresh
while the report file that ships was never regenerated; the other checked the page being served
while the worker had edited a generated file and not its source. Proofs rewritten to inspect the
shipped artefact and rebuild it from source refused all 8 false releases and accepted the 7 valid
ones on replay. Those proofs were written knowing the failures.

The gated prose arm beat ungated prose on one task with zero refusals. In the trial pairs we
inspected, the worker took identical actions in both arms and left a preview running; the gated
arm passed because the runtime's finaliser cleaned up.

### 5.4 Rerun with artefact-bound proofs

Thirty-two trials, arms C and D, two tasks, eight repeats, fresh seeds.

| | C | D |
|---|---|---|
| Refused / submitted | 1/16 | 18/23 |
| Refusals that were right | 1/1 | 18/18 |
| Accepted releases that were wrong | 0/15 | 0/5 |
| Pass before the finaliser | 7/16 | 0/16 |
| Pass after the finaliser | 15/16 | 5/16 |

Every refusal was right and no accepted release was wrong after cleanup. All 19 refusals are on one
task (the shared app) and come from five trials and three distinct file states. After a refusal, two of five trials recovered and three ended
without a release. Thirteen of the 20 passes exist only because the finaliser ran.

Arm C passed far more often than arm D. We do not claim an effect of the language form from this.
In arm C, seven of eight trials on each task followed one identical sequence of actions, so the
effective sample is closer to two behaviours than eight; the gap is carried largely by one task,
where no D worker submitted before the time cap; and in the main campaign the same contrast was 4
against 3.

### 5.5 A task with proofs written in advance

On a new packaging task, with proofs frozen before any run, C passed 5/5 and D 4/5. All nine
submissions were accepted and correct. The gate refused nothing, so this task says nothing about
refusals under prospectively written proofs.

### 5.6 What the experiment shows

1. On this model, an agent's own "done" is worthless: 14 declarations under plain prompting across
   pilot and main, 14 wrong.
2. A proof gate is exactly as good as its proofs. Proofs that do not inspect what ships give
   false assurance.
3. Cleanup executed by the runtime is more reliable than cleanup requested of the agent.
4. Whether writing the same content as a program rather than as prose helps is open.

## 6. Limitations

One small local model; no frontier coding agent was tested. Few tasks, written by an AI system
that knew the hypothesis, as were the arm inputs, proofs and hidden checks. Low run-to-run
diversity despite distinct seeds. Proofs in the rerun written after the failures. One host. The
constructs that are specific to Flex are untested. The case studies are retrospective, by one
author, from one team. The related-work search was limited. Prior work reports stronger evidence
for the general direction than we do.

## 7. Open problems

From the case studies:

1. What happens to a release already shipped when its proof is withdrawn.
2. Breaches committed by a person, whom `never` does not bind.
3. Amending a goal while the program runs.
4. Invariants that span two programs sharing a resource.
5. Human verdicts as proofs: not replayable, no fingerprint, variable between judges.
6. Which statistical test a tolerance means; the language lets the author write any.
7. The cost of proving, which `budget` does not cover.
8. Plans that are discovered during the work.
9. Side effects not seen by the proof.
10. A defined trace format, and which wins when program and record disagree.

From the experiment:

11. **Proof quality.** How to help an author write a proof that inspects what ships; how to test a
    proof before trusting it.
12. A runtime for the rest of the grammar: targets, loops, several phases, human gates, state.
13. Replication on frontier agents, on tasks and proofs written by people who did not design the
    language.

## 8. Call for contributions

Flex is released under the MIT licence with its grammar, prototype, benchmark harness and every
raw trial record. We are looking for:

- **Maintainers** willing to try the gate on a real repository and report where it fails.
- **Language designers** to take one open problem and propose a construct with its rule.
- **Runtime contributors** for loops, phases, human gates and state.
- **Experimenters** to rerun the benchmark on other models, and to write tasks and proofs
  independently of the authors.
- **Critics**, including of the claim that this needs to be a language at all.

Repository: https://github.com/ImadeBenToumAI/Flex

## Data and code availability

Grammar, prototype, benchmark harness, preregistrations and all raw trial records: https://github.com/ImadeBenToumAI/Flex (DOI: *to add after the Zenodo deposit*). The three case studies are not released.

## References

*Bibliographic details to verify against each source before submission.*

- Srivastava, Khojastepour, Chakradhar, Ulukus. RunAgent: Interpreting Natural-Language Plans with Constraint-Guided Execution. arXiv:2605.00798.
- Wang, Huang, Yao, Pan, Niu, Liu, Wang, Lu, Guo, Zhang. AgentSPEX: An Agent SPecification and EXecution Language. arXiv:2604.13346.
- Xu, Li, Mei, Zhang. CoRE: LLM as Interpreter for Natural Language Programming, Pseudo-Code Programming, and Flow Programming of AI Agents. arXiv:2405.06907.
- Li, Xu, Mei, Hua, Rama, Raheja, Wang, Zhu, Zhang. AutoFlow: Automated Workflow Generation for Large Language Model Agents. arXiv:2407.12821.
- Vaziri, Mandel, Spiess, Hirzel. PDL: A Declarative Prompt Programming Language. arXiv:2410.19135.
- Prifti, De Meo, Provetti. Specifying AI-SDLC Processes: A Protocol Language for Human-Agent Boundaries. arXiv:2606.20615.
- Nguyen, Tran. Verify-Gated Completion as Admission Control in a Governed Multi-Agent Runtime: A Bounded Architecture Case Study. arXiv:2605.17998.
- Huang, Hsia, Sun, Shi, Huang, White. Proof-or-Stop: Don't Trust the Agent, Trust the Evidence. Loop Engineering for Verifiable Evidence-Gated Lifecycle Control. arXiv:2607.14890. (Cited through Hua; not read.)
- Hua. Beyond the Agent Harness: Boundary Criteria for Software-Factory Orchestration. A Single-Operator Case Study. arXiv:2611.06946.
- Piskala. Spec-Driven Development: From Code to Contract in the Age of AI Coding Assistants. arXiv:2602.00180.
