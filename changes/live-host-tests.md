# Live agent trials

## What
Try the adapters in live Claude Code, Codex CLI and Antigravity CLI sessions and record the results in
`docs/COMPATIBILITY.md`. Replace the "never run live" statements with what was and was not seen.

## Why
Adapters tested only with constructed input may not work in the real host.

## Verification
Project installs on Linux. Hooks fired and their messages reached the agent in all three hosts. Chat text,
docstrings, error messages and existing comments stayed in plain English.

## Limitations
A few short tasks per host, headless mode. User scope, other hosts and other operating systems were not tried live.
A local 7B model ignored the system prompt.
