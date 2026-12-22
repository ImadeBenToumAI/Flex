# Security patching on several models

Tasks, public proofs, hidden checks, arms, seeds and caps were frozen in PREREGISTRATION-4.md before any model call. The author of the tasks and checks knew the hypothesis and the earlier failure modes. Results are per model and are not pooled.

Campaign `security-20261221`, frozen commit `8873fa41f324508075c8a592ffed706a979b989d`.

## qwen3-8b

Backend ollama, model `qwen3:8b`, pinned by digest, reply constrained by json schema.

Feasibility (excluded from the counts): status budget, accepted False, hidden pass False.

No accepted release in the feasibility trial, so the scheduled trials were not run.

## mistral-nemo-12b

Backend ollama, model `mistral-nemo:latest`, pinned by digest, reply constrained by json schema.

Feasibility (excluded from the counts): status budget, accepted False, hidden pass False.

No accepted release in the feasibility trial, so the scheduled trials were not run.

## devstral-24b

Backend ollama, model `devstral:latest`, pinned by digest, reply constrained by json schema.

Feasibility (excluded from the counts): status budget, accepted False, hidden pass False.

No accepted release in the feasibility trial, so the scheduled trials were not run.

Counts carry descriptive Wilson 95% intervals. A dash is a zero denominator. Nine trials per condition and model support description only.

The two backends constrain replies differently and only the local one is pinned, so differences between models on different backends are not attributable to the models alone.
