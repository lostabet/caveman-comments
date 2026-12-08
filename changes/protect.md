# Protected comments

## What
Added `protect.reason`, which says why a comment must not be rewritten: licences, shebang and encoding lines, tool directives, doc tags, generated-code markers, source maps, URLs, markers, commented-out code and unclear cases.

Findings that belong to a whole run of line comments (licence, generated file, tag, marker, code) protect the run.
`protect.generated` reports whether a file marks itself as generated near the top.

## Why
Rewriting a directive, licence or old code can change how tools treat a file or lose information. Leaving a
comment as it is costs little, so every doubtful case is protected.

## Verification
`tests/test_protect.py` covers each group of rules for the languages that have lexers, HTML forms with hand-built
comments, ordinary prose that must stay eligible, speed on long and repeated input, and that most comments in
`protect.py` itself stay eligible. The full verify run passed.

## Limitations
- The rules are heuristics over comment text, with fixed lists of tool names. A directive from an unlisted tool
  that reads like plain prose can be reported as eligible.
- Commented-out code is detected by shape (and by parsing for Python). Unusual fragments can be missed.
- Some ordinary prose is protected, for example comments that mention a licence, say `generated`, start with a
  label and a colon, or contain non-ASCII letters.
- Plain prose in doc comments is eligible; the leading doc mark is part of the body and a rewrite has to keep it.
- There is no HTML lexer yet, so HTML rules were not tested on real lexer output.
- Rules were not measured against a corpus of real projects.
