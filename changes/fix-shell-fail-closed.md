# Shell rewrites are refused unless bash confirms the code is unchanged

## What
A shell comment is now rewritten or restored only when `bash` prints the old and new files as the same code; in every other case the edit is refused with the reason.

**Behaviour change, intended:** there is no longer a fallback to `bash -n` alone. Shell edits are refused when `bash`
is missing, cannot pretty-print the old file (old versions such as the macOS 3.2, a parse error, a time out), or prints
the two files differently. Existing tests that expected the fallback or accepted a byte order mark now expect a refusal.

Also:
- Every change to a shell file that starts with a UTF-8 byte order mark is refused, and the mark is no longer removed
  before the printouts are compared.
- Edits are refused for a script that hands `$0` or `BASH_SOURCE` to `sed`, `grep`, `awk`, `head`, `tail` or `cat`.
- The shell reader now skips a file with: a `${...}` holding `(` or `)` inside `((`; an `alias` word in any quoting
  together with a `sh` or `dash` shebang, `posix` or `expand_aliases`; or `((` in code under a `sh` or `dash` shebang.

## Why
Release blocker. With a byte order mark `bash` runs line 1 as a command, so a rewritten first-line comment was executed
and could, for example, empty a file through `>`. Without a printout there was no proof that the text being changed was
a comment. Heredoc text and aliases could make the reader report code or string text as a comment, and a script that
reads itself changes behaviour when its comments change.

## Verification
`tests/test_fix_shell_fail_closed.py` covers each case, ordinary code that must still be read, the refusal message from
`restore`, and that `survey` still reads files that `apply` refuses. The full suite was run on Linux with a `bash` that
can pretty-print, and once more with pretty-printing forced to fail, to stand in for hosts where it cannot. It was not
run on macOS or Windows. The `alias`, `dash` and heredoc behaviour comes from the report of the problem; the tests do
not run those scripts.

## Limitations
- No shell rewriting with the macOS system `bash` or without `bash`.
- Files that `bash` cannot parse as written, including some with CR LF line ends, can no longer be rewritten.
- Records made earlier for such files cannot be restored by the tool until the file and host pass these checks.
- Under a `sh` or `dash` shebang, `$((...))` sums also cause a skip, so `check` and hooks do not look at those files.
- The `alias` rule skips a file where `alias` is only an argument word, or where `posix` appears only in a comment.
  `alias` text inside a string given to `eval`, or held in a variable, is not seen.
- Other shells named in a shebang, such as `ash` or `busybox sh`, are not treated like `dash`.
- The own-text rule reads the text only: other tools (`read`, `source`, `perl`), or a path built some other way, are
  not caught. It can also refuse a script that only passes its own name as text to one of the listed tools.
