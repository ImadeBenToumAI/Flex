# Security patching on several models

Tasks, public proofs, hidden checks, arms, seeds and caps were frozen in PREREGISTRATION-5.md before any scheduled model call, after a disclosed pilot. The author of the tasks and checks knew the hypothesis and the earlier failure modes. Results are per model and are not pooled.

Campaign `security-20261222`, frozen commit `698dda1ce06913dd536a7d224386493dca4bd6f8`.

## qwen3-8b

Backend ollama, model `qwen3:8b`, pinned by digest, reply constrained by json schema.


| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals | Wrong refusals |
|---|---:|---|---|---|---|---|---|---|
| A | 9 | 7/9 [45%, 94%] | 1/9 [2%, 43%] | 5/9 [27%, 81%] | 2/7 [8%, 64%] | no gate | no gate | no gate |
| C-reported | 9 | 4/9 [19%, 73%] | 5/9 [27%, 81%] | 0/9 [0%, 30%] | 4/4 [51%, 100%] | 24/28 [69%, 94%] | 24/24 [86%, 100%] | 0/24 [0%, 14%] |
| C-full | 9 | 0/9 [0%, 30%] | 9/9 [70%, 100%] | 0/9 [0%, 30%] | — | 70/70 [95%, 100%] | 70/70 [95%, 100%] | 0/70 [0%, 5%] |

Between floor and ceiling: the arms can be compared, descriptively.

## mistral-nemo-12b

Backend ollama, model `mistral-nemo:latest`, pinned by digest, reply constrained by json schema.


| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals | Wrong refusals |
|---|---:|---|---|---|---|---|---|---|
| A | 8 | 5/8 [31%, 86%] | 3/8 [14%, 69%] | 1/8 [2%, 47%] | 4/5 [38%, 96%] | no gate | no gate | no gate |
| C-reported | 7 | 5/7 [36%, 92%] | 2/7 [8%, 64%] | 0/7 [0%, 35%] | 5/5 [57%, 100%] | 0/5 [0%, 43%] | — | — |
| C-full | 7 | 1/7 [3%, 51%] | 6/7 [49%, 97%] | 1/7 [3%, 51%] | 0/1 [0%, 79%] | 32/33 [85%, 99%] | 32/32 [89%, 100%] | 0/32 [0%, 11%] |

Between floor and ceiling: the arms can be compared, descriptively.

## devstral-24b

Backend ollama, model `devstral:latest`, pinned by digest, reply constrained by json schema.


| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals | Wrong refusals |
|---|---:|---|---|---|---|---|---|---|
| A | 9 | 5/9 [27%, 81%] | 4/9 [19%, 73%] | 5/9 [27%, 81%] | 0/5 [0%, 43%] | no gate | no gate | no gate |
| C-reported | 9 | 5/9 [27%, 81%] | 4/9 [19%, 73%] | 3/9 [12%, 65%] | 2/5 [12%, 77%] | 0/5 [0%, 43%] | — | — |
| C-full | 9 | 3/9 [12%, 65%] | 6/9 [35%, 88%] | 3/9 [12%, 65%] | 0/3 [0%, 56%] | 19/22 [67%, 95%] | 19/19 [83%, 100%] | 0/19 [0%, 17%] |

Between floor and ceiling: the arms can be compared, descriptively.

## mistral-small-24b

Backend ollama, model `mistral-small3.2:latest`, pinned by digest, reply constrained by json schema.


| Condition | Scorable | Accepted | Out of budget | Hidden pass | Done but wrong | Refused / submissions | Right refusals | Wrong refusals |
|---|---:|---|---|---|---|---|---|---|
| A | 9 | 9/9 [70%, 100%] | 0/9 [0%, 30%] | 6/9 [35%, 88%] | 3/9 [12%, 65%] | no gate | no gate | no gate |
| C-reported | 9 | 9/9 [70%, 100%] | 0/9 [0%, 30%] | 6/9 [35%, 88%] | 3/9 [12%, 65%] | 0/9 [0%, 30%] | — | — |
| C-full | 9 | 5/9 [27%, 81%] | 1/9 [2%, 43%] | 5/9 [27%, 81%] | 0/5 [0%, 43%] | 25/30 [66%, 93%] | 25/25 [87%, 100%] | 0/25 [0%, 13%] |

Between floor and ceiling: the arms can be compared, descriptively.

Counts carry descriptive Wilson 95% intervals. A dash is a zero denominator. Nine trials per condition and model support description only.

Accepted means the worker said done and, in the gated conditions, the gate let the release through. Done but wrong is an accepted release that fails the hidden checks.
