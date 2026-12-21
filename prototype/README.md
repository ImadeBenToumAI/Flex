# Flex

Flex is a delivery language for work done by coding agents. This prototype is a minimal, local release gate. Declare what should ship,
name the proofs that must pass, and specify a file to clean up on exit.
Run it after an agent or a person has prepared the release.

## Try it in under a minute

You need a Rust toolchain (tested with 1.99). The gate has no dependencies and nothing
is downloaded. This example's own build and check scripts are Python, so the demo also
needs `python3`.

```sh
cargo run --release --example demo
```

The example runs in a temporary directory. First it updates the version source
and attempts to submit a stale ZIP. The proof refuses it and the finalizer
removes the preview marker. Then it regenerates the ZIP, submits again, and
receives an acceptance after checking the shipped contents and comparing the
archive against a clean rebuild. The finalizer also removes the marker on this
second attempt.

## Try it on your repository

1. Copy [delivery.dl](examples/zip-kit/delivery.dl) and
   [delivery.json](examples/zip-kit/delivery.json) into a test checkout.
2. Describe your deliverable in the program. List the deliverable and its source
   files as `inputs`. List the scripts maintained with the policy as
   `proof_files`. Include every file the build and checks will need.
3. Replace the check command with a trusted command that inspects the exact
   shipped artifact. For a build proof, retain the submitted artifact as a
   reference, rebuild from the listed inputs in the temporary copy, and compare
   the result. Run the check against a known bad and a known good artifact.
4. Point the named finalizer at a disposable marker or scratch file in your
   test checkout. Prepare the real artifact and submit.

```sh
cargo build --release
./target/release/flex-gate --root /path/to/test-checkout
```

The binary is named `flex-gate`, not `flex`, so that it does not shadow the lexer generator.

When an agent can edit the release checkout, keep the program, registry, and
proof scripts in a separate trusted checkout. Point the gate at that directory:

```sh
./target/release/flex-gate --root /path/to/test-checkout \
  --policy-root /path/to/maintainer-policy
```

Without a separate policy root, the prototype loads the policy from the
release checkout for a local trial.

The command returns JSON with the decision, the snapshot SHA-256, proof results
and finalizer status. Exit codes are **0 accepted**, **1 refused**, and **2
configuration, execution, or cleanup error**. A missing cleanup file is an
idempotent success. The release step in your CI can use the exit code.

## Prototype semantics

- A program contains one goal, one contract, one finalizer, one phase and at
  least one proof-bearing step. Each proof is a name resolved by the maintainer's
  JSON registry. The registry gives the executable and arguments as an array.
- The CLI captures the listed paths, file modes, and contents along with the
  program, registry and listed proof files. Each proof receives its own temporary copy of that
  snapshot. The CLI approves only after all proofs pass, the finalizer
  succeeds, and the declared paths still match the proof snapshot.
- The finalizer runs after an accepted, refused or interrupted check, and after
  errors that occur after the registry and cleanup path have been validated.
  It can remove one declared regular file. It refuses to follow symlinks and
  the target must lie outside the declared inputs.
- Proof commands run with the invoker's permissions and environment. Use trusted
  proof code and a test checkout. A separate OS sandbox is needed for untrusted
  code. The temporary directory separates files for repeatable proofs.
- This is a gate for one checkout, with a declarative file finalizer. External
  service cleanup, forced process termination such as SIGKILL, and publication
  are outside this prototype. Keep release inputs stable between acceptance and
  the publication step so you ship the state that was checked.

## Status and tests

**Tested on one Intel Mac only.** The Linux and Apple Silicon code paths are written but have
not been run; the workflow in `.github/workflows` runs the tests on both at the next push.

```sh
cargo test                                   # 7 unit tests and 11 end-to-end tests
cargo build --release && python3 parity.py   # 96 cases against the original Python gate
```

- **End-to-end tests** ([`tests/gate.rs`](tests/gate.rs)) drive the command line: a proof that
  really edits the checkout during the check, a real SIGTERM and Ctrl-C, timeouts, symlinks.
- **Parity.** The gate was first written in Python (264 lines, last present at commit `f8a69b1`,
  tag `python-prototype`) and then ported. [`parity.py`](parity.py) replays 96 cases and
  compares the exit code, the report and the files left on disk with the Python gate's recorded
  answers in [`parity-fixtures.json`](parity-fixtures.json). The snapshot identifier is compared
  too, so both gates hash the same bytes.

Known differences from the Python gate:

- Operating-system and decoder errors are worded by each language. The parity run masks those
  messages and still checks they are present. Messages the gate writes itself are identical.
- The registry must be UTF-8 (Python also accepted UTF-16 and UTF-32), and a lone surrogate in a
  JSON string is rejected.
- Option abbreviations (`--ro` for `--root`) are not accepted.
- An interruption is noticed between files and while waiting on a proof. A signal that arrives
  while the program is being loaded still runs the finaliser.

## Layout

| File | Role | Touches the OS |
|---|---|---|
| [`src/grammar.rs`](src/grammar.rs) | parser for the prototype subset | no |
| [`src/json.rs`](src/json.rs) | JSON reader and writer | no |
| [`src/sha256.rs`](src/sha256.rs) | SHA-256 | no |
| [`src/rules.rs`](src/rules.rs) | path rules, overlap check, snapshot identifier | no |
| [`src/gate.rs`](src/gate.rs) | load, snapshot, proofs, finaliser, verdict | through `sys` |
| [`src/sys.rs`](src/sys.rs) | symlink-safe file access, proof processes, signals | yes, all `unsafe` is here |
| [`src/main.rs`](src/main.rs) | command line | no |

About 1,500 lines, because JSON and SHA-256 are written out here. The four files that do not
touch the OS are plain computation with no `unsafe`; see [`../RATTLE.md`](../RATTLE.md).

MIT licensed. The implementation uses the same phase, proof and finalizer
concepts as the research runtime and provides a standalone command for maintainer
trials.
