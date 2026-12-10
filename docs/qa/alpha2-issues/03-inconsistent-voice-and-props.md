## Summary

The caveman voice is not consistent across sessions, files or agents, and cave props return in several runs. The same
skill text gives strong voice in one file and near-plain English in another. Props such as `rock` and `cave` appear
where the plain word was clear. The product promise is a recognizable voice every time the skill is used. One good
session does not meet that promise.

## Environment

Claude Code 2.1.339 and Codex CLI 0.166.0, Linux under WSL2, 2026-12-10. Fresh sessions, each with its own empty
`HOME` and only the installed skill. The requests did not mention comments, caveman speech or the skill.

## Steps to reproduce

1. Install the skill in a clean project.
2. Send two or more of the stored requests (for example the ones in
   [`docs/qa/alpha-acceptance/`](https://github.com/lostabet/caveman-comments/tree/main/docs/qa/alpha-acceptance) and
   [`docs/qa/standard-distribution/`](https://github.com/lostabet/caveman-comments/tree/main/docs/qa/standard-distribution))
   in separate fresh sessions, on more than one agent if
   you can.
3. Compare the voice across the files, and search the comments for props (`rock`, `cave`, `fire`, `meat`).

## Evidence: recurring props

Every line below is quoted from the stored outputs:

| Run | File | Line | Text |
|---|---|---|---|
| Documentation-first (Phase 9) | `docs/qa/documentation-first/01-rotate_backups.sh.txt` | 5 | `# WHAT THIS ROCK DO:` |
| Documentation-first (Phase 9) | `docs/qa/documentation-first/03-semver.py.txt` | 7 | `No outside rocks needed.` |
| `0.1.0-alpha.1` acceptance (Phase 10) | `docs/qa/alpha-acceptance/02-RomanNumerals.java.txt` | 2 | `RomanNumerals: rock that turn plain number into Roman mark ...` |
| Standard distribution (Phase 11) | `docs/qa/standard-distribution/01-dupfind.js.txt` | 3 | `dupfind.js — find twin files in cave.` |
| Standard distribution (Phase 11) | `docs/qa/standard-distribution/01-dupfind.js.txt` | 38 | `One bad rock no stop whole hunt.` |

The current skill text (Option F) has no rule against props. The earlier anti-prop rule was removed on purpose (see
Test 5 in `docs/QA_HISTORY.md`: it stopped props but flattened the voice).

## Evidence: uneven voice

- `0.1.0-alpha.1` acceptance: the Java Javadoc is the most caveman (`Turn Roman string back into int, and say no to bad
  form.`). The C file is close to plain English in places (`Print the short usage line to stream out.`).
- Phase 8: the humour was mild across all three files.
- Codex (`cron_next.py`): short, clipped English (`Star span whole field. A step starts at the span's low end.`), with
  little recognizable personality.
- The earlier controlled translation (section C of `docs/QA_HISTORY.md`) graded voice as "Thin" or "Weak" on most of
  15 comments.

## Expected

- The same recognizable, funny caveman voice in every file, session and agent, at a similar strength.
- No props that replace or decorate a clear plain word.
- Meaning, accuracy and documentation depth unchanged (they rank above personality in the skill's priority order).

## Acceptance criteria

- A set of at least three fresh sessions, on at least two agents where available, with complete outputs stored under
  `docs/qa/`.
- No props in any of them, and the Creative Director judges the voice to be consistent across all of them.
- Consistency is a requirement. One strong session next to a flat one is a fail.

## Limits of this report

The outputs come from a few sessions per run. "Strength of voice" is a reading by a person, not a measurement. Any fix
to the skill text needs the Creative Director's decision, because earlier rules against props flattened the voice
(Test 5).
