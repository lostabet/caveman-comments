# Compatibility

## Read this first

Install paths come from vendor documentation, recorded with sources and dates in [HOSTS.md](HOSTS.md). Vendors change
these things.

One host has a recorded live test of `0.1.0-alpha.1`: Claude Code at project scope, below. For every other agent,
only the installer is tested (it writes and removes the right files). That does not show that the host reads those
files or that a model follows the style, so treat those rows as "expected", not "proven".

## Live test: Claude Code

2026-12-08, Claude Code 2.1.339, model `claude-opus-5-5`, Linux. Each session ran headless in a new project under the
home folder after `python3 install.py --agent claude --project DIR`, with user settings and plugins left out
(`claude -p PROMPT --setting-sources project,local --strict-mcp-config`). No prompt mentioned caveman speech.
One session per row:

| Prompt asked for | Result |
|---|---|
| a Python TTL cache and retry helper, with comments | header, function, block and inline comments in caveman; docstrings, error messages, code and chat in normal English; `# type: ignore` directives untouched |
| a JavaScript rate limiter (comments not mentioned) | caveman comments, including JSDoc descriptions; JSDoc tags, error messages and chat normal |
| a Python slug function in a project with `.caveman.json` `{"enabled": false}` | normal comments |

From the first session:

```python
# Find sleep time before try number `attempt` (starts at 1). More fail, more wait.
```

Not tested: user-scope installation in a live session, interactive sessions, subagents, other models, and editing a
large existing codebase. Three short sessions are not a guarantee that a model always follows the rule.

To repeat it, use a project outside the temporary folder Claude Code uses for its own work: in our run, sessions
started there loaded no instruction files at all.

## Agents

| Agent (`--agent`) | Installs skill | Turned on by |
|---|---|---|
| `claude` | yes | rules file (live-tested, project scope) |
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
