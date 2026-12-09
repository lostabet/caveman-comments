# Live re-check after the preservation update

## What
A clean install made Claude Code keep the why-explanation, the `time.sleep` real-time caveat and the type-checker purpose in its caveman comments. Chat, docstrings, errors and code stayed normal.

## Why
The skill text changed to "keep the whole message". The change needed a live check.

## Verification
One headless session on 2026-12-09, recorded in `docs/COMPATIBILITY.md`, plus `verify.sh`.

## Limitations
One session, one host, one model, project scope. Only the comments quoted on the page were compared with their meaning.
