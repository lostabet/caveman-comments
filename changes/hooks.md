# Host hooks

## What
Added `caveman.py hook EVENT --host HOST`: adapters that give the rules to an agent and check new or changed comments for Claude Code, Codex, Antigravity, Copilot and Cursor, with rules only for Devin (Windsurf) and Gemini CLI.

`warn` names the word, file and line once. `strict` blocks, or asks the agent to go on, only when the comment is
known to be new. `off` and `"enabled": false` do nothing; `--opt-in` needs `"enabled": true`. Setup is in
`docs/HOOKS.md`.

## Why
Rules that are only written down fade during a session. A hook puts them in front of the agent and catches new
comments at the edit, without nagging about comments that were already there.

## Verification
`tests/test_hooks.py` drives the CLI with payloads built from `docs/HOSTS.md`: output shape per host, old and
unchanged comments staying silent, once-only reports, `strict` and `off`, `apply_patch` parsing, git and non-git
baselines, and bad input, bad config and unusable state all ending in exit code 0.

## Limitations
- No adapter has been run inside a live host or against a captured real payload.
- The `apply_patch` header lines (`*** Add File:` and the like) are not recorded in `docs/HOSTS.md`. Text without
  them is ignored.
- Devin, Gemini CLI and VS Code Copilot have no confirmed edit check. Cursor cannot block. Copilot checks need git.
- In a project without git, a whole-file write only warns unless the session start could read every source file.
- Comments a person adds by hand during a session may be reported where the host only says which file changed.
- An edit that leaves a file unable to be lexed is not checked.
- No installer wires the hooks yet; Windows was not tested.
