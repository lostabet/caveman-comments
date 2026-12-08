# Changelog

<!-- unreleased:start -->
- **Missing paths fail `check` and `scan`** (`cli-missing-path`): `check` and `scan` now exit 2 when a path named on the command line does not exist, and report each such path on stderr.
- **Command line tool and the six variants** (`cli`): `scripts/caveman.py` provides `scan`, `check`, `apply` (with `--dry-run`), `restore`, `retire`, `purge` and `status`, and honours `variant.json` and a project `.caveman.json`.
- **Project documentation** (`docs`): Add the README (Caveman voice with Plain English beside it), guides for variants, safety, privacy, compatibility and governance, and CONTRIBUTING, SECURITY and CODE_OF_CONDUCT.
- **Safe comment editing** (`edit`): Added `edit.apply`, which replaces comment bodies and refuses any change that breaks a code integrity rule.
- **CLI leaves no bytecode and passes over its own installed folder** (`fix-cli-own-files`): `caveman.py` no longer writes `__pycache__`, `scan` and `check` leave out the installed folder of the running skill, and `caveman.py --version` prints 0.1.0.
- **Fix installer edge defects** (`fix-installer-edges`): Uninstall now restores an otherwise unchanged hook config byte for byte, removes an added `"version": 1` and leaves no empty shared folder; `--python` is checked by running it, and `CLAUDE_CONFIG_DIR` is honoured.
- **Protect build marks, hidden notebook magic and block closers** (`fix-protect-conditional`): Conditional-compile comments, commented-out notebook magic and the closing comments of build blocks are now protected from rewriting.
- **Protect more comments that tools act on** (`fix-protect-functional`): Notebook cell marks, PowerShell script info, Sprockets directives, SQL migration marks, boot script headers, bundler comments and blog cut marks are now protected from rewriting.
- **Shell lexer no longer reports code or string text as a comment** (`fix-shell-lexer`): The shell lexer now refuses array subscripts and `case` words it cannot read with certainty, instead of reporting code or string text as a comment.
- **Shell lexer refuses `[[` where it cannot place it** (`fix-shell-test-opener`): The shell lexer now refuses a file when it cannot tell whether `[[`, `case` or `esac` is a key word, instead of reading it as plain text.
- **Property and adversarial tests for every language** (`fuzz`): Added seeded property and adversarial tests for all 11 lexed languages, and fixed a crash they found: a path holding a lone surrogate character is now refused instead of raising `UnicodeEncodeError`.
- **Right mode and root in hook messages for multi-root workspaces** (`hooks-multi-root-report`): Hook reports now name each finding's own `mode` when workspace roots differ, and the checker command in the rules text names the project with `--root`.
- **Host hooks** (`hooks`): Added `caveman.py hook EVENT --host HOST`: adapters that give the rules to an agent and check new or changed comments for Claude Code, Codex, Antigravity, Copilot and Cursor, with rules only for Devin (Windsurf) and Gemini CLI.
- **Installer for eight agent targets** (`installer`): `install.py` installs and uninstalls the skill for Antigravity, Claude Code, GitHub Copilot, Codex/ChatGPT, Cursor, Windsurf (Devin), Gemini CLI and generic/Ollama setups, in user (default) or project scope.
- **JavaScript, TypeScript and CSS lexer** (`lex-cfamily`): Comments can now be found in JavaScript, TypeScript and CSS files; files the lexer is unsure about are skipped.
- **Shell, YAML, TOML and PowerShell comment lexer** (`lex-hashmark`): Added comment finding for shell (sh, bash), YAML, TOML and PowerShell; a file with syntax the lexer cannot classify with certainty is refused with `LexError`.
- **HTML comment lexer** (`lex-html`): Added an HTML lexer that reports `<!-- -->` comments only and refuses files it cannot classify.
- **Lua and SQL comment lexer** (`lex-luasql`): Add a Lua and SQL comment lexer that refuses a file when it cannot be sure what is a comment.
- **Python lexer** (`lex-python`): Python lexer on the standard `tokenize` module: finds `#` comments with exact offsets; docstrings and strings are never comments.
- **Scripts with a `node` shebang are read as JavaScript** (`node-shebang`): Files with no extension whose shebang runs `node` or `nodejs` are now scanned and checked as JavaScript by the CLI and hooks.
- **Keep titled notebook cell markers** (`protect-cell-markers`): Python comments that start with `%%`, such as `# %% Load data` or `# %%% Sub step`, are now protected: `scan` does not list them and `apply` refuses to change them.
- **Keep Emacs Local Variables blocks** (`protect-local-variables`): Comments from an Emacs `Local Variables:` line to its `End:` line are now protected, or to the end of the file if `End:` is missing.
- **Keep short marker comments that tools read** (`protect-lone-markers`): Comments such as `<!-- more -->`, `<!--sse-->`, `<!--/sse-->`, `<!-- endinject -->` and `vale off`/`vale on` are now protected, so a rewrite cannot change them.
- **Protect more tool markers** (`protect-more-markers`): Comments holding `nopep8` or `noreorder`, and HTML comments that are exactly `truncate`, `nextpage`, `toc` or `tocstop`, are now protected as tool directives and are no longer rewritten.
- **Protect no-commit markers** (`protect-no-commit-markers`): Comments that hold `DO NOT SUBMIT`, `DO NOT MERGE`, `DO NOT COMMIT` or `NOCOMMIT` are now kept as markers and are never rewritten.
- **Protected comments** (`protect`): Added `protect.reason`, which says why a comment must not be rewritten: licences, shebang and encoding lines, tool directives, doc tags, generated-code markers, source maps, URLs, markers, commented-out code and unclear cases.
- **Unknown targets fail `restore`, `retire` and `purge`** (`records-unknown-target`): `restore`, `retire` and `purge` now exit 2 and change nothing when a named path or `--id` matches nothing.
- **Safe file reads and writes inside a project** (`repo`): Added `repo.read` and `repo.write`, which refuse path traversal, links, non-regular and oversized files, git-ignored, vendored, build and generated files, and replace a file atomically only if it has not changed.
- **Shebang scripts are matched by the program they run** (`shebang-interpreter-name`): Shell and Python scripts with no extension are now recognised only by the name of the program the shebang runs, so a folder or argument called `sh` or `python` no longer makes another language's script count as one.
- **Skill instructions for the six variants** (`skill-text`): `skill/caveman-comments/SKILL.md` and `references/` tell any coding agent how to write and rewrite caveman comments under each of the six variants.
- **Preserve, restore, retire and purge original comments** (`store`): Added `store`: comment edits can keep their original text in local records (`.caveman/originals.json`) and be restored, retired or purged later, with or without git.
- **Website** (`website`): A GitHub Pages site in `site/` explains the benefits, usage and install steps for each agent, with a Plain English / Caveman switch.
- **Word checker** (`words`): Added `words.check`, which reports comment words that break the strict or practical rules, using the CMU Pronouncing Dictionary and a technical term list.
<!-- unreleased:end -->
