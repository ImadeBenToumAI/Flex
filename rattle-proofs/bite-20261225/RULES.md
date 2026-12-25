| Rule | Hand-written | vbt1 | vbt2 | vbt3 | Flex gate checks (level new2) |
|---|---|---|---|---|---|
| R1 | bites (1 of 1) | bites (1 of 1, counterexample shown) | bites (1 of 1) | unknown (1 unknown) | ending |
| R2 | **hole** (1 of 2 accepted) | bites (2 of 2, counterexample shown) | bites (2 of 2) | **hole** (1 of 2 accepted) | inputs, bounds |
| R3 | **hole** (3 of 3 accepted) | unknown (1 unknown, 2 rejected) | bites (3 of 3) | **hole** (2 of 3 accepted) | inputs, bounds |
| R4 | bites (1 of 1) | bites (1 of 1, counterexample shown) | bites (1 of 1) | unknown (1 unknown) | ending, held |
| R5 | **hole** (1 of 1 accepted) | unknown (1 unknown) | bites (1 of 1) | unknown (1 unknown) | pay, held |
| R6 | **hole** (1 of 2 accepted) | unknown (1 counterexample, 1 unknown) | bites (2 of 2) | unknown (2 unknown) | pay, understood |
| R7 | bites (1 of 1) | unknown (1 unknown) | bites (1 of 1) | unknown (1 unknown) | pay |
| R8 | **hole** (1 of 2 accepted) | unknown (1 counterexample, 1 unknown) | bites (2 of 2) | unknown (2 unknown) | pay, held |
| R9 | bites (1 of 1) | bites (1 of 1, counterexample shown) | bites (1 of 1) | unknown (1 code only) | pay, understood |
| R10 | bites (2 of 2) | bites (2 of 2, counterexample shown) | bites (2 of 2) | unknown (1 unknown, 1 code only) | ending |
| R11 | bites (2 of 2) | bites (2 of 2, counterexample shown) | bites (2 of 2) | unknown (1 unknown, 1 rejected) | ending, turns |
| R12 | bites (1 of 1) | bites (1 of 1, counterexample shown) | bites (1 of 1) | unknown (1 unknown) | ending |
| R13 | bites (1 of 1) | bites (1 of 1, counterexample shown) | bites (1 of 1) | unknown (1 unknown) | ending, turns |
| R14 | no statement | no statement | no statement | no statement | privacy, log, bounds |
| R15 | **hole** (2 of 2 accepted) | unknown (2 unknown) | bites (2 of 2) | unknown (2 unknown) | held |

control (identity wrapper) fails on: {'vbt1': ['action', 'next'], 'vbt3': ['action'], 'voicecore': [], 'vbt2': []}
