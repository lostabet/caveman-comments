# Command line tool and the six variants

## What
`scripts/caveman.py` provides `scan`, `check`, `apply` (with `--dry-run`), `restore`, `retire`, `purge` and `status`, and honours `variant.json` and a project `.caveman.json`.

- Six variants: `practical` or `strict`, each with `leave`, `convert` or `preserve`. `leave` never rewrites existing comments.
- `apply` takes the file hash and comment indexes from `scan`, checks every file before writing any, and checks new text against the word rules.
- Files that cannot be lexed or worked on are skipped with the reason.
- New library modules `cave/config.py` and `cave/survey.py`. `store` gained `preview` and an `expect` argument.

## Why
Agents of any kind need one portable entry point that enforces the safety rules, whatever the agent itself decides to do.

## Verification
`tests/test_cli.py` covers each command, all six variants, project overrides and disabling, bad config and edits files, stale scans, refusals that leave files untouched, dry runs, a write failing part way, preservation round trips, and one run of the script from a copied skill folder with its own `variant.json`. Tested on Linux only.

## Limitations
- `hook EVENT` is not implemented.
- `apply` is all-or-nothing only up to the first write. If a later write fails (for example a file changed meanwhile), earlier files stay rewritten and are listed; under `convert` their old text is not kept.
- `purge`, `retire` and `restore` with no path or `--id` act on every record, without asking.
- Identifiers outside Python are found by pattern, not by parsing.
- Walking a folder runs `git` once or more per source file, and lists each ignored source file as skipped.
