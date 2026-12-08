# Lua and SQL comment lexer

## What
Add a Lua and SQL comment lexer that refuses a file when it cannot be sure what is a comment.

Lua: line comments, long comments and long strings of any level, quoted strings including `\z` and line
continuation, and a first `#` line. SQL: `--` and `/* */` comments, quoted strings and identifiers, and dollar
quoting. SQL dialect ambiguities raise `LexError`.

## Why
Both languages need exact comment boundaries before any comment can be checked or rewritten. SQL files do not say
which dialect they use, so one reading cannot be assumed where dialects disagree.

## Verification
`tests/test_lex_luasql.py` covers comment and string boundaries for both languages, each refused construct,
random-input fuzzing for sound offsets, timing on large or malformed input, and a strict word check of the new
source comments. The full verify run passed. The tests check this lexer against hand-written expectations; no
Lua interpreter or database was used to confirm them.

## Limitations
Some valid files are refused. Common causes in SQL:
- `--comment` with no space, unless it starts a statement or the file.
- Any `#` outside strings and comments, including SQL Server temporary table names.
- A backslash before a quote, such as `'it\'s'`.
- More than one `''''` literal, which can read as a triple-quoted string.
- Nested array subscripts such as `a[b[1]]` followed by a comment and a later `]`.
- `DELIMITER $$` after a `;`, psql backslash commands, and `COPY ... FROM stdin` data.

In SQL, comments inside dollar-quoted function bodies are not reported, nor are `/*!`, `/*M!` and `/*+` comments.
In Lua, Luau and Garry's Mod syntax is mostly refused. SQL dialects with other comment or quoting forms that are
not listed above were not examined.
