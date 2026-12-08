<!-- generated from the records in changes/: do not edit -->
# Feature inventory

Implemented means merged with passing offline unit tests.

| Feature | Area | Status | Description | Record |
|---|---|---|---|---|
| `words` | feature | implemented | words.check per docs/LANGUAGE.md, word list from CMUdict, terms.txt | [change](../changes/words.md) |
| `lex-cfamily` | feature | implemented | JavaScript, TypeScript, CSS lexer; refuse when unsure | [change](../changes/lex-cfamily.md) |
| `lex-python` | feature | implemented | Python lexer on tokenize; docstrings are not comments | [change](../changes/lex-python.md) |
| `lex-hashmark` | feature | implemented | Shell, YAML, TOML, PowerShell lexer | [change](../changes/lex-hashmark.md) |
| `lex-luasql` | feature | implemented | Lua and SQL lexer | [change](../changes/lex-luasql.md) |
| `lex-html` | feature | implemented | HTML comment lexer | [change](../changes/lex-html.md) |
| `protect` | feature | implemented | protect.reason: licences, directives, annotations, doc tags, markers, commented-out code, when unsure | [change](../changes/protect.md) |
| `edit` | feature | implemented | edit.apply with every integrity rule in docs/ARCHITECTURE.md | [change](../changes/edit.md) |
| `repo` | feature | implemented | repo.read/write boundaries | [change](../changes/repo.md) |
| `store` | feature | implemented | Preserve, restore, retire, purge | [change](../changes/store.md) |
| `cli` | feature | implemented | scripts/caveman.py: scan, check, apply, restore, retire, purge, status; variants | [change](../changes/cli.md) |
| `hooks` | feature | implemented | Host hook adapters so rules apply and new comments are checked (prioritizing Antigravity, Claude Code, Copilot, Codex; plus Cursor, Windsurf, Gemini CLI) | [change](../changes/hooks.md) |
| `skill-text` | feature | implemented | SKILL.md and references for six variants | [change](../changes/skill-text.md) |
| `installer` | feature | implemented | install.py: variant (default practical+leave), agent, scope, uninstall for Antigravity, Claude Code, GitHub Copilot, Codex/ChatGPT, Cursor, Windsurf, Gemini CLI, Ollama/Generic | [change](../changes/installer.md) |
| `fuzz` | feature | implemented | Property and adversarial tests for integrity, boundaries, every language | [change](../changes/fuzz.md) |
| `docs` | feature | implemented | README, install, variants, safety, privacy, compatibility, governance, THIRD_PARTY_NOTICES.md (CMUdict), CONTRIBUTING.md, SECURITY.md, Caveman and Plain English | [change](../changes/docs.md) |
| `website` | feature | implemented | GitHub Pages site explaining benefits, usage, and install per agent with Caveman / Plain English switch | [change](../changes/website.md) |
| `protect-lone-markers` | bug | implemented | Protect short marker comments that other tools read | [change](../changes/protect-lone-markers.md) |
| `cli-missing-path` | bug | implemented | `check` and `scan` exit 2 when a named path does not exist | [change](../changes/cli-missing-path.md) |
| `node-shebang` | feature | implemented | Recognise extensionless scripts with a `node` shebang as JavaScript | [change](../changes/node-shebang.md) |
| `records-unknown-target` | feature | implemented | `restore`, `retire` and `purge` exit 2 when a named path or id matches nothing | [change](../changes/records-unknown-target.md) |
| `shebang-interpreter-name` | feature | implemented | Pick the language of an extensionless script from the interpreter its shebang runs | [change](../changes/shebang-interpreter-name.md) |
| `protect-more-markers` | feature | implemented | Protect more tool markers, such as `nopep8` and HTML `toc` comments | [change](../changes/protect-more-markers.md) |
| `protect-cell-markers` | feature | implemented | Protect titled notebook cell markers such as `# %% Load data` | [change](../changes/protect-cell-markers.md) |
| `protect-local-variables` | feature | implemented | Keep a whole Emacs `Local Variables:` block unchanged | [change](../changes/protect-local-variables.md) |
| `protect-no-commit-markers` | feature | implemented | Protect `DO NOT SUBMIT`, `DO NOT MERGE` and `NOCOMMIT` comments | [change](../changes/protect-no-commit-markers.md) |
| `hooks-multi-root-report` | feature | implemented | Correct hook messages in multi-root workspaces | [change](../changes/hooks-multi-root-report.md) |
| `fix-shell-lexer` | fix | implemented | Shell lexer must not report code or string text as a comment (array subscripts; `case` inside `$(`) | [change](../changes/fix-shell-lexer.md) |
| `fix-protect-functional` | fix | implemented | Protect functional comments an independent review found rewritable | [change](../changes/fix-protect-functional.md) |
| `fix-cli-own-files` | fix | implemented | CLI writes no bytecode and never scans its own installed folder | [change](../changes/fix-cli-own-files.md) |
| `fix-installer-edges` | fix | implemented | Installer edge defects from independent review | [change](../changes/fix-installer-edges.md) |
| `fix-shell-test-opener` | fix | implemented | Shell lexer refuses `[[` in spots it cannot classify | [change](../changes/fix-shell-test-opener.md) |
| `fix-protect-conditional` | fix | implemented | Protect conditional-compile, commented notebook magic and block end markers | [change](../changes/fix-protect-conditional.md) |
| `fix-shell-code-compare` | fix | implemented | Refuse a shell edit unless bash parses old and new files to the same code | [change](../changes/fix-shell-code-compare.md) |
| `fix-shell-round-three` | fix | implemented | Shell lexer refuses seven constructs where string, pattern or heredoc text was read as a comment | [change](../changes/fix-shell-round-three.md) |
| `fix-shell-fail-closed` | fix | implemented | Shell rewrites fail closed unless bash confirms the code is unchanged | [change](../changes/fix-shell-fail-closed.md) |
| `fix-shell-self-read` | fix | implemented | Refuse more scripts that read their own comments, and state the limit honestly | [change](../changes/fix-shell-self-read.md) |

37 implemented, 0 planned.
