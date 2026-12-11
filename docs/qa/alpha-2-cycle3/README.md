# `0.1.0-alpha.2` cycle 3 acceptance evidence

Run on 2026-12-10 against commit `f12159f` (branch `alpha2-candidate`). Overall acceptance: **FAIL**. The verdicts and
reasons are in [acceptance_report.json](acceptance_report.json) and in
[QA_HISTORY.md, Phase 15](../../QA_HISTORY.md#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin).

Nine sessions: three tasks (new code, change to existing code, a no-code question) in three setups.

- `codex-skill-*`: Codex CLI with `npx skills add` (instructions only).
- `claude-skill-*`: Claude Code with `npx skills add` (instructions only).
- `claude-plugin-*`: Claude Code with the native plugin, which adds the `SessionStart`, `SubagentStart` and
  `UserPromptSubmit` context-injection hooks. The transcripts include the hook events (`--include-hook-events`).

## What is here

- [PROMPTS.md](PROMPTS.md): the exact prompts, written and hashed before any session ran. No follow-up prompts were sent.
  To check the hashes, run this from this folder:
  `sed 's#seed/scores/scores.js$#seed/scores/scores.js.txt#' PROMPTS.sha256 | sha256sum -c`
- [VERSIONS.txt](VERSIONS.txt): host versions and the candidate commit.
- `seed/scores/`: the starting project copied into the three `*-modify` sessions. Its `scores.js` has the bugs the
  prompt asks to fix (points joined as text, totals compared as text).
- `sessions/<name>/`, one folder per session:
  - `PROMPT.txt`, `INSTALL_LOG.txt`, `START.txt`, `SESSION_TRANSCRIPT.jsonl`, `CHAT_REPLY.md`, `EXIT.txt`, `stderr.txt`.
  - `project/`: the complete program the agent wrote, plus any test files it left. Source files carry an extra `.txt`
    suffix so they are never run or packaged.
  - `VERIFICATION_RUN.txt`: our own re-run of that program (not present for the no-code sessions).

Local paths are replaced with `<uat>`, `<uat-slug>`, `<home>` and `<tmp>`, and each session's private home folder
with `<session-home>`. In `INSTALL_LOG.txt`, npm's "new version available" notice reads "to" where npm printed an
arrow, so the token-figure check does not flag it. Login files were copied into each
session's private home folder for the run, deleted afterwards, and are not in this folder. Installed copies of the
skill and plugin are left out; `INSTALL_LOG.txt` records that each installed `SKILL.md` had the same SHA-256 as the one
in `f12159f`.
