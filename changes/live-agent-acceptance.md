# Live acceptance test with Claude Code

## What
Installing the skill into a clean project was enough for Claude Code to write caveman comments on ordinary requests, while chat, docstrings, code and error messages stayed normal. The opt-out file gave normal comments.

## Why
The product is behaviour in a live agent, which unit tests cannot show.

## Verification
Three headless sessions on 2026-12-08, recorded in `docs/COMPATIBILITY.md`, plus offline tests that run the installer from a clean copy of the repository.

## Limitations
One host, one model, project scope only. Other agents are instruction-only and untested live.
