# Installer for eight agent targets

## What
`install.py` installs and uninstalls the skill for Antigravity, Claude Code, GitHub Copilot, Codex/ChatGPT, Cursor, Windsurf (Devin), Gemini CLI and generic/Ollama setups, in user (default) or project scope.

It copies the skill, writes `variant.json` (default `practical+leave`, enforcement `warn`), adds the instructions the
host always reads, and wires the existing hook adapters. All paths come from `docs/HOSTS.md`. Details are in
`docs/INSTALL.md`.

## Why
Without it, users had to copy folders and edit host config files by hand.

## Verification
`tests/test_installer.py`, run on Linux with a temporary home and temporary project folders only:
- every agent in both scopes installs to the listed paths, prints each file created, and uninstalls back to the
  starting tree;
- existing JSON config and `AGENTS.md` content survives; unparsable config, links in a project, hand-edited or
  foreign files refuse with nothing changed; a failed write is rolled back;
- the generated hook commands were run as subprocesses with constructed payloads, including from a path with spaces
  and quote characters;
- a copy of `install.py` and `skill/` installs, checks a file and uninstalls.

## Limitations
- No install was tried inside a live agent, and `ollama create` was not run.
- Not run on macOS or Windows here. Windows command shapes are tested as text only.
- Hooks are not wired on Windows for Codex, Gemini CLI or Devin, or when `CODEX_HOME`/`COPILOT_HOME` points
  elsewhere.
- Cursor has no documented user rules file, so in user scope the text is printed for pasting.
- JSON config is rewritten on merge: content, indentation and line endings are kept, other formatting may not be.
- Empty folders made by an install that failed part way may remain.
