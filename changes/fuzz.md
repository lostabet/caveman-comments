# Property and adversarial tests for every language

## What
Added seeded property and adversarial tests for all 11 lexed languages, and fixed a crash they found: a path holding a lone surrogate character is now refused instead of raising `UnicodeEncodeError`.

`tests/test_fuzz.py` builds source files whose comment positions are known in advance, with comment look-alikes in
strings and raw text, LF, CRLF or mixed line endings, and sometimes a BOM. It checks that:

- the lexer finds exactly the planted comments;
- `edit.apply` changes only the chosen comment bodies, also when the new body is hostile and accepted;
- new bodies cannot end or open a comment, or change the line count;
- broken code, files cut inside a block comment, NUL bytes and non-UTF-8 bytes are refused, and randomly damaged
  files either raise `LexError` or yield comments that edit without touching anything else;
- all 12 bidirectional control characters are refused in new bodies, and existing comments holding them are protected;
- `preserve` then `restore` returns the original bytes, also after two rounds of edits and with identical comments;
- after hand changes, `restore` either changes nothing or changes only comment text;
- forged records and random paths (`..`, links, hard links, vendored and build folders, oversized, generated,
  non-UTF-8 and pipe files) do not reach outside the allowed files.

## Why
Code integrity and the file boundaries are the promises that matter most. Example tests check chosen cases; these check
the same promises over a few thousand generated ones. Seeds are fixed, so a failure repeats.

The surrogate case could arrive through the `file` field of an `apply` edits file. Nothing was written, but the run
ended in a traceback.

## Verification
The full verify run passes, including the Python 3.9 compatibility check: 459 tests in about 18 seconds, 3 skipped
(`node`, `luac`, and an old-Python case). The new path test failed with `UnicodeEncodeError` before the fix.

## Limitations
- The generated files come from a small hand-written set of constructs per language, not from the full grammars.
- `node` and `luac` were not installed, so their result checks were not exercised here.
- The bidirectional-character checks cover comments and new bodies. They do not require a file to be refused for such
  characters in its code or strings.
- Run on Linux only; the boundary tests rely on symbolic and hard links.
