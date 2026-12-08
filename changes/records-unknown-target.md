# Unknown targets fail `restore`, `retire` and `purge`

## What
`restore`, `retire` and `purge` now exit 2 and change nothing when a named path or `--id` matches nothing.

A path matches nothing if no record is under it and it does not exist on disk. An id matches nothing if no record has
it. Each bad target is reported on stderr, nothing is printed on stdout, and the good targets in the same call are not
acted on. A deleted or renamed file with records is still a valid path. An existing path with no records, a repeated
restore of a retired record, and a call with no path or `--id` succeed as before. `docs/ARCHITECTURE.md`,
`docs/VARIANTS.md`, `SKILL.md` and the `preserve` reference say so.

## Why
A mistyped path or id printed an empty list and exited 0, which looks like success.

## Verification
`tests/test_records_unknown_target.py` was run first against the old code, where it failed. With the change the full
suite passes. It covers, for all three commands: mistyped relative and full paths, a folder name that is only the
start of a real one, unknown and partial ids, mixed good and bad targets leaving every file and record byte for byte,
deleted and renamed files, deleted folders, existing folders, a disabled project, no `.caveman` folder (none is
created), `--root` with the shell elsewhere, no `--root` from a sub folder, damaged records, and the existing refusals
for `..` and paths outside the root.

## Limitations
- A path that exists but has no records still prints an empty list and exits 0, so naming the wrong real file is not
  caught.
- A path and an `--id` that are each known but do not belong together select nothing and exit 0.
- The check and the change take the record lock one after the other, so another run could change the records in
  between.
