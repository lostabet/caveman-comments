# Fix installer edge defects

## What
Uninstall now restores an otherwise unchanged hook config byte for byte, removes an added `"version": 1` and leaves no empty shared folder; `--python` is checked by running it, and `CLAUDE_CONFIG_DIR` is honoured.

- A copy of an existing hook config is kept in `.originals/` in the skill folder (private mode, hidden from git); its
  hash is in `.install.json`. It is used only if nothing but the installer's entries differs.
- A folder made by one agent's install and used by another (such as `~/.gemini`) is noted by both.
- `--python` must run and report Python 3.9 or newer before anything is written.
- `CLAUDE_CONFIG_DIR` moves the skill, rules and settings of a `claude` user install.
- `docs/INSTALL.md` describes the shared-project case; `docs/PRIVACY.md` lists the config copy.

## Why
Defects found by an independent review of the installer.

## Verification
`tests/test_fix_installer_edges.py` covers each item with temporary homes and projects, including later user edits,
both install and uninstall orders, a failed write, wrong `--python` programs and the shared-project behaviour that is
documented. In `tests/test_installer.py`, the test that passes an empty file as `--python` now skips the run check, and
test setups also clear `CLAUDE_CONFIG_DIR`.

## Limitations
- `CLAUDE_CONFIG_DIR` was not tried inside a live Claude Code session.
- Byte restore needs the kept copy: installs made before this change, files over 1 MiB and a teammate's checkout get
  the rewritten form.
- A `claude` install made in `~/.claude` while `CLAUDE_CONFIG_DIR` was set must be uninstalled with it unset; the
  installer says so when it sees one.
- Removing the added `"version": 1` also applies when you added hooks of your own to that file after installing.
- The shared-project behaviour is documented, not changed.
