# Architecture

The product has four parts: the canonical skill in `skills/caveman-comments/`, built-in context-injection hooks in
`hooks/` (active automatically in Claude Code), the Claude Code plugin manifests in `.claude-plugin/`, and the optional installer `install.py`. The skill is
the only place the rules are written; every other part delivers or repeats that one copy.

    skills/caveman-comments/
      SKILL.md              what the agent is told: scope, how to write, examples, what to leave alone
      references/style.md   voice and accuracy detail
    install.py              puts the skill and an always-on rule where an agent looks; takes them out again
    hooks/
      hooks.json            built-in context hooks (SessionStart, SubagentStart, UserPromptSubmit)
      caveman_comments_context.py   prints the rules from SKILL.md as context for those hooks
    .claude-plugin/
      plugin.json           Claude Code plugin manifest; points at skills/caveman-comments
      marketplace.json      Claude Code marketplace listing this repository as one plugin, with the hooks inline
    site/                   the website: index.html, style.css, app.js, and CNAME for the custom domain

After installation, your agent reads the text and writes comments itself. Nothing parses, checks or rewrites source
files.

The only program that runs is the built-in context hook: on `SessionStart`, `SubagentStart` and `UserPromptSubmit`
it reads `SKILL.md` and hands the mandatory rules to the agent as extra context. It never blocks or checks anything.
The owner approved exactly this (Option 1); a checker hook, any other hook event, a dependency or a new permission
requirement still needs an explicit owner decision first: see [ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md). Setup and
limits: [INSTALL.md](INSTALL.md#context-hooks).

## Context hooks

| Event | Text added to the agent's context |
|---|---|
| `SessionStart` | the full body of `SKILL.md` (everything after the YAML front matter), wrapped in `<EXTREMELY_IMPORTANT>` tags |
| `SubagentStart` | the same text, because a subagent does not see the main conversation |
| `UserPromptSubmit` | a short reminder (persona, both mandatory goals, Ug, what stays normal English), so each turn costs few tokens |

- **One source of rules.** `hooks/caveman_comments_context.py` reads `SKILL.md` on every run and prints its body as
  `additionalContext`. It keeps no second copy of the rules; only the short per-prompt reminder is fixed text in the
  script. A `SKILL.md` without its front matter fence closed, or without the "Completion contract (mandatory)" heading
  followed by "Apply it automatically.", is treated as broken: the hook prints nothing for any event. The marketplace entry carries the same logic inline,
  because a marketplace plugin cache gets only the skill folder; the tests check that both print the same text.
- **Never blocks.** The script always exits 0 and never prints a blocking decision. If `SKILL.md` is missing or
  `.caveman.json` says `"enabled": false`, it prints nothing and the agent works without the reminder.
- **Standard library only.** Python 3.9+, no network, no writes. The host runs it as `python3 -I`.
- **Delivery.** The Claude Code plugin (`hooks/hooks.json` for a plugin directory, inline in `marketplace.json` for the
  marketplace); `install.py --agent claude --hooks`; or a manual, untested Codex entry described in
  [INSTALL.md](INSTALL.md#context-hooks).
- **Deferred, not shipped.** A `PostToolUse` or `Stop` hook that checks or blocks the agent's output stays a possible
  future option. It needs a new owner decision ([ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md)).
- **Status.** Covered by automated tests that run the commands through a shell. Three live Claude Code sessions ran them
  (`SessionStart` and `UserPromptSubmit` delivered the rules; `SubagentStart` was not exercised). No live Codex session
  has run them ([QA_HISTORY.md, Phase 15](QA_HISTORY.md#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin)).

## Portability

`skills/caveman-comments/` is the one canonical copy of the skill and is independent of any agent or model vendor.
Its front matter follows the [Agent Skills specification](https://agentskills.io/specification) and uses only
`name`, `description`, `license` and `metadata` (`author`, `version`); its text names no vendor feature.
Everything specific to a host lives in `install.py`, `hooks/` or `.claude-plugin/`, never in the skill folder.

The `description` is what an agent sees before it loads the skill, so it says when the skill applies: whenever the
agent creates, modifies, maintains or documents source code. It also says what stays normal English, so the skill is
not taken as a rule for chat or standalone docs. It must stay at or under 1024 characters.

## Claude Code plugin

`.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` are meant to let Claude Code add this repository
as a marketplace and install it as a plugin. The tests check their shape offline; installing through them has not yet
been tried in a live Claude Code session. Both list `./skills/caveman-comments` as the plugin's only skill. They hold
no copy of `SKILL.md`, so there is nothing to keep in sync. `install.py` does not read them. The marketplace entry
also declares the three context hooks; `plugin.json` does not, because Claude Code loads `hooks/hooks.json` from a
plugin directory by itself.

## Distribution

One folder, many ways to get it. Every method delivers the same `skills/caveman-comments/`; none keeps a copy of its
own, so there is nothing to keep in sync.

| Method | What it reads | Adds an always-on rule |
|---|---|---|
| `npx skills add lostabet/caveman-comments` (recommended) | `skills/caveman-comments/`, found by the standard layout | no |
| Claude Code plugin | `.claude-plugin/marketplace.json` and `plugin.json`, which point at the folder | no |
| Manual copy into a host's skills folder | the folder itself | no |
| `install.py` (optional) | the folder, plus host paths from [HOSTS.md](HOSTS.md) | yes, except with `--no-rules` |
| GitHub release archive, `git clone` | the whole repository at one version, then one of the methods above | depends on that method |

The standard tool comes first because it is how other skills are installed and it needs no project-specific code. The
other methods stay because users have different needs: no Node.js, no network, an explicit always-on rule, a pinned
version, or a tool such as Ollama that cannot read skill folders. Removing one of them would take that choice away.

The website at `caveman-comments.lostabet.dev` is the static page in `site/`. `site/CNAME` names that domain for
GitHub Pages; the DNS records and the Pages settings are managed outside this repository.

The page is complete without JavaScript: every word, example and command is in `index.html`, and `style.css`
handles layout, the Plain English / Caveman voice switch and the motion toggle. `app.js` is progressive
enhancement only. It adds the tabs of the scope explorer and the agent install switcher, copy buttons, the
current-section mark in the numbered side rail, and scroll reveals. Its content security policy allows only the
page's own style sheet and script (`script-src 'self'`, no inline script). The script makes no network requests,
stores nothing in the browser, and builds elements with `createElement` and `textContent` only. Animations stop
when the visitor ticks "Pause motion" or the system asks for reduced motion.

To look at the page before it is deployed, serve `site/` locally with Python's `http.server`; the command, the URL
and a desktop and mobile checklist are in [PREVIEW.md](PREVIEW.md).

Which hosts and operating systems are verified, expected, host-limited or untested: [COMPATIBILITY.md](COMPATIBILITY.md).

## How the skill gets used

Hosts load a skill on demand, so `install.py` also writes a short rule that the host reads in every session. The rule
points at the installed `SKILL.md` and repeats the scope: source-code comments only, everything else in normal
English, off where `.caveman.json` says `"enabled": false`.

The built-in context hooks are a second way to keep the rules in front of the agent: they repeat the mandatory part
of `SKILL.md` when a session or subagent starts and a short reminder on every prompt. They add context only.

Two targets differ: Cursor has no file for user rules, so the rule is printed to be pasted; `generic` cannot read
files, so the whole skill text is written into `SYSTEM.txt` and `Modelfile.system`.

## Installer

Python 3.9+ standard library only. No dependencies, no network, and it starts no other program. With `--hooks`
(Claude Code only) it also copies the context hook script and adds its three entries to Claude Code's
`settings.json`, recorded in `.install.json` so uninstall removes only those entries.

- **Plan, then write.** All changes are worked out first. A refusal means no file is touched. Each file is replaced
  in one step, and a failed write rolls back the earlier ones.
- **Record.** `.install.json` in the skill folder lists the files, rule files, marked parts and folders made, with
  hashes. Update and uninstall change only what still matches.
- **Your files.** In a file you own (`AGENTS.md`, `GEMINI.md`) the rule is one marked part. Other files are made
  whole and are removed whole.
- **Refuse, do not guess.** An unknown file, a hand edit, broken marks or a link inside a project stop the run.

Options and paths: [INSTALL.md](INSTALL.md). Host facts and their sources: [HOSTS.md](HOSTS.md).

## Tests

The tests under `tests/` use `unittest`. They install into temporary home and project folders, check the skill text,
and check that the documents agree with the installer and license data.

## History

An earlier version had lexers, a word checker, host adapters and a bundled dictionary. It is not part of this release
and is kept on the `archive/engine-v1` branch. `0.1.0-alpha.1` was the two skill files and the installer; the context
hooks were added afterwards, toward `0.1.0-alpha.2`, after the owner approved Option 1. The full account is in
[DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md).
