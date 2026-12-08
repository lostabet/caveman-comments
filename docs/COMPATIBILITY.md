# Compatibility

## Read this first

**Nothing here has been run inside a live agent.** Install paths and hook formats come from vendor documentation,
recorded with sources and dates in [HOSTS.md](HOSTS.md), and were tested with constructed input. Vendors change these
things. Treat every row below as "expected", not "proven".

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

How well a given model follows the style is untested. Small local models may do poorly; the checker still reports the
words.

## Python and operating systems

Python 3.9 or newer, standard library only. Development testing was on Linux. The repository's CI configuration lists
Linux, macOS and Windows; this page makes no claim about the result of any run. Parts of the safety rules (file owner
and mode checks, extended attributes) work differently or less fully outside Linux.

## Source languages

| Language | File names | Notes |
|---|---|---|
| JavaScript, TypeScript | `.js .mjs .cjs .ts .mts .cts`, `node` or `nodejs` shebang (JavaScript) | no JSX or TSX; a shebang counts only in a file with no extension; [lex-cfamily.md](lex-cfamily.md) |
| CSS | `.css` | |
| Python | `.py .pyi`, `python` or `pythonw` shebang, with or without a version such as `3` or `3.12` | must parse with the Python running the tool; docstrings are never touched; a shebang counts only in a file with no extension |
| Shell | `.sh .bash`, `sh` or `bash` shebang | no Zsh, Dash or other shells; a shebang counts only in a file with no extension |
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
