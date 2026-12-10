# `0.1.0-alpha.2` candidate acceptance evidence

Run on 2026-12-10 against commit `3441a9e` (branch `alpha2-candidate`). Overall acceptance: **FAIL**. The verdicts and
the reasons are in [acceptance_report.json](acceptance_report.json) and in
[QA_HISTORY.md, Phase 13](../../QA_HISTORY.md#phase-13-fresh-session-acceptance-test-of-the-010-alpha2-candidate).

## What is here

- [PROMPTS.md](PROMPTS.md): the exact prompts, written before any session ran, and one amendment made before execution.
  [PROMPTS.sha256](PROMPTS.sha256) holds their hashes. To check them, run this from this folder:
  `sed 's#<uat>/alpha-2/##' PROMPTS.sha256 | sha256sum -c`
- [public-install/LOG.txt](public-install/LOG.txt): installs with an empty home folder, SSH blocked and no GitHub login.
- `sessions/<name>/`, one folder per session:
  - `PROMPT.txt`: the prompt sent.
  - `INSTALL_LOG.txt`: how the skill was installed.
  - `SESSION_TRANSCRIPT.jsonl`: the full session.
  - `CHAT_REPLY.md`: the agent's final reply.
  - `project/`: the complete program the agent wrote. Source files carry an extra `.txt` suffix so they are never run or packaged.
  - `VERIFICATION_RUN.txt`: our own re-run of that program.
  - `EXIT.txt` and `stderr.txt`: how the session ended.

No follow-up prompts were sent. Local paths are replaced with `<uat>` and `<home>`. Login files were copied into each
session's private home folder for the run, deleted afterwards, and are not in this folder. The compiled `ini_get`
binary and the `.git` folders of the test projects are left out.
Installed copies of the skill files are left out; LOG.txt records that they matched commit 3441a9e (diff -r exit 0).

## Path redaction after publication

The evidence was first published in commit `9689938` on `origin/alpha2-candidate`. In that commit, three Claude
transcripts (`claude-npx-c`, `claude-npx-py` and `claude-plugin-js`) still held five paths that spelled out each
session's private home folder: the session folder under `<uat>`, then a `home` folder, then `.claude`. A later commit
replaced that whole prefix with `<home>`, so those paths now read `<home>/.claude/...`. Nothing else in the
transcripts changed.

The later commit does not erase the earlier public history. Commit `9689938`, and every clone or fork made from it,
still holds the unredacted paths. Git history was deliberately not rewritten: a force push would break every existing
clone and would still not remove copies that already exist. The paths name only the temporary test folder, not a real
user's home folder. `tests/test_docs_token_redaction.py` now fails if any file under `docs/qa/` contains a path
through a `home` folder, so the same leak cannot return unnoticed.
