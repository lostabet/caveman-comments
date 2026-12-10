# `0.1.0-alpha.2` Codex and consistency retest evidence

Run on 2026-12-10 against commit `610a5e4` (branch `alpha2-candidate`), after the Codex voice fix. Overall acceptance:
**FAIL**. The verdicts and reasons are in [acceptance_report.json](acceptance_report.json) and in
[QA_HISTORY.md, Phase 14](../../QA_HISTORY.md#phase-14-codex-and-consistency-retest-of-the-010-alpha2-candidate).

All sessions were instruction-only. No enforcement hook was configured: that decision is still open
([ENFORCEMENT_GATE.md](../../ENFORCEMENT_GATE.md)).

## What is here

- [PROMPTS.md](PROMPTS.md): the exact prompts, written and hashed before any session ran. No follow-up prompts were sent.
  To check the hashes, run this from this folder:
  `sed 's#seed/inventory/inventory.js#seed/inventory/inventory.js.txt#' PROMPTS.sha256 | sha256sum -c`
- [VERSIONS.txt](VERSIONS.txt): host versions and the candidate commit.
- `seed/inventory/`: the starting project copied into both `*-modify-js` sessions. Its `inventory.js` has the bug the
  prompt asks to fix (quantities compared as text).
- `sessions/<name>/`, one folder per session:
  - `PROMPT.txt`, `INSTALL_LOG.txt`, `SESSION_TRANSCRIPT.jsonl`, `CHAT_REPLY.md`, `EXIT.txt`, `stderr.txt`.
  - `project/`: the complete program the agent wrote. Source files carry an extra `.txt` suffix so they are never run
    or packaged.
  - `VERIFICATION_RUN.txt`: our own re-run of that program (not present for the two no-code sessions).

Local paths are replaced with `<uat>`, `<home>` and `<tmp>`. Login files were copied into each session's private home
folder for the run, deleted afterwards, and are not in this folder. Installed copies of the skill and the `.git`
folders of the test projects are left out; `INSTALL_LOG.txt` records that each installed skill matched `610a5e4`
(`diff -r` exit 0).
