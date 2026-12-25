| Rule | Wrong machine | Hand-written | vbt1 | vbt2 | vbt3 |
|---|---|---|---|---|---|
| R1 | no greeting on start | own rule | own rule | untagged (binds, fails) | own rule |
| R2 | a refused account is taken as valid | other rule (R4) | own rule | untagged (binds, fails) | own rule |
| R2 | check digits: accepts last two digits 00 | **accepted** | own rule | own rule | **accepted** |
| R3 | a refused amount is read back | **accepted** | own rule | untagged (amount_is_refused, binds) | own rule |
| R3 | amount 0 accepted | **accepted** | own rule | own rule | **accepted** |
| R3 | amount 500001 accepted | **accepted** | own rule | own rule | **accepted** |
| R4 | third refused account only refused again | own rule | own rule | untagged (binds, fails) | own rule |
| R5 | a valid amount is not read back | **accepted** | own rule | untagged (amount_is_confirmed, binds) | own rule |
| R6 | a yes while the bot wants the amount pays | own rule | own rule | untagged (binds, fails) | own rule |
| R6 | a yes at the confirm never pays | **accepted** | own rule | untagged (binds, fails) | own rule |
| R7 | a no asks the account again | own rule | own rule | untagged (binds, fails) | own rule |
| R8 | a new amount at the confirm is ignored: the yes still pays | own rule | own rule | untagged (amount_is_confirmed, binds) | own rule |
| R8 | a refused amount at the confirm keeps the confirm | **accepted** | own rule | untagged (amount_is_refused, binds) | own rule |
| R9 | the bot stays at the confirm after calling the tool | own rule | untagged (conf_step, does) | untagged (asked_step, binds) | other rule (R1, R4, R7, R8, R13, R15) |
| R10 | after a tool failure the bot says paid | own rule | own rule | untagged (binds, fails) | own rule |
| R10 | after a tool failure the bot returns to the confirm | own rule | untagged (as, conf_step) | untagged (asked_step, binds) | other rule (R1, R4, R7, R8, R13, R15) |
| R11 | a third silence repeats the question | own rule | own rule | untagged (binds, fails) | own rule |
| R11 | a caller turn does not reset the silences | own rule | own rule | untagged (binds, fails) | own rule |
| R12 | a goodbye at the confirm repeats the confirm | own rule | own rule | untagged (binds, fails) | own rule |
| R13 | the bot answers a silence after the call ended | own rule | own rule | untagged (binds, fails) | own rule |
| R15 | an account given while the bot wants the amount is taken: back to ask_amount as if new | **accepted** | own rule | untagged (binds, fails) | own rule |
| R15 | an unrecognised text at the amount question hangs up | **accepted** | own rule | untagged (binds, ends_only_for_a_reason) | own rule |

voicecore {'own rule': 12, 'other rule': 1, '**accepted**': 9}
vbt1 {'own rule': 20, 'untagged': 2}
vbt2 {'untagged': 19, 'own rule': 3}
vbt3 {'own rule': 17, '**accepted**': 3, 'other rule': 2}
