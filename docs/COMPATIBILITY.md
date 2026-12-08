# Compatibility

## Read this first

Install paths come from vendor documentation, recorded with sources and dates in [HOSTS.md](HOSTS.md). Vendors change
these things.

**No live agent session is recorded for `0.1.0-alpha.1`.** What is tested is the installer: automated tests install
and uninstall in temporary folders and check the files. They do not show that a host reads those files or that a model
follows the style. Treat every row below as "expected", not "proven".

## Agents

| Agent (`--agent`) | Installs skill | Turned on by |
|---|---|---|
| `claude` | yes | rules file |
| `codex` (`chatgpt`) | yes | marked part of `AGENTS.md` |
| `antigravity` | yes | rules file |
| `copilot` | yes | instructions file |
| `cursor` | yes | rules file in project scope; text you paste in user scope |
| `windsurf` (`devin`) | yes | rules file |
| `gemini` | yes | marked part of `GEMINI.md` |
| `generic` (`ollama`) | yes, with system prompt files | you load the prompt |

Paths: [INSTALL.md](INSTALL.md). Gemini CLI's consumer service has ended ([HOSTS.md](HOSTS.md), section 7).

Some built-in subagents do not receive rules files, and for several hosts it is unconfirmed whether subagents do
([HOSTS.md](HOSTS.md)).

## Models

How well a given model follows the style is not measured. Small local models may do poorly or not at all.

One result of the **earlier engine**, not of this skill: in a live session on 2026-12-08, Ollama 0.40.10 with
`qwen2.5-coder:7b` ignored the system prompt that engine installed.

## Python and operating systems

The installer needs Python 3.9 or newer, standard library only. Development testing was on Linux. CI is set up to run
the tests on Linux, macOS and Windows, and on Linux with Python 3.9; see the repository's Actions page for current
results.

## Source and human languages

The skill is not tied to a programming language: it is about whatever comments your agent writes. No per-language
results are recorded. The rules are written for English.
