# Source baseline and integration

Source root `design-notes`. These SHA-256 digests identify
the read-only references used on 2026-12-01. No original project content was copied into
trial repos. The fixture repos contain synthetic data and one pinned public starter.

| Source path relative to source root | SHA-256 |
|---|---|
| HANDOFF-CODEX.md | a70f97f152e78cfb109c35c995e0da1b2b7890cdde021133d5476ca5d2f5c2b2 |
| GRAMMAR.md | 72e762fc2dc6707866eaf7cf16454f5b04865f10704745d405c5d56afdfe418a |
| GAPS.md | 626e662a8fd8759c50f1878cf537551482dd2e486ef676ac224fac784b93cc38 |
| cases/01-telephony-stt.dl | 146e15c02d8b9c502174b48e260438c7b0273d645375467b872130c56582102f |
| cases/02-partner-stt-api.dl | aaf5c8b48e33fa5173905a9289220242330e1eab1e667880d78afe02abb651e2 |
| cases/03-bank-voice-demo.dl | 50c04bdf52431676f907b06b6493fcb8e7275c668b052bafb5cbf3bbc6fab904 |

Proposed integration consists of new files under `agent-language/benchmark/`, all with
an absent source baseline. The existing source documents have no proposed edits. Claude
should verify hashes and stop on destination conflicts. The frozen commit inventories the
intended source files. Raw run records and compiled results are local benchmark artifacts.
