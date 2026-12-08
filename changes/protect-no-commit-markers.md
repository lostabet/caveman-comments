# Protect no-commit markers

## What
Comments that hold `DO NOT SUBMIT`, `DO NOT MERGE`, `DO NOT COMMIT` or `NOCOMMIT` are now kept as markers and are
never rewritten.

`NOCOMMIT`, `DONOTSUBMIT` and `DONOTMERGE` count anywhere, in any letter case. The three spaced phrases count anywhere
in upper case, and only at the start of a comment line in any other case. Adjacent line comments are kept with them,
as with other markers, and `edit.apply` refuses a new body that adds one.

## Why
Commit and review checks search for these words. Rewriting such a comment would remove the thing the check looks for.

## Verification
New tests in `tests/test_protect_no_commit_markers.py` cover Python, JavaScript, TypeScript, shell, YAML, TOML,
PowerShell, Lua, SQL, CSS and HTML: marker forms, trailing, doc and block comments (with `\n` and `\r\n`),
adjacent-line runs, a blank line ending a run, ordinary prose such as `we do not merge the two lists` staying
eligible, and `edit.apply` both refusing to change a marked comment and refusing to add a marker. The full check run
failed with the tests added and no fix, and passed with the fix.

## Limitations
- A sentence wrapped so that a line starts with `do not merge` (or `submit`, `commit`) is kept, with the comments
  adjacent to it, even if it is ordinary prose.
- In lower or mixed case, a phrase after other words on the same line (`please do not merge`) is not a marker.
- Other spellings such as `DONOTCOMMIT`, `DO_NOT_SUBMIT`, `DO-NOT-MERGE` or `DON'T COMMIT`, and a phrase split over
  two lines, are not matched by this rule.
- No particular commit or review tool was run against these forms.
