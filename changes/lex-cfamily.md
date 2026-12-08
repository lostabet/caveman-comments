# JavaScript, TypeScript and CSS lexer

## What
Comments can now be found in JavaScript, TypeScript and CSS files; files the lexer is unsure about are skipped.

Strings, nested template literals, regex literals, hashbang lines, CRLF and unquoted CSS `url()` are handled.
Details and the full list of refusals are in `docs/lex-cfamily.md`.

## Why
Treating code as a comment would let a rewrite change the program, so doubtful syntax is refused.

## Verification
`tests/test_lex_cfamily.py` passes under the project verify run. It covers comment marks inside strings,
templates, regexes and `url()`, regex versus division, JSX refusal, unterminated constructs, line endings,
a large input, random junk input, and random mixes of snippets with known comments.
The lexer was not compared against a reference parser or run over a corpus of real projects.

## Limitations
- No JSX or TSX.
- Some valid code is refused, for example a regex statement right after `}`, a division that starts a line,
  and in TypeScript a `/` right after `>`.
- Not a syntax checker. JSX inside a `.ts` file (already invalid TypeScript) is not reliably detected.
