# Delivery-language benchmark

The 27-session pilot compares ordinary prompting (A), matched prose (B), and a delivery
program plus a proof gate (C). Read [PREREGISTRATION.md](PREREGISTRATION.md) for the frozen
protocol and [runtime/UNSUPPORTED.md](runtime/UNSUPPORTED.md) for supported grammar.

Tasks are independent fixture repositories under `tasks/*/repo`. The worker gets only
the fixture repo and the assigned arm input. The public proofs and outer judge are in
`runtime/judge.py`, outside the worker container. Run logs and sealed repository snapshots
live under `runs/`. The suite writes `RESULTS.md` from the saved trial records.

Run automated tests from this directory with `python3 -m unittest discover -s tests -v`.
The tests require Docker and the pinned Python image, and they use scripted responses.
The approved campaign additionally uses an Ollama daemon at 127.0.0.1:11583 with
`qwen3:8b` and a matching digest. It refuses to run on a dirty worktree. Run
`python3 -m runtime.runner --approved-pilot` with a clean, committed preregistration.
An existing campaign can be scored with `python3 -m runtime.report runs/CAMPAIGN`.

Integration and protected-source baseline hashes are recorded in [BASELINE.md](BASELINE.md).
The benchmark project is separate from the protected source workspace.
