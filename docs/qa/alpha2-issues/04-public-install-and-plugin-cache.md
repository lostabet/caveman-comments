## Summary

Two install problems for a public user:

1. **No-credentials install is not verified.** After the merge to `main`, installing from GitHub worked, but the
   Claude Code plugin marketplace was cloned over SSH using the test machine's own GitHub SSH setup. A machine with no
   GitHub credentials (no SSH key, no token, not logged in to `gh`) was not tested. Since the repository is public,
   every install method should work there without any credentials.
2. **The plugin copies the whole repository into the plugin cache, and the cache stays after uninstall.** The
   marketplace entry uses `"source": "./"`, so docs, tests, change records and history are copied, not just
   `skills/caveman-comments/`.

## Environment

Claude Code 2.1.339, `skills` CLI through `npx --yes`, Node 24.22.0, Linux under WSL2, 2026-12-10. Each run had its own
empty `HOME`, with one login file copied in for the CLI and deleted afterwards.

## Steps to reproduce

Plugin cache:

1. In an empty `HOME`, run `claude plugin marketplace add lostabet/caveman-comments`.
2. Run `claude plugin install caveman-comments@caveman-comments`.
3. List `$HOME/.claude/plugins/cache/caveman-comments/`. It holds the whole repository at `0.1.0-alpha.1`.
4. Run `claude plugin uninstall caveman-comments@caveman-comments` and
   `claude plugin marketplace remove caveman-comments`. List the cache again: it is still there.

No-credentials install:

1. Use a machine or container with no GitHub SSH key, no `gh` login and no Git credential helper.
2. Run every install method in `docs/INSTALL.md` that reaches GitHub: `npx skills add lostabet/caveman-comments`, the
   plugin marketplace, the release archive and `git clone` over HTTPS.
3. Record whether each one works and whether any prompt asks for a password or key.

## Evidence

- Plugin log, local marketplace:
  [`docs/qa/standard-distribution/claude-plugin-log.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/claude-plugin-log.txt).
  The listing
  of `home/.claude/plugins/cache/caveman-comments/caveman-comments/0.1.0-alpha.1/` includes `CHANGELOG.md`,
  `DEVELOPMENT_HISTORY.md`, `changes/` and more.
- Install from GitHub:
  [`docs/qa/standard-distribution/from-github-log.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/from-github-log.txt).
  `docs/COMPATIBILITY.md` records: "The marketplace was cloned over SSH, which used this machine's GitHub SSH setup; a
  machine without one was not tested."
- `.claude-plugin/marketplace.json` sets `"source": "./"`.

## Expected

- Every documented install method works on a clean machine with no GitHub credentials.
- The plugin delivers only what it needs (the skill and its manifest), or the docs say plainly what is copied.
- The docs say where the cache is and how to remove it, if the host keeps it after uninstall.

## Acceptance criteria

- A recorded run of each method on a machine with no credentials, with the log stored under `docs/qa/`.
- A recorded plugin install showing what is in the cache after the change, and what is left after uninstall.
- `docs/INSTALL.md` and `docs/COMPATIBILITY.md` updated to match what was observed. Any method that was not tested
  is marked "not verified".

## Limits of this report

Whether the plugin cache staying after uninstall is the host's normal behaviour, and whether it can be changed from
this repository, is not known. Only Linux was tested.
