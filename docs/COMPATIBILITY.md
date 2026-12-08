# Compatibility

## Read this first

Install paths and hook formats come from vendor documentation, recorded with sources and dates in
[HOSTS.md](HOSTS.md). Vendors change these things.

**Claude Code, Codex CLI and Antigravity CLI were tried in live sessions** (table below). Other adapters have not been run inside a live agent:
treat their rows as "expected", not "proven".

## Live sessions

Run on 2026-12-08, Linux, project scope, one or a few short tasks each. This shows the wiring works; it does not show
that a model always follows the style.

| Host | Version | Seen working | Not tried |
|---|---|---|---|
| Claude Code (headless) | 2.1.339 | rules at start and on resume, rules for a subagent, check after `Write` and `Edit`, `warn`, `strict` | interactive UI, user scope |
| Codex CLI (`exec`) | 0.166.0 | rules at start, check after `apply_patch`, `warn` | the `/hooks` approval screen (skipped with `--dangerously-bypass-hook-trust`), subagents, `strict` |
| Antigravity CLI (`agy -p`) | 1.5.23 | rules at start, check after `write_file`, warning at the next step | the desktop app and IDE, `edit_file`, subagents, `strict` |
| Ollama, `qwen2.5-coder:7b` | 0.40.10 | nothing: the model **ignored** the system prompt | other models |

In the same sessions, chat replies, docstrings, error messages and existing comments stayed in normal English. With
`warn`, an agent told to keep a comment word for word kept it and said so. `strict` reports a comment once, so an
agent that is told to keep it can still finish.

Gemini CLI could not be tried: its sign-in tier is no longer served. Copilot, Cursor and Windsurf were not installed.

## Agents

| Agent (`--agent`) | Installs skill | Rules at start | Check of new comments |
|---|---|---|---|
| `claude` | yes | hook and rules file | after `Write` and `Edit` |
| `codex` (`chatgpt`) | yes | hook and `AGENTS.md` | after `apply_patch`; hooks need your approval in `/hooks` |
| `antigravity` | yes | hook and rules file | after edits, reported at the next step |
| `copilot` | yes | hook and instructions file | after edits, git projects only; VS Code: treat as instruction only |
| `cursor` | yes | hook; rules file in project scope, text to paste in user scope | after edits, warns only |
| `windsurf` (`devin`) | yes | hook and rules file | instruction only |
| `gemini` | yes | hook and `GEMINI.md` | instruction only |
| `generic` (`ollama`) | yes, with a system prompt file | you paste the prompt | you run `caveman.py check` |

"Instruction only" means the agent is asked to run the checker itself. Details, including what `strict` enforcement
does per host: [HOOKS.md](HOOKS.md). Paths: [INSTALL.md](INSTALL.md).

On Windows, hooks are not set up for Codex, Gemini CLI or Devin. Gemini CLI's consumer service has ended
([HOSTS.md](HOSTS.md), section 7).

How well a given model follows the style is not measured. Small local models may do poorly or not at all; the checker
still reports the words.

## Python and operating systems

Python 3.9 or newer, standard library only. Development testing was on Linux. CI runs the tests on Linux, macOS and Windows, and on Linux with
Python 3.9; see the repository's Actions page for current results. Live agent sessions were run on Linux only. Shell files are not rewritten or restored with the macOS system `bash` (3.2), or where no `bash` is found on `PATH`; a newer `bash` earlier on `PATH` is used. `scan`, `check` and hooks do not need `bash` ([SAFETY.md](SAFETY.md)). On Windows a rewrite is refused while another program holds the file open. Parts of the safety rules (file owner
and mode checks, extended attributes) work differently or less fully outside Linux.

## Source languages

| Language | File names | Notes |
|---|---|---|
| JavaScript, TypeScript | `.js .mjs .cjs .ts .mts .cts`, `node` or `nodejs` shebang (JavaScript) | no JSX or TSX; a shebang counts only in a file with no extension; [lex-cfamily.md](lex-cfamily.md) |
| CSS | `.css` | |
| Python | `.py .pyi`, `python` or `pythonw` shebang, with or without a version such as `3` or `3.12` | must parse with the Python running the tool; docstrings are never touched; a shebang counts only in a file with no extension |
| Shell | `.sh .bash`, `sh` or `bash` shebang | no Zsh, Dash or other shells; a shebang counts only in a file with no extension; rewriting needs a `bash` that can pretty-print |
| YAML, TOML | `.yml .yaml .toml` | |
| PowerShell | `.ps1 .psm1 .psd1` | |
| Lua | `.lua` | standard Lua only |
| SQL | `.sql` | dialect unknown, so many dialect-specific constructs cause a skip |
| HTML | `.html .htm` | `<!-- -->` only, not comments inside `script` or `style`; [lex-html.md](lex-html.md) |

For a file with no extension, only the name of the program the shebang runs counts: the last part of the first path,
or of the first word after `env`. Folder names and arguments are ignored. After `env`, only `-S`, `--split-string`,
`-i`, `--ignore-environment` and `NAME=value` words are passed over; any other option leaves the language unknown, as
does any other program name.

A file with a construct the lexer is not sure about is skipped as a whole. Files must be UTF-8 and at most 1 MiB.

## Human languages

English only.
