## Summary

`Ug` is often used wrongly. The rule in `skills/caveman-comments/SKILL.md` says:

> Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. [...] Do
> not use Ug as the narrator or when simply describing what the code does.

Live sessions keep using `Ug` for the person who runs the tool, or in sentences that only describe what someone can
see or do. Two counted cases:

| Run | File(s) | Lines with `Ug` | Correct | Wrong |
|---|---|---|---|---|
| `0.1.0-alpha.1` acceptance test (Claude Code) | `intervals.py`, `RomanNumerals.java`, `hexdump.c`, `Makefile` | 21 | 17 | **4** |
| Standard distribution test (Claude Code, `npx skills add`) | `dupfind.js` | 12 | 4 | **8** |

A third run (documentation-first, Phase 9 of `docs/QA_HISTORY.md`) found the same misuse in `app.js`, `index.html` and
the shell script, but those uses were not all counted.

## Environment

Claude Code 2.1.339, Linux under WSL2, 2026-12-10. Each session had its own empty `HOME`, only the installed skill, and
a request that did not mention comments, caveman speech, `Ug` or the skill. One session per file.

## Steps to reproduce

1. Install the skill in a clean project (`npx skills add lostabet/caveman-comments`).
2. Send one of the stored requests, for example
   [`docs/qa/standard-distribution/01-claude-npx-request.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/01-claude-npx-request.txt).
3. List every line that contains `Ug` and check each one against the rule above.

## Evidence: `dupfind.js`, 8 of 12 wrong

Complete file:
[`docs/qa/standard-distribution/01-dupfind.js.txt`](https://github.com/lostabet/caveman-comments/blob/main/docs/qa/standard-distribution/01-dupfind.js.txt).

Wrong. These use `Ug` for the tool's user, or describe instead of instructing:

| Line | Text |
|---|---|
| 7 | `Print each pile of twin files so Ug can look and decide what to smash.` |
| 20 | `DIR start dir. If Ug give none, use "." (current dir).` |
| 30 | `2  Ug give bad arguments.` |
| 45 | `Output goes to stdout. Warnings go to stderr, so Ug can pipe output clean.` |
| 55 | `Help text. Show when Ug ask with --help or give bad args.` |
| 68 | `go on but Ug still know something got skipped.` |
| 266 | `group count and bytes Ug could free by keeping only` |
| 273 | `if Ug point straight at symlink to dir, Ug clearly want that dir.` |

Correct. These instruct the reader:

| Line | Text |
|---|---|
| 23 | `Ug use --min-size 1` |
| 40 | `Ug beware.` |
| 216 | `If Ug want speed, Ug add small worker pool here.` |
| 222 | `Ug run on quiet dirs for trust-worthy answer.` |

The 8-of-12 count is the one recorded in `docs/COMPATIBILITY.md`. The line-by-line split above is the reading behind it.

## Evidence: `0.1.0-alpha.1` acceptance test, 4 of 21 wrong

Complete files:
[`docs/qa/alpha-acceptance/`](https://github.com/lostabet/caveman-comments/tree/main/docs/qa/alpha-acceptance). The four wrong uses recorded in
`docs/COMPATIBILITY.md`:

| File | Line | Text | Problem |
|---|---|---|---|
| `01-intervals.py.txt` | 59 | `Default work day window used by the command line tool when Ug no give` (`--start or --end`) | the tool's user |
| `03-hexdump.c.txt` | 4 | `This small tool show bytes of a file as hex, so Ug can see what is` (`really in there`) | the tool's user |
| `03-hexdump.c.txt` | 188 | `hexdump, so Ug can see the total byte count at a glance.` | the tool's user |
| `02-RomanNumerals.java.txt` | 103-104 | `so Ug no need to add new rule by hand if Ug find new bad string.` | describes, does not instruct |

`Ug` was never used as the narrator in these runs.

## Expected

`Ug` only where the comment tells the reader of the code to do, check or avoid something. The tool's user should be
called `user`, `caller` or similar, and descriptions should not use `Ug`.

## Acceptance criteria

- Across fresh sessions on at least three new requests, every line with `Ug` is listed and classified, and none uses
  `Ug` for the tool's user or in a plain description.
- The classification is stored with the complete outputs under `docs/qa/`.
- Done only when the Product Owner accepts the classification. A count with wrong uses left in is a fail, not a
  pass with notes.

## Limits of this report

One model family (Claude Code) on these files. The convention was first verified on only five comments (Test 11 in
`docs/QA_HISTORY.md`). These counts do not give a rate, and the cause (rule wording, examples or model) is not tested.
