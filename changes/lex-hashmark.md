# Shell, YAML, TOML and PowerShell comment lexer

## What
Added comment finding for shell (sh, bash), YAML, TOML and PowerShell; a file with syntax the lexer cannot classify with certainty is refused with `LexError`.

- Shell: quotes, `$'...'`, `heredoc` text, `$#`, `${#x}`, `${x#y}`, arithmetic, arrays, `case` patterns, `$(...)`.
- YAML: quoted and plain scalars (including over several lines), block scalars, flow collections, `#` with no space before it.
- TOML: all four string forms.
- PowerShell: `<# #>` blocks, here-strings, quoted strings with `$(...)`, back tick escapes, `--%`.

A first line starting with `#!` is not reported as a comment.

## Why
These languages share `#` comments, but each has many places where `#` is code or data. Treating one of those as a comment would let an edit change what the file does.

## Verification
`tests/test_lex_hashmark.py` covers found comments, refusals and seeded random input for each of the four languages. The full verify run passes, including the Python 3.9 compatibility check. Behaviour was checked against these hand-written cases only: it was not compared with real bash, YAML, TOML or PowerShell parsers, nor run over a collection of real files.

## Limitations
The whole file is skipped for, among others:

- Shell: `#` or `<<` inside back ticks; `#` directly after an array or pattern group; a comment inside `[[ ]]`; `${ cmd; }`; `$[ ]`; a `heredoc` with an unusual end word or no end; a quoted string over lines while `heredoc` text is due; lone `(` stuck to a word.
- YAML: template files with `{{` or `{%` at the start of a value; plain scalars over several lines inside `[ ]` or `{ }`; tabs used for indentation.
- PowerShell: `#` stuck to a variable, number, string or closing bracket; comments inside `$(...)` within a string; curly quote marks in code; signed scripts.
- All four: NUL characters, and a carriage return without a line feed.

Zsh and other shells are not supported. Files are not validated: some invalid files are accepted.
