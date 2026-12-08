# Missing paths fail `check` and `scan`

## What
`check` and `scan` now exit 2 when a path named on the command line does not exist, and report each such path on stderr.

The other paths are still processed and reported. `scan` keeps its JSON shape and lists the missing path under
`skipped`, as it was typed, with the reason `this path does not exist`. Exit code 2 wins over exit code 1 when there
are also violations. The exit code rules in `docs/ARCHITECTURE.md` and `SKILL.md` say so.

## Why
A mistyped path was only listed as skipped and `check` exited 0, which looks like a clean result.

## Verification
New tests in `tests/test_cli_missing_path.py` cover a missing file and folder, missing paths mixed with files that
have violations, a dangling symlink, a path below a dangling symlink, paths read from `--root` and from the current
folder, existing files that are skipped, a file lost during a folder walk, and a disabled project. The full verify
run passes: 636 tests, 3 skipped.

One existing test in `tests/test_cli.py` changed. It now expects exit code 2 for its missing file, and creates the
outside-root file it names, which did not exist before.

## Limitations
- A dangling symlink named on the command line counts as existing: links are not followed, so it is skipped as a
  link and the exit code stays 0.
- The handling of a name that Windows cannot hold, such as an unexpanded `*.py`, was tested only with a simulated
  error, not on Windows.
- `restore`, `retire` and `purge` are unchanged.
