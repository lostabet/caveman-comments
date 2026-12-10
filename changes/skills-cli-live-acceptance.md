# Live tests of npx skills, the Claude Code plugin and Codex

## What
`npx skills add`, `list`, `update` and `remove` were tested from a local clone in project and user scope, together with `install.py`, and the Claude Code plugin was installed from a local marketplace. Fresh sessions ran on unfamiliar tasks: Claude Code with each install method, and Codex. Gemini CLI could not be tested: its account was refused. OpenAI Codex is now marked verified under WSL. Requests, generated files, chat replies and logs are in `docs/qa/standard-distribution/`.

## Why
The standard install methods replaced `install.py` as the recommended path. Their claims needed live evidence before release, and so did the claim that the skill works outside Claude Code.

## Verification
Both Claude sessions invoked the skill on their own, and Codex read it on its own. All three generated programs were re-run and worked. `tests/test_docs_standard_distribution.py` and `tests/test_website_alpha.py` now expect the Codex row and the six install-method rows. The full verify run passed.

## Limitations
One session per host and install method, one operating system. Installing and updating from GitHub, release downloads, macOS and native Windows are untested. `skills update` does not update a local-path install. Codex's documentation was thin, `Ug` was misused in `dupfind.js`, and props returned there. This is not creative approval.
