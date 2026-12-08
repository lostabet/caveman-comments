# Host hooks

    caveman.py [--root DIR] hook EVENT --host HOST [--opt-in]

The host sends its JSON on stdin; the answer is one JSON object on stdout. The exit code is always `0`. Bad input,
a bad config, an unreadable file or an internal error gives `{}` and, at most, one line on stderr.

The adapters were built from [HOSTS.md](HOSTS.md) and tested with constructed payloads. Claude Code, Codex CLI and
Antigravity CLI were also tried live ([COMPATIBILITY.md](COMPATIBILITY.md#live-sessions)). Other adapters have not been run inside a live agent.

## What each host gets

| Host (`--host`) | Rules at start | Check of new comments | `strict` |
|---|---|---|---|
| `claude` | `session-start`, `subagent-start` | `post-tool` (`Write`, `Edit`) | `decision: block` |
| `codex` | `session-start`, `subagent-start` | `post-tool` (`apply_patch`) | `decision: block` |
| `antigravity` | `session-start` | `post-tool`, told at the next `pre-invocation` | `stop` returns `continue` once |
| `copilot` | `session-start`, `subagent-start` | `post-tool` (`edit`, `create`), git projects only | `stop` (`agentStop`) returns `block` once |
| `cursor` | `session-start` | `file-edit` (`afterFileEdit`), told at the next `post-tool` | warns only |
| `devin` or `windsurf` | `session-start` | instruction only | not enforced |
| `gemini` | `session-start` | instruction only | not enforced |
| Ollama and others | instruction only | instruction only | not enforced |

"Instruction only" means the rules ask the agent to run `caveman.py check PATH` itself.

The rules text prints that command as `... --root "PROJECT" check PATH`, so it works from any folder; a relative
`PATH` is then read from the project root. A root holding `"`, `$`, a backtick, `\` or `!` is quoted for a POSIX
shell instead. If the root cannot be quoted safely (control or other hidden characters; on Windows `$`, `%` or a
backtick), the command has no `--root` and the text says to run it in the project folder.

Why some hosts get less:
- **Gemini CLI, Devin**: HOSTS.md does not confirm what their edit hooks receive.
- **Copilot**: the `toolArgs` field names are unverified, so the hook asks git which files changed. Without git it
  says nothing. VS Code edit-tool names are unverified, so treat VS Code as instruction only.
- **Cursor**: no post-edit block is confirmed. The shape of `edits` is unverified and is not read.
- **Claude `NotebookEdit`**: unverified, not checked.

## What is checked
Only comments that `caveman.py check` would report (protected comments are never flagged), and only if new or changed:

1. The old text is known (`Edit`, `edit_file`, a placed `apply_patch` hunk, a new or appended file): comments not in
   the old text are new. This is **sure**.
2. The new text sits in more than one place: comments touching those places are reported, **not sure**.
3. Otherwise (a whole-file write, or only a file name): the file is compared with git `HEAD`, minus what was already
   flagged or present when the session started. It is **sure** only if `session-start` ran and could look at every
   changed file (git) or every source file (no git; at most 200). Without that look, a file with no `HEAD` version
   has no baseline: a whole-file write reports all its flagged comments as **not sure**, and other calls report
   nothing.

`strict` blocks only on **sure** findings; the rest are warnings. A comment is reported once per session: it is
reported again only if it was fixed or removed and then written again.

Files outside the project root, ignored, generated, vendored, linked, over 1 MiB or not lexable are passed over.

## Several workspace roots
Antigravity and Cursor can name more than one root; each has its own config, and the rules text is given for each.
A report then names files by full path. If the findings come under different `mode`s, each mode gets its own heading
line above its findings, in warnings and in `strict` blocks; the 20 listed findings are shared between the headings.
The mode named is the one in force when the report is made.

## Config
`enforcement: off` or `"enabled": false` makes every hook do nothing, including the rules text.
With `--opt-in`, hooks act only in a project whose `.caveman.json` has `"enabled": true`. Use it when wiring hooks
for a whole user account.

## State
Hooks remember what they have said in `$CAVEMAN_STATE_DIR`, else `$XDG_STATE_HOME/caveman-comments` (default
`~/.local/state/caveman-comments`), or `%LOCALAPPDATA%\caveman-comments` on Windows. Files hold file names, hashes,
and the flagged words; they are removed after 14 days at a session start. Nothing is written into the project.
If the folder cannot be used, Claude, Codex and Copilot still check edits (and may repeat a warning); Antigravity
and Cursor cannot pass findings to their next step and stay silent.

## Wiring
`install.py` writes these for you (see [INSTALL.md](INSTALL.md)). To wire by hand: in each command, `PY` is the full path of Python 3.9+ and `CAVE` the full path of
`scripts/caveman.py`; quote them if they hold spaces. Merge into existing files; do not replace them.

**Claude Code**, `.claude/settings.json` or `~/.claude/settings.json` (add `"--opt-in"` for the latter):

```json
{"hooks": {
 "SessionStart": [{"hooks": [{"type": "command", "command": "PY", "args": ["CAVE", "hook", "session-start", "--host", "claude"]}]}],
 "SubagentStart": [{"hooks": [{"type": "command", "command": "PY", "args": ["CAVE", "hook", "subagent-start", "--host", "claude"]}]}],
 "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "PY", "args": ["CAVE", "hook", "post-tool", "--host", "claude"]}]}]
}}
```

**Codex**, `.codex/hooks.json` or `~/.codex/hooks.json`. Hooks do not run until you approve them in `/hooks`.

```json
{"hooks": {
 "SessionStart": [{"hooks": [{"type": "command", "command": "PY CAVE hook session-start --host codex"}]}],
 "SubagentStart": [{"hooks": [{"type": "command", "command": "PY CAVE hook subagent-start --host codex"}]}],
 "PostToolUse": [{"matcher": "apply_patch", "hooks": [{"type": "command", "command": "PY CAVE hook post-tool --host codex"}]}]
}}
```

**Antigravity**, `.agents/hooks.json` or `~/.gemini/config/hooks.json`:

```json
{"caveman-comments": {
 "enabled": true,
 "SessionStart": [{"type": "command", "command": "PY CAVE hook session-start --host antigravity"}],
 "PreInvocation": [{"type": "command", "command": "PY CAVE hook pre-invocation --host antigravity"}],
 "PostToolUse": [{"matcher": "write_file|edit_file", "hooks": [{"type": "command", "command": "PY CAVE hook post-tool --host antigravity"}]}],
 "Stop": [{"type": "command", "command": "PY CAVE hook stop --host antigravity"}]
}}
```

**Copilot**, `.github/hooks/caveman-comments.json` or `~/.copilot/hooks/caveman-comments.json` (use `powershell` in
place of, or beside, `bash` on Windows):

```json
{"version": 1, "hooks": {
 "sessionStart": [{"type": "command", "bash": "PY CAVE hook session-start --host copilot"}],
 "subagentStart": [{"type": "command", "bash": "PY CAVE hook subagent-start --host copilot"}],
 "postToolUse": [{"type": "command", "matcher": "edit|create", "bash": "PY CAVE hook post-tool --host copilot"}],
 "agentStop": [{"type": "command", "bash": "PY CAVE hook stop --host copilot"}]
}}
```

**Cursor**, `.cursor/hooks.json` or `~/.cursor/hooks.json`:

```json
{"version": 1, "hooks": {
 "sessionStart": [{"command": "PY CAVE hook session-start --host cursor"}],
 "afterFileEdit": [{"command": "PY CAVE hook file-edit --host cursor"}],
 "postToolUse": [{"command": "PY CAVE hook post-tool --host cursor"}]
}}
```

**Devin Desktop (Windsurf)**, `.devin/hooks.v1.json`:

```json
{"SessionStart": [{"hooks": [{"type": "command", "command": "PY CAVE hook session-start --host devin"}]}]}
```

**Gemini CLI**, `.gemini/settings.json`:

```json
{"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "PY CAVE hook session-start --host gemini"}]}]}}
```

Copilot and Devin also read `.claude/settings*.json`. The `claude` adapter ignores edit payloads shaped like
Copilot's; with two hosts' files present, the rules text may be given twice.
