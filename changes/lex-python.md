# Python lexer

## What
Python lexer on the standard `tokenize` module: finds `#` comments with exact offsets; docstrings and strings are never comments.

It handles `\r\n` and mixed endings, a leading BOM (stripped or not), tabs, form feeds, non-ASCII text and
backslash continuations. It raises `LexError` instead of guessing when:

- the file does not parse with the running Python, or `tokenize` reports any error;
- there is a carriage return that is not part of `\r\n`, or a NUL byte;
- the encoding line names a charset that could read the bytes differently from UTF-8;
- a reported comment does not run from `#` to the end of its line, or cutting the found comment text would change
  the syntax tree.

Comments inside f-string and t-string replacement fields (Python 3.12+) are not reported.

## Why
`tokenize` alone is lenient: before Python 3.12 it can read the inside of an unclosed or newer-style string as a
comment. Treating code as a comment must not happen, so the file is also parsed and the result is checked.

## Verification
`tests/test_lex_python.py` passed in the verify run: docstrings and string forms, offsets for each case listed
above, broken input, charset lines, library errors turned into `LexError`, faked wrong tokens, random junk input,
and this repository's own Python files. One test, for the behaviour of Python before 3.12, was skipped there
because the test interpreter is newer. The 3.9 compatibility check passed; the tests were not run on 3.9.

## Limitations
- Files using syntax newer than the running Python, and Python 2 files, are skipped.
- Comments inside f-string or t-string fields are left alone.
- Files declaring a charset other than UTF-8 or ASCII are skipped; Latin-1 and cp1252 are accepted only when the
  file is pure ASCII.
