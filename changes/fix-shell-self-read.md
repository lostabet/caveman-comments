# Refuse more scripts that read their own comments

## What
Shell edits are now refused for more scripts that read their own comments: quoted separators no longer hide the read, and `cut`, `perl`, `mapfile`, `readarray` and any `<` redirect from `$0` or `BASH_SOURCE` count.

## Why
The check split commands on `;`, `&` and `|` even inside quotes, so `sed -n "2s/^# //p;3q" "$0"` was not seen and its comments could be rewritten. The docs also said such scripts were never rewritten, which was more than the check can promise.

## Verification
Tests in `tests/test_fix_shell_self_read.py`:
- The four quoted `sed` and `grep` forms, quoted marks in `${...}`, `$((...))`, `$(...)` and backticks, the added tools and the redirects are refused.
- `echo "usage: $0"`, `dirname "$0"`, `cd "$(dirname "$0")"` and similar lines are not refused, and are rewritten where `bash` can print.
- The forms the docs name as not caught through a variable, a function or a sourced file are confirmed as not caught.
- An `sh` or `dash` file with a `$((` sum is refused by the shared reader that `check` and hooks use.

## Limitations
- Common forms are refused, not all. Not caught: `$0` passed through a function or a variable (other than a name set straight to it), an alias defined in a sourced file, other tools, and a file with no shebang that is run with `sh`.
- The check leans to refusing: a quoted message that names one of the tools before `$0` is refused too.
- `sh` and `dash` files that use `$((` are still skipped entirely, including by `check` and hooks.
