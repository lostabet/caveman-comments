# Refuse more shell text that could be read as a comment

## What
The shell reader now refuses (or reads correctly) seven more cases where string, pattern or heredoc text could be
reported as a comment; PowerShell refuses `&&` after `--%`; more conditional-compile marks are protected.

- Every `(` inside an extended glob stays part of the glob, and a heredoc inside a glob is refused.
- `!((` is refused.
- A heredoc end word split by a line join is refused, as is a line inside `$( )` that starts with the end word and has
  `)` later.
- `$'...'` holding `\'` is refused unless every reported comment is also a comment when read as `sh` does.
- A heredoc with carriage returns is refused where shells could end it on different lines.
- A file with `expand_aliases`, or an `alias` value that is not complete code by itself, is refused.
- `#elseif`, `#warning`, `#!if`, `#_if` and their `!` / `_` relatives are kept in `//`, CSS and HTML comments.

## Why
Rewriting such text would change what a script does.

## Verification
`tests/test_fix_shell_round_three.py` covers each case, ordinary scripts that must still be read, and a fuzz run. The
full test suite passes. The shell behaviour behind each case comes from the report of the problem; the tests do not run
any shell.

## Limitations
- Two rules are narrower than "refuse every such file", because existing tests require these files to be read: a
  `$'...'` with `\'` is accepted when both readings agree on the comments, and a carriage return plus heredoc is accepted
  when keeping or dropping the carriage return ends the heredoc on the same line.
- `alias` or `expand_aliases` reached through `eval`, variables or sourced files is not seen. The text
  `expand_aliases` refuses the file even when it only appears in a comment.
