# Flex and Rattle

How Anthropic's Rattle could sit under Flex, from a reading of the Rattle repository.

**Status: designed, not run.** Everything about Rattle below comes from reading
[anthropics/rattle](https://github.com/anthropics/rattle) at its single commit `3237c14`
("Initial release", 2026-12-17). Nothing was built or executed: Rattle runs only on x86-64 Linux
and its compiler has to be bootstrapped from source. File references are paths in that
repository. Rattle is a research preview, unmaintained, with known holes; none of its code is
copied here.

## The short version

- **A Flex proof can call a Rattle verification.** One command, `bazel build //PACKAGE:NAME`,
  fails unless every proof checks. Neither the Flex language nor the gate needs a new concept for
  this; the gate needs four practical additions (below).
- **The Flex gate cannot be written in Rattle today, or verified by it.** Rattle's logic covers
  one process that starts no child. A gate's main job is to start children.
- **The two tools trust opposite things, which is why they fit.** Rattle treats the proofs as
  untrusted and the contract, the specification and the build file as trusted. Flex's policy root
  exists to keep exactly those trusted files out of the agent's reach.

## What Rattle is

A Rust-like language whose functions carry `requires` and `ensures` contracts, written in a proof
language called AnTT. The compiler turns each contract into proof obligations and then compiles to
an x86-64 Linux executable through backends that are themselves proved to preserve meaning.

| | |
|---|---|
| Layout of a crate | `src/*.rt` code with its contracts inline, `specs/*.antt` definitions the contracts cite, `proofs/*.antt` proofs, `lemmas/` proofs other crates import (`rattle/docs/GUIDE.md`) |
| Verdict | `bazel build //PACKAGE:NAME`: "the build fails unless every proof checks" (GUIDE) |
| Host | x86-64 Linux with AVX2, 16 GiB to use it (`rattle/README.md`) |
| Getting a compiler | bootstrap from source, "four to six hours on 12 cores with 32 GiB of memory"; no download is documented |
| First verification in a fresh workspace | re-checks the logic and standard library, "about 5 minutes on 12 cores" |
| Ordinary Rust | accepted as a dialect, but then "only shows that the program is safe"; no contracts in a `.rs` file |
| Not available | package manager, procedural macros, build scripts, JSON, SHA-256, starting a process |

Smallest worked example: `rattle/examples/chunks`, 101 lines of code and 269 lines of specification and proof.
The verified compiler `examples/exprc` is 858 lines of code and about 7,500 lines of specification
and proof.

## Why the gate itself cannot go into Rattle

- **No child processes.** "There is no `Command`, since the logic doesn't allow its calls"
  (`rattle/library/std/README.md`). The logic's list of excluded system calls names `fork`,
  `execve`, `wait4`, `kill` and `setpgid`, with the reason "The theorem is about one process that
  runs one program" (`rattle/logic/linux/calls/src/Calls.antt`).
- **Going around it voids the result.** Foreign code can be called, but "each foreign function's
  contract becomes an axiom, and one false axiom voids every guarantee, including memory safety"
  (`rattle/docs/THREAT_MODEL.md`).
- **Platform.** A Rattle-built gate would run on x86-64 Linux only.
- **Claims about files are weak.** "A contract about IO describes a program's system calls rather
  than what ends up on disk" (THREAT_MODEL), and "nothing is claimed, not even memory safety, once
  a program opens a special file" (`rattle/tests/programs/README.md`). A gate reads paths an agent
  controls.

What could be verified is the part of the gate that computes without touching the system: the
parser, the path rules, the overlap check, the snapshot hash. The Rust port in
[`prototype`](prototype) keeps those in four files (`grammar`, `json`, `sha256`, `rules`) with
no dependency and no `unsafe`.
Whether they compile under Rattle's own standard library is untested, and a proof would cover the
Rattle copy, not the Rust binary.

## Rattle as a Flex proof

### The division of trust

Rattle's threat model says what it defends: you can trust a program "without reading its proofs,
even if their author is careless or looking for a shortcut", but "you still need to review the
contracts and specifications". Hostile source, dependencies and build files are out of scope.

Rattle's guidance to agents carries the matching rule as an instruction: "Never get a pass by
weakening a contract, strengthening a `requires`, or adding `proved = False`, `unproved` or
`axioms`, unless you were asked to" (`skills/rattle/SKILL.md`). We found nothing in the toolchain
that enforces it: an agent that edits the contract or the build file gets a passing build.

Flex can. Its policy root is a checkout the agent cannot edit:

| Lives in the Flex policy root (maintainer) | Lives in the release checkout (agent) |
|---|---|
| `delivery.dl`, `delivery.json`, the guard script | the implementation crate's `src/` and `proofs/` |
| a claim crate: its `src/` with the `ensures` that states the delivery claim | |
| `specs/`, imported `lemmas/` | |
| every `BUILD.bazel`, including the implementation crate's, `MODULE.bazel`, `.bazelversion` | |

Contracts are inline with code, so a file that holds a contract cannot simply be frozen while the
agent rewrites the body. The threat model suggests a way round: the maintainer owns a small caller
with its own `ensures`, depending on the agent's library. If the agent weakens the library's
contract, the caller's claim no longer proves and the build fails.

Two limits remain, and they are Rattle's own words:

- The caller "checks only the uses that you wrote". A claim crate covers the calls the maintainer
  thought of, exactly as a Flex check covers what its author thought of.
- The agent still writes `src/`, and Rattle does not defend against hostile source. The front end
  that reads it is trusted and has open bugs. This arrangement is sound against a careless agent
  or one looking for a shortcut, which is the case Rattle states; it is not a sandbox.

### What the proof step does

1. **Guard.** Refuse the release if a build file, anywhere in the snapshot, contains an escape
   hatch: `proved = False`, `unproved`, `unproved_tests`, `proves_on_build`, `axioms`, `cc_deps`,
   `rust_deps`, an extra `bazel_dep`, or `--define checked=take`.
2. **Verify.** Run `bazel build //claim` from empty outputs and go by the exit status. Do not use
   the `.dev` target ("gives no verdict") or `rattle build --unproved`.
3. **Evidence.** Require `NAME.verdict.axioms` to be absent or empty, and keep it in the report.
4. **Mutation.** Optionally break the body on purpose and check that the build refuses it, since
   "a contract can be too weak and still prove".

In the registry this is still one named check:

```json
{
  "inputs": ["impl/src/lib.rt", "impl/proofs/Lib.antt"],
  "proof_files": ["claim/src/main.rt", "claim/specs/Claim.antt", "claim/BUILD.bazel",
                  "impl/BUILD.bazel", "MODULE.bazel", ".bazelversion", "rattle_guard.sh"],
  "checks": {"verified": ["./rattle_guard.sh", "//claim"]},
  "finalizers": {"stop-preview": {"remove_file": ".preview-running"}},
  "timeout_seconds": 3600
}
```

This registry is a sketch. It has not been run, and `rattle_guard.sh` does not exist.

### What the gate needs first

| Gap in the gate today | Why Rattle exposes it |
|---|---|
| Inputs are single files | a crate is a directory tree; listing every file by hand does not scale |
| One timeout for all checks, 30 s by default | a cold verification re-proves the standard library, minutes on 12 cores |
| The proof sees only the snapshot | it also needs the Rattle tree, the bootstrapped compiler and Bazel, which are far too large to copy per proof; they have to be declared as a read-only toolchain root |
| The report keeps 4 KB of output | the axioms list and the open goals are the evidence a reviewer wants |

These are useful beyond Rattle: any slow, toolchain-heavy check (a full test suite, a model
evaluation) hits the same four.

## Does the Flex language change?

No, and we recommend keeping it that way for now.

The draft grammar already says a proof is a command with an optional criterion
(`proof COMMAND shows CRITERION`), bound to the artefact it checked and to its `under` conditions
(rule 3). A Rattle verification fits each part without a new keyword:

```
step parser "Implement the manifest parser against the fixed claim."
  proof `verified` shows "every proof checks, no axiom is used"
```

- The **command** is the guarded `bazel build`.
- The **fingerprint** is the snapshot of the crate, the claim and the build files.
- The **`under` conditions** name what the verdict depends on: the Rattle commit, the compiler
  binary, the kernel version the model assumes.

One thing the language cannot say today is how strong a proof is. A signer reading a program sees
`proof` on a line that runs a shell test and on a line that runs a machine-checked proof, with no
difference. A strength label (for example `sampled` for tests and `exhaustive` for a proof over
all inputs) would be honest information for the person at the gate. It is a candidate for the
open problems list, not a change to make before a second kind of exhaustive check exists to
justify it.

## What a Rattle verdict would and would not add

It would add a much stronger answer to "is this code correct" for the code it covers: every input,
not the inputs a test tried.

It would not remove the question Flex's first experiment raised. A specification can be wrong, and
the Rattle documents say so in several ways:

- a long list of ways a contract can say less than it reads, for example "Equality can say less
  than it does in code" (`THREAT_MODEL_DETAILS.md`);
- a body that always runs out of memory "meets any `ensures`", so passing does not show the
  program does anything;
- the proof checker "has accepted false statements because of stale files", and its kernel has
  not been read line by line by a person;
- the front end from source to the verified representation is trusted and "silently miscompiles
  some programs".

So the Flex clause still has to be read by a person, and a second, independent check of the
outcome is still worth having next to the proof.

## Open questions

1. Can spec files be supplied from another package through the build rule's label attributes? The
   Starlark suggests it (`rattle/bazel/rules.bzl`); no document says so and it is untested.
2. Does a Rattle verification run acceptably inside a per-proof scratch copy, or does the Bazel
   cache have to be shared, which puts it in the trusted base?
3. What is the smallest useful claim crate for a real delivery, and how long does it take to check?
4. Does the pure core of the Rust port compile as Rattle's Rust dialect?

Answering any of them needs an x86-64 Linux machine with 32 GiB of memory and a bootstrapped
compiler.
