# `0.1.0-alpha.2` cycle 4 acceptance evidence

Run on 2026-12-11 against commit `24c140d` (branch `alpha2-candidate`), after the compact `SKILL.md` rewrite and the
hooks that inject the whole skill at session start. Overall acceptance: **FAIL**. The verdicts and reasons are in
[acceptance_report.json](acceptance_report.json) and in
[QA_HISTORY.md, Phase 16](../../QA_HISTORY.md#phase-16-cycle-4-acceptance-test-compact-skill-and-full-skill-injection).

Nine sessions: three tasks (new code, change to existing code, a no-code question) in three setups.

- `codex-skill-*`: Codex CLI with `npx skills add` (instructions only).
- `claude-skill-*`: Claude Code with `npx skills add` (instructions only).
- `claude-plugin-*`: Claude Code with the native plugin, which adds the `SessionStart`, `SubagentStart` and
  `UserPromptSubmit` context-injection hooks. The transcripts include the hook events (`--include-hook-events`).

The prompts are new for this cycle, so the rewritten skill could not be tuned to them.

## What is here

- [PROMPTS.md](PROMPTS.md): the exact prompts, written and hashed before any session ran. No follow-up prompts were sent.
  To check the hashes, run this from this folder: `sha256sum -c PROMPTS.sha256`
- [VERSIONS.txt](VERSIONS.txt): host versions and the candidate commit.
- `seed/todo/`: the starting project copied into the three `*-modify` sessions. Its `todo.js` assigns instead of
  compares in its filter, so it prints nothing, and it sorts day-first dates as text.
- `verify/check.sh.txt`: the script we used to re-run every program on our own test folders.
- `sessions/<name>/`, one folder per session:
  - `PROMPT.txt`, `INSTALL_LOG.txt`, `START.txt`, `SESSION_TRANSCRIPT.jsonl`, `CHAT_REPLY.md`, `EXIT.txt`, `stderr.txt`.
  - `project/`: the complete program the agent wrote, plus any test files it left. Source files carry an extra `.txt`
    suffix so they are never run or packaged. Test log folders are listed by name and size in
    `testlogs.LISTING.txt`, because their content was filler bytes.
  - `VERIFICATION_RUN.txt`: our own re-run of that program (not present for the no-code sessions).

Local paths are replaced with `<uat>`, `<uat-slug>`, `<home>` and `<tmp>`, and each session's private home folder
with `<session-home>`. In `INSTALL_LOG.txt`, npm's "new version available" notice reads "to" where npm printed an
arrow, so the token-figure check does not flag it. Login files were copied into each session's private home folder for the run, deleted
afterwards, and are not in this folder. Installed copies of the skill and plugin are left out; `INSTALL_LOG.txt`
records that each installed `SKILL.md` had the same SHA-256 as the one in `24c140d`.
