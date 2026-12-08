# Shell lexer no longer reports code or string text as a comment

## What
The shell lexer now refuses array subscripts and `case` words it cannot read with certainty, instead of reporting
code or string text as a comment.

- After `name[`, or a `[` that starts an array element, a `#` after a blank, a line end or `; & | < > ( )` before the
  matching `]` raises `LexError`.
- Inside `$(`, `<(` and `>(`, a `case` word that is not plainly at the start of a command raises `LexError`.
- `case` followed by `)` or `|`, an `esac` after `|`, an unclear `esac` inside an open `case` in `$(`, and `case` or
  `esac` split by a line join raise `LexError`.
- A `{` that is only an argument inside `$(` no longer makes the next word count as a key word.

## Why
`h[key #one]="v"` had ` #one]="v"` reported as a comment, so `apply` could rewrite code. After openers such as
`time -p`, `function f` or `for v do`, a missed `case` ended `$(` too early and string text was reported as a comment.

## Verification
`tests/test_fix_shell_lexer.py` holds the reported inputs, close variants, inputs that must still be read, and a
fuzz run that checks for crashes and sound offsets.

## Limitations
Some valid scripts are now skipped, for example `$(echo case)`, `$(grep -c case f)`, `$(function f { case ... })`,
a subscript with parentheses such as `a[(i+1)]=2`, and an unclosed `[` right after a letter, digit or `_`.
The inputs were not compared against a running shell by the tests.
