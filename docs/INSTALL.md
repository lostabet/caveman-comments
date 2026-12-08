# Installing

From a clone of this repository, with Python 3.9 or newer (`python3`, `python` or `py`):

    python3 install.py --agent claude
    python3 install.py uninstall --agent claude

The installer copies the skill (`SKILL.md` and `references/style.md`) and, for most agents, adds a short always-on
rule that tells the agent to use it. Nothing else runs afterwards: there is no background program and nothing that
inspects your code.

Add `--dry-run` to list what would change without changing anything. Every file created, changed or deleted is
printed.

## Options

The first argument is `install` (the default) or `uninstall`.

| Option | Meaning |
|---|---|
| `--agent NAME` | Required. `antigravity`, `claude`, `copilot`, `codex` (or `chatgpt`), `cursor`, `windsurf` (or `devin`), `gemini`, `generic` (or `ollama`) |
| `--scope user\|project` | Default `user` |
| `--project DIR` | Project folder; implies `--scope project`. With `--scope project` and no `--project`, the nearest folder at or above the current one that holds `.git`, else the current folder |
| `--no-rules` | Install only: copy the skill but add no always-on rule. You then ask your agent to use the skill. It does not remove a rule that an earlier install added. `generic` still gets its prompt files |
| `--dry-run` | List what would change and change nothing |
| `--help` | Show the options |

Your home folder is refused as a project. If you run `--scope project` without `--project` from inside the clone, the
clone is the project, so name your project with `--project DIR`.

Installing again updates the copy. The skill is copied, not linked, so you may move or delete the clone afterwards.

## Turning it off

User scope turns the skill on in every project. To turn it off in one, put this in `.caveman.json` at the project
root:

```json
{"enabled": false}
```

This is an instruction the agent reads, not something the installer enforces.

## What goes where

A `caveman-comments` folder inside the skills folder holds the skill and the installer's record, `.install.json`.
Paths come from [HOSTS.md](HOSTS.md). `~` is your home folder.

User scope:

| Agent | Skills folder | Always-on rule |
|---|---|---|
| `claude` | `~/.claude/skills` | `~/.claude/rules/caveman-comments.md` |
| `antigravity` | `~/.gemini/config/skills` | `~/.gemini/config/rules/caveman-comments.md` |
| `copilot` | `~/.copilot/skills` | `~/.copilot/instructions/caveman-comments.instructions.md` |
| `codex` | `~/.agents/skills` | marked part of `~/.codex/AGENTS.md` |
| `cursor` | `~/.cursor/skills` | none; the text is printed for you to paste into Cursor's settings |
| `windsurf` | `~/.config/devin/skills` | `~/.devin/rules/caveman-comments.md` |
| `gemini` | `~/.gemini/skills` | marked part of `~/.gemini/GEMINI.md` |

Project scope (paths below the project):

| Agent | Skills folder | Always-on rule |
|---|---|---|
| `claude` | `.claude/skills` | `.claude/rules/caveman-comments.md` |
| `antigravity` | `.agents/skills` | `.agents/rules/caveman-comments.md` |
| `copilot` | `.github/skills` | `.github/instructions/caveman-comments.instructions.md` |
| `codex` | `.agents/skills` | marked part of `AGENTS.md` |
| `cursor` | `.cursor/skills` | `.cursor/rules/caveman-comments.mdc` |
| `windsurf` | `.devin/skills` | `.devin/rules/caveman-comments.md` |
| `gemini` | `.gemini/skills` | marked part of `GEMINI.md` |

- **Codex**: if `AGENTS.override.md` exists the rule goes there, because it hides `AGENTS.md`. The installer notes
  when the file is over 32 KiB, which Codex may cut off.
- **`CLAUDE_CONFIG_DIR`**: in user scope, `claude` puts the skill and rule in that folder instead of `~/.claude`.
  It must be a full path. Uninstall with the same value; with another one, that install is not found. Project scope
  ignores it.
- **`CODEX_HOME`, `COPILOT_HOME`**: in user scope these move the rule file, not the skill. They must be full paths.
  Uninstall with the same value as at install.
- **`windsurf`** targets Devin Desktop (Devin Local), not legacy Cascade.
- **Gemini CLI**: if you changed `context.fileName`, `GEMINI.md` may not be read.

## Generic and Ollama

`--agent generic` writes the skill to `~/.caveman-comments/caveman-comments` (or `.caveman-comments/` in a project),
plus `SYSTEM.txt` and `Modelfile.system` beside it. These two hold the full text of the skill. They are this tool's
own files, not a path any host reads, so nothing is active until you load one.

- Ollama: copy `Modelfile.system`, add a `FROM <model>` line, then run `ollama create NAME -f FILE`.
- Anything else: paste `SYSTEM.txt` as the system prompt.

## Shared projects (teams)

A project install can be committed so that a team shares the skill and rule. The rule uses a path relative to the
project, so it holds no path from your computer. Note that a teammate's `uninstall` removes the shared files, because
the committed `.install.json` tells it what was installed. Committing that removes the skill for everyone.

## Care taken with your files

- All files are checked before any is written. One refusal means nothing changes. If a write fails, the installer
  puts the earlier files back and says so, or names those it could not.
- A file or skill folder that the installer did not create, or that you edited, is not overwritten.
- In `AGENTS.md` and `GEMINI.md` the rule sits between `caveman-comments:begin` and `caveman-comments:end` marks.
  The rest of the file is not changed. If the marks are broken, or you edited the text between them, install refuses.
- In project scope, links inside the project are refused. In user scope a linked rule file stays a link and its
  target is edited; a linked skill folder is refused.
- A folder installed by the earlier engine, with hooks, is refused. Uninstall it with that earlier version first.

## Uninstall

    python3 install.py uninstall --agent claude --dry-run
    python3 install.py uninstall --agent claude

Use the same `--scope` or `--project` as at install. Uninstall removes the rule it added and, when no other agent
shares the folder (`codex` and `antigravity` share `.agents/skills` in a project), the skill and the empty folders it
made. Files you edited or added are left and named. Comments already written into your code are not changed back.
