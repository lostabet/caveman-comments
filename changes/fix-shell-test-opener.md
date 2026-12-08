# Shell lexer refuses `[[` where it cannot place it

## What
The shell lexer now refuses a file when it cannot tell whether `[[`, `case` or `esac` is a key word, instead of reading it as plain text.

All three use one record of where a command may start. A `[[` after `time -p`, `time --`, `coproc`, `function name`,
`for v do`, `select v do`, an assignment, a leading redirection or a closed block raises `LexError`. So do key words
split by a line join, and a `]]` inside a group or right after `|` within `[[`. `=(` within `[[` is no longer read as
an array.

## Why
`time -p [[ "x #the old one" =~ (x #the old one|y\n) ]]` reported text inside the pattern as a comment, so `apply`
could change what the script printed.

## Verification
`tests/test_fix_shell_test_opener.py` covers each opener at top level and inside `( )`, `{ }`, `$( )`, `<( )` and
`>( )`, the refused `apply`, ordinary `[[ ]]` scripts that must still lex, and random input.

## Limitations
Some valid scripts are now skipped, for example `coproc [[ ... ]]`, `function g [[ ... ]]`, a one-line
`function g { [[ ... ]]; }` inside `$( )`, or a bare `case` argument after an assignment such as `A=1 grep case f`.
