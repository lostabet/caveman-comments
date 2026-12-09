# Live re-check after the clarity update

## What
A clean install into a new project made Claude Code write caveman comments that keep the full message (for example `# Use clock that no go in reverse (time.monotonic).`), with no forced cave props. Chat, docstrings, error messages and code stayed normal. Uninstall left no installed files.

## Why
The skill text changed to "simplify the language, do not change the message". The change needed a live check.

## Verification
One headless session on 2026-12-08, recorded in `docs/COMPATIBILITY.md`, plus `verify.sh` (71 tests).

## Limitations
One session, one host, one model, project scope. Some comments still use jargon or drop a verb; the page says which.
