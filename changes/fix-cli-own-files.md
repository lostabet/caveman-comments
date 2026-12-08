# CLI leaves no bytecode and passes over its own installed folder

## What
`caveman.py` no longer writes `__pycache__`, `scan` and `check` leave out the installed folder of the running skill, and `caveman.py --version` prints 0.1.0.

## Why
In a project install, a hook run wrote `__pycache__` into the user's repository, and `check .` reported the skill's
own files under `.claude/skills` or `.agents/skills`.

## Verification
`tests/test_fix_cli_own_files.py` runs the script as a separate process:

- After a project install, a `session-start` hook, `status`, `scan`, `check` and `--version` leave no `__pycache__`.
- `scan .` and `check .` leave out the running skill for the `claude`, `codex` and `generic` project installs and for
  a folder copied by hand into `.agents/skills`. Paths named at or inside it are listed as skipped.
- Another skill beside it is still checked. A copy laid out as in this repository (`skill/caveman-comments`) is checked.
- Every `.py` comment in the repository that may be rewritten passes the strict word rules. Three older comments that
  failed (two in `lex/hashmark.py`, one in `tests/test_fix_shell_lexer.py`) were reworded.

One assertion in `tests/test_installer.py` expected a CLI run to leave `__pycache__`. It now asserts that the run
leaves none, then compiles the files itself, so removal of `.pyc` files by uninstall is still tested.

## Limitations
- The folder counts as installed only if its parent is named `skills` or it holds `.install.json`.
- With two copies in one project (for example `.claude/skills` and `.agents/skills`), only the running one is left out.
- Hooks and `apply` do not use this rule.
- Only `caveman.py` turns bytecode off. Other tools that import `cave` may still write it.
