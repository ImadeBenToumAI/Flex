# Flex

Flex is a delivery language for work done by coding agents. This prototype is a minimal, local release gate. Declare what should ship,
name the proofs that must pass, and specify a file to clean up on exit.
Run it after an agent or a person has prepared the release.

## Try it in under a minute

Use Python 3.10 or later on macOS or Linux. The prototype uses the standard
library.

```sh
python3 examples/demo.py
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
python3 /path/to/flex/delivery.py --root /path/to/test-checkout
```

When an agent can edit the release checkout, keep the program, registry, and
proof scripts in a separate trusted checkout. Point the gate at that directory:

```sh
python3 /path/to/flex/delivery.py --root /path/to/test-checkout \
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

```sh
python3 -m unittest discover -s tests -v
```

MIT licensed. The implementation uses the same phase, proof and finalizer
concepts as the research runtime and provides a standalone command for maintainer
trials.
