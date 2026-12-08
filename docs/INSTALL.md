# Installing

From a clone of this repository, with Python 3.9 or newer (`python3`, `python` or `py`):

    python3 install.py --agent claude
    python3 install.py uninstall --agent claude

Add `--dry-run` to either to list what would change without changing anything. Every file created, changed or
deleted is printed.

## Options

| Option | Meaning |
|---|---|
| `--agent NAME` | Required. `antigravity`, `claude`, `copilot`, `codex` (or `chatgpt`), `cursor`, `windsurf` (or `devin`), `gemini`, `generic` (or `ollama`) |
| `--variant MODE+EXISTING` | `practical+leave` (default), `practical+convert`, `practical+preserve`, `strict+leave`, `strict+convert`, `strict+preserve` |
| `--enforcement off\|warn\|strict` | Default `warn`. `--strict-block` is the same as `--enforcement strict` |
| `--scope user\|project` | Default `user` |
| `--project DIR` | Project folder; implies `--scope project`. Without it, the nearest folder at or above the current one that holds `.caveman.json`, `.caveman` or `.git`, else the current folder |
| `--python PATH` | Interpreter written into the hooks. Default: the one running `install.py`. A given path is run once to check that it is Python 3.9 or newer (also with `--dry-run`); if not, nothing is written. Install again if it moves |
| `--no-hooks`, `--no-rules` | Leave out the hooks, or the always-read instructions |

Installing again updates the copy. Without `--variant` or `--enforcement`, the installed choice is kept. To move or
delete the clone is fine: the skill is copied, not linked.

**User scope does not turn the skill on everywhere.** The instructions say it is off unless you ask for it or the
project has a `.caveman.json`, and the hooks act only where that file says `"enabled": true`. **Project scope** turns
it on in that project.

## What goes where

`caveman-comments` below the skills folder holds the skill and `variant.json`. Paths come from
[HOSTS.md](HOSTS.md). `~` is your home folder.

User scope:

| Agent | Skills folder | Instructions | Hooks |
|---|---|---|---|
| `claude` | `~/.claude/skills` | `~/.claude/rules/caveman-comments.md` | `~/.claude/settings.json` |
| `antigravity` | `~/.gemini/config/skills` | `~/.gemini/config/rules/caveman-comments.md` | `~/.gemini/config/hooks.json` |
| `copilot` | `~/.copilot/skills` | `~/.copilot/instructions/caveman-comments.instructions.md` | `~/.copilot/hooks/caveman-comments.json` |
| `codex` | `~/.agents/skills` | marked part of `~/.codex/AGENTS.md` | `~/.codex/hooks.json` |
| `cursor` | `~/.cursor/skills` | none; the text is printed for you to paste | `~/.cursor/hooks.json` |
| `windsurf` | `~/.config/devin/skills` | `~/.devin/rules/caveman-comments.md` | `~/.config/devin/config.json` |
| `gemini` | `~/.gemini/skills` | marked part of `~/.gemini/GEMINI.md` | `~/.gemini/settings.json` |

Project scope (paths below the project):

| Agent | Skills folder | Instructions | Hooks |
|---|---|---|---|
| `claude` | `.claude/skills` | `.claude/rules/caveman-comments.md` | `.claude/settings.local.json` |
| `antigravity` | `.agents/skills` | `.agents/rules/caveman-comments.md` | `.agents/hooks.json` |
| `copilot` | `.github/skills` | `.github/instructions/caveman-comments.instructions.md` | `.github/hooks/caveman-comments.json` |
| `codex` | `.agents/skills` | marked part of `AGENTS.md` | `.codex/hooks.json` |
| `cursor` | `.cursor/skills` | `.cursor/rules/caveman-comments.mdc` | `.cursor/hooks.json` |
| `windsurf` | `.devin/skills` | `.devin/rules/caveman-comments.md` | `.devin/hooks.v1.json` |
| `gemini` | `.gemini/skills` | marked part of `GEMINI.md` | `.gemini/settings.json` |

- **Hook files hold full paths of your computer.** Do not commit them. The rest of a project install holds none.
- **Codex**: if `AGENTS.override.md` exists it is used, because it hides `AGENTS.md`. Approve the hooks in `/hooks`.
- **`CLAUDE_CONFIG_DIR`**: in user scope, `claude` puts the skill, rules and `settings.json` in that folder instead
  of `~/.claude`. It must be a full path. Uninstall with the same value; with another one, that install is not found.
  Project scope ignores it. Tested with temporary folders, not inside a live Claude Code session.
- **`CODEX_HOME`, `COPILOT_HOME`**: honoured for the instructions file in user scope. When they point somewhere
  other than the usual folder, hooks are not set up. Uninstall with the same value as at install.
- **Windows**: hooks are not set up for Codex, Gemini CLI or Devin, whose hook shell is not confirmed.
- **Gemini CLI**: if you changed `context.fileName`, `GEMINI.md` may not be read.

## Shared projects (teams)

A project install can be committed so that a team shares the skill and rules. Know this first:

- **Do not commit the hook file.** It holds full paths of one computer.
- **`.install.json` is partly per-machine.** It holds hashes of the hook entries, which contain those paths. When a
  teammate runs `install` to get hooks of their own, the committed `.install.json` changes. Committing that change
  only moves the difference to the next person.
- **A teammate's `uninstall` removes the shared files.** The committed `.install.json` tells it that the skill,
  the rules file and the marked part in `AGENTS.md` or `GEMINI.md` were installed, so it deletes or cuts them, even
  if that person never ran `install`. Committing that removes the skill for everyone.

To turn off only your own hooks, delete the `caveman-comments` entries from your hook file by hand. If you ran
`uninstall` by mistake, restore the committed files with git before you commit.

## Generic and Ollama

`--agent generic` writes the skill to `~/.caveman-comments/caveman-comments` (or `.caveman-comments/` in a project),
plus `SYSTEM.txt` and `Modelfile.system` beside it. These two are this tool's own files, not a path any host reads.

- Ollama: copy `Modelfile.system`, add a `FROM <model>` line, then run `ollama create NAME -f FILE`.
- Anything else: paste `SYSTEM.txt` as the system prompt.

There are no hooks. Check files yourself with `caveman.py check PATH`.

## Safety

- All files are checked before any is written. One refusal means nothing changes; a failed write is rolled back.
- Existing config is merged: your keys and hooks stay. A config that cannot be parsed (including JSON with comments
  or trailing commas) is refused, not rewritten.
- A file or skill folder that the installer did not create, or that you edited, is not overwritten. The exception
  is `variant.json`, which is yours to edit.
- In project scope, links inside the project are refused. In user scope a linked config file stays a link and its
  target is edited; a linked skill folder is refused.
- `.install.json` in the skill folder records what was done. Uninstall relies on it.
- When hooks are added to an existing hook config, a copy of it as it was is kept in `.originals/` in the skill
  folder, so uninstall can put it back. A hook config may hold keys or tokens: the copy is readable only by you (not
  enforced on Windows), and `.originals/.gitignore` hides the folder from git. Other tools that copy the skill folder
  copy it too. No copy is kept of a file over 1 MiB.

## Uninstall

Removes the hooks and instructions it added and, when no other agent shares the folder (`codex` and `antigravity`
share `.agents/skills` in a project), the skill and the folders it made. A folder that one agent's install made and
another also uses (such as `~/.gemini`) goes with the last of them, if empty. Files you edited or added are left and
named. A marked part in `AGENTS.md` or `GEMINI.md` is removed leaving the rest byte for byte.

A JSON hook config that has not changed apart from the installer's own entries gets its original bytes back. If you
(or the host) changed anything else in it, even only the spacing, your changes stay: the entries are taken out and
the file is written out afresh with its indentation and line endings, so unusual spacing or escapes may come back
normalised. The same happens if the kept copy is missing. A `"version": 1` that the installer added to an existing
Cursor or Copilot hook file is removed.

Uninstall does not remove preservation records (`.caveman/` in a project) or the hooks' state folder
(see [HOOKS.md](HOOKS.md)). Restore original comments **before** uninstalling if you want them back.
