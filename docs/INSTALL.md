# Installing

The skill is one standard [Agent Skills](https://agentskills.io/specification) folder, `skills/caveman-comments/`,
holding `SKILL.md` and `references/style.md`. Every method below puts that same folder where your agent looks for
skills. Pick the one that suits you; the choice is yours.

| Method | Good for | Needs | Status in this project's tests |
|---|---|---|---|
| [`npx skills add`](#quick-install) | Most people, any supported agent | Node.js, network | Verified: from GitHub over HTTPS (project scope) and from a local clone, with live Claude Code and Codex sessions from a local clone |
| [Claude Code plugin](#claude-code-plugin) | Claude Code users who manage plugins in Claude Code | Claude Code, network | Verified from GitHub over SSH and from a local marketplace; the HTTPS form for machines without SSH keys is untested |
| [Manual install](#manual-install) | Any agent that reads skill folders, no tools at all | a copy of the files | Expected: the same files `install.py` copies; not tried live as a separate method |
| [`install.py`](#installpy) | Offline use, no Node.js, an always-on rule, Ollama | Python 3.9+ | Verified: automated tests, and live with Claude Code at project scope |
| [Release download](#a-specific-version) | One exact version | a browser or the archive | Untested: no release archive has been installed in a recorded test |
| [`git clone`](#git-clone) | Following the latest changes, contributing | `git` | Expected over public HTTPS without credentials; the project's own clones are used for every test run |

The labels mean the same as in [COMPATIBILITY.md](COMPATIBILITY.md#install-methods-from-the-public-repository):
**Verified** has a recorded run, **Failed** was tried and did not work, **Expected** should work but has no recorded
run, and **Untested** has nothing recorded.

Whatever the method, use one per skills folder. Two copies in folders that the same agent reads may load the skill
twice. See [Next to `npx skills add`](#next-to-npx-skills-add).

## Quick install

The recommended way to install the skill is the Agent Skills tool:

    npx skills add lostabet/caveman-comments

It needs Node.js and network access. It finds `skills/caveman-comments/` in this repository and copies it into the
skills folders of the agents you choose; the tool's own prompts and `npx skills --help` describe its choices, such as
user or project scope. It fetches this public repository over HTTPS, so it needs no GitHub account, SSH key or token.
A run from GitHub in an empty home folder is recorded in
[qa/standard-distribution/from-github-log.txt](qa/standard-distribution/from-github-log.txt).

Skills load on demand: the agent reads the skill's description and loads it when the work fits, which for this skill is
whenever it creates or changes source code. If you want an explicit rule that is read in every session, use
`install.py`, which adds one.

## Claude Code plugin

`.claude-plugin/marketplace.json` makes this repository a Claude Code plugin marketplace with one plugin. In Claude
Code:

    /plugin marketplace add lostabet/caveman-comments
    /plugin install caveman-comments@caveman-comments

The plugin lists `./skills/caveman-comments` as its only skill; it holds no second copy. Update or remove it from the
`/plugin` menu.

With the `owner/repo` form above, Claude Code cloned the marketplace over SSH in our test, using that machine's
GitHub SSH key. On a machine with no GitHub SSH key, give the public HTTPS address instead, which needs no
credentials:

    /plugin marketplace add https://github.com/lostabet/caveman-comments.git
    /plugin install caveman-comments@caveman-comments

The HTTPS form is expected to work, because Claude Code accepts a git URL as a marketplace source, but it has not yet
been tried in a recorded test. See [Public install without credentials](#public-install-without-credentials).

What gets copied: the marketplace entry uses `"source": "./skills/caveman-comments"` with `"strict": false`, so Claude
Code copies only `SKILL.md` and `references/style.md` into its plugin cache. `strict: false` lets the marketplace entry
describe the plugin itself, so the skill folder needs no plugin manifest and stays a plain, host-neutral Agent Skills
folder for `npx skills add`, `install.py` and manual installs. In `0.1.0-alpha.1` the source was the repository root,
and the whole repository was copied. The cache can stay on disk after uninstall.

The plugin includes the built-in [context hooks](#context-hooks) (`SessionStart`, `SubagentStart`,
`UserPromptSubmit`), active automatically while the plugin is enabled. Because the cache holds only the skill folder, these hooks are written inline in the marketplace
entry and read `SKILL.md` from the cache. They need `python3` on your `PATH`.

## Manual install

No tool is needed. Copy the folder `skills/caveman-comments/` (with both files) into your agent's skills folder, so that
`SKILL.md` ends up at `<skills folder>/caveman-comments/SKILL.md`. `~` is your home folder.

| Agent | User skills folder | Project skills folder |
|---|---|---|
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.agents/skills` | `.agents/skills` |
| Google Antigravity | `~/.gemini/config/skills` | `.agents/skills` |
| GitHub Copilot | `~/.copilot/skills` | `.github/skills` |
| Cursor | `~/.cursor/skills` | `.cursor/skills` |
| Windsurf (Devin Desktop) | `~/.config/devin/skills` | `.devin/skills` |
| Gemini CLI | `~/.gemini/skills` | `.gemini/skills` |

These are the folders `install.py` uses, taken from vendor documentation in [HOSTS.md](HOSTS.md). Several hosts also
read `.agents/skills` in a project. A manual copy adds no always-on rule; the agent loads the skill when its
description fits. To update, replace the folder. To remove, delete it.

For Ollama and other tools that cannot read skill folders, paste the text of `SKILL.md` and `references/style.md` into
the system prompt, or let `install.py --agent generic` build the prompt files for you ([below](#generic-and-ollama)).

## A specific version

Releases are listed at <https://github.com/lostabet/caveman-comments/releases>. Each release page offers the source of
that exact version as `.zip` and `.tar.gz` archives. Once the `v0.1.0-alpha.1` release is published, its archive is:

    https://github.com/lostabet/caveman-comments/archive/refs/tags/v0.1.0-alpha.1.zip

Unpack it, then use the [manual install](#manual-install) or [`install.py`](#installpy) from the unpacked folder. In a
clone, `git checkout v0.1.0-alpha.1` selects the same version.

## Offline

Neither the manual install nor `install.py` uses the network. On a machine with network access, download a release
archive or make a clone, and carry it to the offline machine. Then copy `skills/caveman-comments/` by hand, or run
`install.py` from that folder. `install.py` needs only Python 3.9 or newer and its standard library.

## Public install without credentials

The repository is public. Every method below reads it without a GitHub account, SSH key or token, as long as it uses
an HTTPS address:

| Method | Command or address | Status |
|---|---|---|
| `npx skills add` | `npx skills add lostabet/caveman-comments` (clones over HTTPS) | Verified: from GitHub, in an empty home folder, so no user git credential settings |
| Claude Code plugin, short form | `/plugin marketplace add lostabet/caveman-comments` | Verified with an SSH key present (it cloned over SSH); untested on a machine without one |
| Claude Code plugin, HTTPS form | `/plugin marketplace add https://github.com/lostabet/caveman-comments.git` | Expected; untested |
| Release download | `https://github.com/lostabet/caveman-comments/releases` | Expected (a browser download); untested |
| `git clone` | `git clone https://github.com/lostabet/caveman-comments` | Expected; untested on a machine without credentials |

If a command asks for a password or reports `Permission denied (publickey)`, it is using SSH or a private address.
Use the HTTPS form from the table instead.

## git clone

    git clone https://github.com/lostabet/caveman-comments
    cd caveman-comments

The clone holds the skill, `install.py`, the tests and the documents. It tracks the latest development state, which can
be newer than the latest release. Run `git pull` to bring it up to date, then install again with your method.

## install.py

`install.py` is an optional alternative, not an obsolete one. Use it when you:

- work offline, or without Node.js;
- want an explicit always-on rule that tells your agent to use the skill in every session;
- want a system prompt file for Ollama or another tool that cannot read skill folders (`--agent ollama`).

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
| `--hooks` | Install only, `--agent claude` only: also add the optional [context hooks](#context-hooks) to Claude Code's `settings.json`. Off unless given |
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

This is an instruction the agent reads, not something the installer enforces. The [context hooks](#context-hooks)
also read this file and stay silent in that project.

## Context hooks

Skills load on demand, and long sessions or subagents can drift away from the rules. The built-in context hooks
repeat the rules at three moments. In Claude Code they are active automatically, through the plugin or
`install.py --agent claude --hooks`; in Codex and other agents, where plugins cannot bring hooks, `SKILL.md` and the
always-on rule carry the rules. They were approved by the owner as Option 1 in
[ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md), modeled on existing context-injection plugins such as superpowers.

| Event | What is added to the agent's context |
|---|---|
| `SessionStart` (start, resume, clear, compact) | The full body of `SKILL.md` (everything after its YAML front matter), wrapped in `<EXTREMELY_IMPORTANT>` tags: persona, completion contract, 6-point check, Red Flags, scope, voice and samples |
| `SubagentStart` | The same text, because a subagent does not see the main conversation |
| `UserPromptSubmit` | A short reminder (under 1,500 characters): you are Caveman, thorough documentation and the child-readable caveman voice with Ug are both mandatory, run the 6-point check, chat and standalone docs stay in normal English. Short so each turn costs few tokens |

What they do not do: they never block a prompt or a turn, never check or change your files, and make no network
call. A checker that runs after the agent writes (`PostToolUse` or `Stop`) is deferred and not shipped.

How they work: `hooks/caveman_comments_context.py` (Python 3.9+ standard library) reads `SKILL.md` each time, so the
hooks never hold a second copy of the rules, and prints the text as `additionalContext`. Where the project root's
`.caveman.json` says `"enabled": false`, it prints nothing. If `SKILL.md` is missing it prints nothing and exits
normally, so a broken install never blocks your work. Every hook runs `python3`, so `python3` must be on your `PATH`.

Ways to get them:

- **Claude Code plugin from the marketplace:** included; they are inline in `.claude-plugin/marketplace.json`.
- **Claude Code loading a clone directly as a plugin directory:** Claude Code loads `hooks/hooks.json` from the plugin root by itself,
  so `.claude-plugin/plugin.json` does not name it again (naming it twice is reported as a duplicate).
- **`install.py`:** `python3 install.py --agent claude --hooks` copies the script to `~/.claude/hooks/` (or
  `.claude/hooks/` in a project) and adds one entry per event to `settings.json` in the same folder. Every other key
  and hook in that file is kept, in the same order; the file is written back with 2-space indentation. The plan lists
  `settings.json` as a changed file, and `--dry-run` shows it before anything is written. In a project the entries use
  `$CLAUDE_PROJECT_DIR`, so the committed file holds no path from your computer. `install.py uninstall` removes only
  the entries it added, and the file itself only if it created it and nothing else is left. A `settings.json` that is
  not valid JSON is refused and left as it is.
- **Codex (manual, untested):** Codex CLI 0.166.0 removed `plugin_hooks`, so neither the plugin nor `install.py` can
  add hooks for Codex; `install.py --agent codex` only prints a pointer here. To add them yourself, put entries like
  these in `~/.codex/hooks.json` (or `.codex/hooks.json` in a project), with the full path of your clone, then open
  `/hooks` in Codex and trust them. Add `SubagentStart` only if your Codex version lists that event.

```json
{
  "hooks": {
    "SessionStart": [
      {"hooks": [{"type": "command", "command": "python3 -I \"/full/path/to/caveman-comments/hooks/caveman_comments_context.py\" SessionStart", "timeout": 10}]}
    ],
    "UserPromptSubmit": [
      {"hooks": [{"type": "command", "command": "python3 -I \"/full/path/to/caveman-comments/hooks/caveman_comments_context.py\" UserPromptSubmit", "timeout": 10}]}
    ]
  }
}
```

Use one source of hooks per host. With both the plugin and `install.py --hooks` enabled in Claude Code, the rules are
injected twice.

Status: the script, the commands in `hooks/hooks.json` and the marketplace entry, and the `install.py` changes are
covered by automated tests that run the commands through a shell. No live Claude Code or Codex session has run these
hooks yet, so they are **Expected**, not **Verified**.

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

Uninstall works from what `.install.json` lists, so it also removes an install made by an earlier version of
`install.py`, including the earlier rule text and skill files that are no longer part of the skill. Installing again
over such an install updates it in place.

## Updates and removal

Update and remove with the method you installed with.

| Method | Update | Remove |
|---|---|---|
| `npx skills add` | run the same command again, or the tool's update command (`npx skills --help`) | the tool's remove command |
| Claude Code plugin | the `/plugin` menu | the `/plugin` menu |
| Manual install | replace the `caveman-comments` folder | delete the `caveman-comments` folder |
| `install.py` | run the same install line from a newer clone or release | `install.py uninstall` with the same options |
| Release download or clone | get the newer release or `git pull`, then reinstall | remove the folder you unpacked or cloned; the installed skill stays until removed as above |

Removing the skill never changes comments your agent already wrote.

## Next to `npx skills add`

- `install.py` does not overwrite a `caveman-comments` skill folder that it did not create, such as one from
  `npx skills add`. Install refuses and changes nothing. In user scope a linked skill folder is also refused.
- `install.py uninstall` leaves such a folder in place and says so. Remove it with the tool that put it there.
- When `install.py` installs and finds a `caveman-comments` skill that it did not create in another skills folder
  from the tables above, it names that folder. An agent that reads both folders may load the skill twice, so keep
  one copy.
- Uninstall does not touch other skills, other rule files, settings files, or your text outside the
  `caveman-comments` marks.

To switch from `install.py` to `npx skills add`, uninstall first with the same `--agent` and `--scope` or `--project`,
then run `npx skills add`:

    python3 install.py uninstall --agent claude
    npx skills add lostabet/caveman-comments

## Known limitations

- `npx skills add` and the Claude Code plugin had live agent sessions only from a local clone. Installing, updating
  and removing from GitHub were tested without a session. Release downloads have not yet been tried. `skills update`
  does not update an install from a local path. The plugin marketplace was cloned over SSH in the test; the HTTPS
  form for machines without SSH keys has not yet been tried.
  Since `0.1.0-alpha.2` the plugin cache holds only the two skill files (checked with a local marketplace).
  `install.py` is covered by automated tests, and Claude Code with a project-scope `install.py` install has live
  results.
- The [context hooks](#context-hooks) have automated tests only, with no live Claude Code or Codex session yet. They
  need `python3` on `PATH`, which native Windows often does not have.
- Gemini CLI asks you to allow a skill before it activates it, and its consumer service has ended.
- Cursor has no file for user rules, so a user-scope `install.py` install prints the rule for you to paste.
- Ollama and other tools that cannot read skill folders need the prompt loaded by hand.
- Testing was on Linux, including WSL. macOS and native Windows have no live result. Host by host:
  [COMPATIBILITY.md](COMPATIBILITY.md).

## Help and feedback

- Install problems: open a [compatibility issue](https://github.com/lostabet/caveman-comments/issues/new/choose).
- Questions: [GitHub Discussions](https://github.com/lostabet/caveman-comments/discussions).
- Security vulnerabilities: report them privately, as [SECURITY.md](../SECURITY.md) explains, not in a public issue.
