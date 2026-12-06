# Flex, a delivery language for agent-built software — grammar v0.1

Status: draft, 2026-12-01. Name: Flex (decided by the owner, 2026-12-05; previously "the Delivery Language"); files use `.dl`.

The thesis: existing agent languages program a *task*. This one programs a *delivery* — a goal
that is proven, shipped in phases, and signed off by the right number of people.

Two layers, never mixed:

- **Skeleton** — everything below. Deterministic. A runtime enforces it; the agent cannot skip it.
- **Body** — the quoted text of a `step`. Natural language. An agent executes it.

A body carries no semantics of its own. A step means whatever makes its proof pass.

## 1. Keywords

**From the first sketch — 17**

| Keyword | Role |
|---|---|
| `goal` | The outcome, in one sentence. One per program. |
| `kpi` | A measured target: name, direction (`lower`/`higher`), unit, `target`, a check. |
| `budget` | Time, compute or money the program may spend. |
| `never` | Invariant. Holds at every moment. |
| `always` | Finaliser. Runs on every exit path, including failure. |
| `uses` | Skills (reusable procedures) the program calls. |
| `state` | Typed persistent memory the program reads and writes. Called `memory` in the sketch. |
| `phase` | A coherent stage. Ends in a `release`. |
| `step` | One unit of work. Quoted natural-language body. |
| `proof` | The check that decides a step, or a phase, is done. |
| `scope` | The paths a step may write. |
| `loop` | Repeat steps `until` a criterion, with a `max` and a `stop-if` rule. |
| `judge` | Who or what scores: a check, or a person with an instruction. Never the worker. |
| `on` | React to an event inside a loop: `on same-error -> advise`. |
| `release` | What ships at the end of a phase. |
| `gate` | Who signs: `agent`, `one(person)`, `two(person, person)`. |
| `wait` | Suspend on a person or an outside event. Called `blocked-on` in the sketch. |

**Forced by the three cases — 13**

The three cases are finished projects written in the language by hand. They describe client work
and are not part of this repository; the paper summarises them.

Each was added because a real project could not be written without it.

| Keyword | Role | Forced by case |
|---|---|---|
| `under` | The conditions a KPI is measured in. Two values compare only under the same `under`. | 1 |
| `guard` | A KPI that must *not move*, with a `tolerance`, optionally per `slices`. | 1 |
| `accept` | A named person waives a guard that moved, with a reason. | 1 |
| `probe` | A step run to test a hypothesis. "Rejected" is a valid, finished outcome. | 1 |
| `learn` | Write a finding into `state` or into a skill, so the next program inherits it. | 1 |
| `void` | Withdraw a proof after the fact, with a reason. | 1 |
| `contract` | A set of behavioural `clause`s, each with a check. For goals that are not a number. | 2 |
| `requires` | A precondition on the environment, with a check. The sketch had one fact "required before phase 1"; cases 1 and 2 made it general. | 1, 2 |
| `owe` | An obligation that outlives the program (rotate a key, delete a duplicate). | 2, 3 |
| `operate` | What keeps running after a release: its cost `rate` and the `routine` that watches it. | 2 |
| `by` | Who executes a step: `agent`, `human`, or a named role. | 2, 3 |
| `irreversible` | Marks a step that cannot be undone. Needs a `precheck` and a gate of at least `one`. | 3 |
| `shared` | A resource other programs depend on, with a `smoke` check `before` and `after`. | 3 |

**Modifiers, also forced — 3**

| Modifier | On | Case |
|---|---|---|
| `replicated <n>` | `proof` | 1 |
| `stale-when "<event>"` | `proof` | 2, 3 |
| `expires "<date or event>"` | `release` | 3 |

So 30 keywords, 13 of them (43 %) from the cases, plus 3 modifiers.

**Words that belong to a keyword** and mean nothing alone: `target`, `tolerance`, `slices`,
`clause`, `check`, `precheck`, `smoke`, `before`, `after`, `until`, `max`, `stop-if`, `shows`,
`expect`, `because`, `into`, `to`, `with`, `twice`, `skill`, `rate`, `routine`.

**`unstated`** is a literal allowed wherever a value is required. It exists so that a finished
project can be written down honestly when the record holds no value. A runtime refuses to start
a program that contains one.

Three kinds of line are not part of the program: comments (lines starting `#`), run records
(lines starting `=>`), and the indented lines that continue a run record.

## 2. Shape (informal EBNF)

Upper-case names are lexical classes: STRING is quoted text, COMMAND is backticked, CRITERION is
a comparison or a quoted condition, GLOBS a list of path patterns, VALUE a number, amount, schedule
or `unstated`.

```
program    = header , { phase } , [ operate ] ;
header     = goal , { kpi | guard | contract } , [ budget ] ,
             { never | always | requires | uses | state | shared } ;

goal       = "goal" , STRING ;
kpi        = "kpi" , NAME , ( "lower" | "higher" ) , UNIT ,
             "target" , CRITERION , "under" , STRING , check ;
guard      = "guard" , NAME , ( "lower" | "higher" ) , UNIT ,
             "tolerance" , CRITERION , "under" , STRING ,
             [ "slices" , NAME , { "," , NAME } ] , check ;
contract   = "contract" , NAME , { "clause" , STRING , check } ;
check      = "check" , COMMAND | "judge" , actor , STRING ;
budget     = "budget" , VALUE , { "," , VALUE } ;
never      = "never" , STRING , [ check ] ;
always     = "always" , STRING ;
requires   = "requires" , STRING , check ;
uses       = "uses" , "skill" , NAME , { "," , "skill" , NAME } ;
state      = "state" , NAME , ":" , TYPE ;
shared     = "shared" , NAME , "with" , STRING , "smoke" , COMMAND , "before" , "after" ;

phase      = "phase" , NUMBER , STRING , { statement } , release ;
statement  = step | loop | probe | proof | wait | accept | void | learn | owe ;

step       = "step" , NAME , STRING , [ "by" , actor ] , [ "scope" , GLOBS ] ,
             [ "irreversible" , STRING , "precheck" , COMMAND ] , [ "gate" , tier ] , proof ;
loop-step  = "step" , NAME , STRING ;        (* its proof is the loop's judge *)
proof      = "proof" , ( COMMAND , [ "shows" , CRITERION ] | ref | "judge" , actor , STRING ) ,
             [ "replicated" , NUMBER ] , [ "stale-when" , STRING ] ;
ref        = NAME , [ "." , NAME ] , [ "clause" , NUMBER , { "," , NUMBER } ] ;
             (* a kpi, a guard slice, a contract or some of its clauses *)

loop       = "loop" , NAME , "until" , CRITERION , "," , "max" , VALUE ,
             [ "," , "stop-if" , EVENT , "twice" ] , { loop-step } ,
             "judge" , ( ref , { "," , ref } | COMMAND ) ,
             { "on" , EVENT , "->" , ACTION } ;
EVENT      = "same-error" | "no-gain" | "budget-exceeded" ;
ACTION     = "advise" | "stop" | "wait" ;    (* advise: diagnose with a second agent, no retry *)

probe      = "probe" , NAME , STRING , "under" , STRING , "expect" , CRITERION ;
wait       = "wait" , ( "human" | "external" ) , STRING ;
accept     = "accept" , ref , "by" , actor , "because" , ( STRING | "unstated" ) ;
void       = "void" , "proof" , STRING , "because" , STRING ;
learn      = "learn" , STRING , "into" , ( "state" | "skill" , NAME ) ;
owe        = "owe" , STRING , "to" , actor ;
release    = "release" , NAME , [ STRING ] , "gate" , tier , [ "expires" , STRING ] ;
tier       = "agent" | "one" , "(" , actor , ")" | "two" , "(" , actor , "," , actor , ")" ;
operate    = "operate" , NAME , "rate" , VALUE , "routine" , VALUE , COMMAND ;
actor      = "agent" | "human" | "owner" | NAME ;
```

This grammar was written by hand and checked by reading, not by a parser. Until a parser exists,
"the three cases conform" is a claim, not a result.

## 3. What the runtime must guarantee

These twelve rules are the semantics. Without a runtime that enforces them, the syntax is a
document format and nothing more.

1. **Done is proof.** A step is done only when its proof passes; inside a loop, when the loop's
   judge passes. The body text decides nothing.
2. **The worker does not judge itself.** A proof is run by an actor other than the one that did the step.
3. **A proof is bound.** To the artefact it checked (a fingerprint) and to its `under` conditions.
   A change to either makes it stale. So does its `stale-when` event.
4. **Like with like.** Two values may be compared only when their `under` is identical. A `probe`
   states its own `under` and its result says nothing about a KPI measured otherwise.
5. **Loops end out loud.** On the criterion, on `max`, on `stop-if`, or on budget. Any exit other
   than the criterion is a failure exit that must leave a finding.
6. **`always` always runs.** On success, failure, budget exhaustion and abandonment.
7. **`never` is checked or it is weak.** A `never` with a check is evaluated at every release gate.
   A `never` in prose binds only the agent's reading of it; the runtime flags it as unenforced.
8. **A release needs fresh proofs.** Every proof of the phase is fresh, and every guard is within
   tolerance or carries an `accept`.
9. **Gates are tiers.** `agent`: the checks are the review. `one`: one named person. `two`: two.
10. **Waiting is a state, not a failure.** A `wait` suspends the program with everything needed
    for another session to resume it.
11. **Irreversible steps are fenced.** The `precheck` passes and the step's own `gate` (at least
    `one`) is signed before it runs.
12. **A voided proof reopens what stood on it.** Every step and release that depended on it goes
    back to review.

## 4. What this grammar does not yet settle

See `OPEN-PROBLEMS.md`.
