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

## Live re-check after the clarity update

2026-12-08, same host and model, after the skill text gained the rule "simplify the language, do not change the message"
and the ban on forced cave props. A clean project under the home folder, `python3 install.py install --agent claude
--scope project --project DIR`, then one headless session (`claude -p PROMPT --setting-sources project,local
--strict-mcp-config`). The prompt asked for a sliding-window rate limiter with `SlidingWindowLimiter`, a `rate_limited`
decorator, and file, function, block and inline comments. It said "Use a monotonic clock." It did not mention caveman
speech. Uninstall afterwards removed every installed file and left only the generated `rate_limiter.py`.

Result: comments in caveman speech; chat, docstrings, error messages and code in normal English; `# type: ignore` left
alone. No `rock`, `cave`, `fire` or `meat` appeared, and `thread`, `lock` and `clock` stayed as they are. Lines
from the output:

```python
# Use clock that no go in reverse (time.monotonic). Wall clock can jump. That break count.
# Check and take under lock. Sleep without lock so other threads not stuck.
# Throw out call times too old to count. Caller must hold `_lock`.
```

Weak spots, kept on purpose: the first header line still reads `Sliding-window rate limiter.`, which is jargon in
normal words, and `Safe for many threads.` drops the verb. One session is a spot check, not proof.

## Live re-check after the preservation update

2026-12-09, same host and model, after the skill text gained "Keep the whole message" (keep why-explanations,
operational caveats and purpose). A clean project under the home folder, project-scope install, one headless session
with the same flags as above. The prompt asked for a `SlidingWindowLimiter` with an injectable clock and a
`rate_limited` decorator that keeps the signature for type tools such as mypy, with file, function, block and inline comments, and
said not to run anything. It did not mention caveman speech.

Result: comments in caveman speech; chat, docstrings, error messages and code in normal English. Lines from the output:

```python
# Note: default `sleep` is time.sleep. It use real time. Even if you give
# own clock. So tests that block must pass fake `sleep` too, else test
# wait for real.
# Use ParamSpec `P` and TypeVar `R`. Keep signature. mypy and pyright still
# need it to check args and return type of wrapped func.
```

The real-time caveat and the mypy purpose both survived. Not checked line by line: all other comments in the file
(about 40). One session is a spot check, not proof.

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
