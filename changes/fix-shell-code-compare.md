# Refuse a shell edit that changes the code as bash reads it

## What
A shell comment edit is now refused unless `bash` prints the old and new files back to the same code.

`edit.apply` runs `bash --noprofile --norc --pretty-print -n` on a temporary copy of each, after the existing `bash -n`
check, and compares the output byte for byte. Nothing in the script is run. `-O extglob` is tried as well for files
that need or mention it.

## Why
A second guard against shell lexer mistakes. `bash -n` only catches an edit that breaks the syntax. It lets through a
change to string or here-document text that was wrongly read as a comment.

## Verification
Tested with bash 5.3.9. With the lexer stubbed to report string text as a comment, edits inside quoted strings,
here-documents, command substitutions, arithmetic, arrays and `extglob` files are refused. Ordinary comment edits still
apply: own-line and trailing comments, comments in `if`, `case`, loops, functions and arrays, and CRLF files. A sentinel
file shows that no command in the checked script runs. Fake-tool tests cover the fallback, time limit and reduced
environment.

## Limitations
- No effect where `bash` is missing, cannot print the original file, or does not support `--pretty-print`; the
  `bash -n` rule alone applies then. No bash older than 5.3.9 was tested.
- A bash version that keeps comments in its printout (for example inside `$( )`) would refuse edits to them.
- A leading byte order mark is left out of the comparison. `bash` itself reads a `#` stuck to the mark as part of a
  command, while the lexer treats it as a comment, as before.
