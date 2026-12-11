## Summary

In the first live Codex session, the skill was loaded but the documentation-first standard was only partly met.
`cron_next.py` (154 lines) has a three-line module docstring, one- to five-line function docstrings and two inline
comments. The skill asks for documentation that lets a developer who does not know the project understand, maintain,
troubleshoot and change the code.

## Environment

- Host: Codex CLI 0.166.0, Linux under WSL2, 2026-12-10.
- Install: `npx skills add` from a local clone, project scope, in an empty `HOME`. The skill files are the same as in
  `0.1.0-alpha.1`.
- One session. The request did not mention comments, documentation, caveman speech, `Ug` or the skill.

## Steps to reproduce

1. In an empty project, run `npx skills add lostabet/caveman-comments` and select Codex.
2. Start a Codex session and send the exact request in
   [`docs/qa/standard-distribution/03-codex-npx-request.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/03-codex-npx-request.txt): a
   five-field cron parser with a small command-line interface.
3. Read the generated file against the "Documentation first" section of `skills/caveman-comments/SKILL.md`.

## Evidence

- Complete output:
  [`docs/qa/standard-distribution/03-cron_next.py.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/03-cron_next.py.txt).
- Chat reply:
  [`03-codex-npx-chat.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/03-codex-npx-chat.txt).
  Re-run of the program:
  [`03-codex-npx-verification.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/03-codex-npx-verification.txt).
- Codex read `.agents/skills/caveman-comments/SKILL.md` on its own, so this is not an activation failure. The code ran
  correctly. The defect is the depth of the documentation.
- The whole module header:

  ```python
  """Find next runs for five-field cron with Python standard library.

  Ug call next_runs with cron text, a datetime, and run count. Ug run
  python3 cron_next.py --help for command-line use.
  """
  ```

- Missing, compared with the skill's own list of what good documentation covers:
  - The file header gives no responsibilities, limits or examples. It does not say that the time zone comes from
    `after`, that seconds are dropped, or which cron features are not supported (`@daily`, `L`, `W`, `?`, `#`).
  - `_parse_field` does not describe its parameters (`names`, `minimum`, `maximum`) or its return value.
  - The line in `next_runs` that folds day-of-week `7` into `0` (Sunday) has no comment.
  - Nothing explains why `_times_on_day` needs separate paths for fixed-offset and named time zones.
  - `main` does not document its exit codes. `argparse` exits with 2 on bad input, and that is not stated.
- Done well: the cron OR rule, the daylight-saving handling and the 400-year search limit (`146097` days) are
  explained.

## Expected

Documentation as thorough as the two Claude Code files from the same test (`dupfind.js` and `markdown_toc.py`), which
cover purpose, usage, exit codes, limits and dependencies.

## Acceptance criteria

- A fresh Codex session on a request that does not mention comments produces documentation that covers the file,
  function, constant and error-handling items in `SKILL.md`, as far as they apply.
- At least one session per request type, with the complete output stored under `docs/qa/` and read by a person.
- Done only when the Product Owner reads the complete output and accepts it. Passing unit tests are not enough.

## Limits of this report

This is one session, one request, one model setting. It does not show how often Codex writes thin documentation, or
why. It is possible that Codex weighs its own built-in guidance above the skill text. That cause is not tested.
