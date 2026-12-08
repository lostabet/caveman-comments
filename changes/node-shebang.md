# Scripts with a `node` shebang are read as JavaScript

## What
Files with no extension whose shebang runs `node` or `nodejs` are now scanned and checked as JavaScript by the CLI and hooks.

The interpreter must be named exactly, either directly (`#!/usr/bin/node`) or through `env`
(`#!/usr/bin/env node`, `#!/usr/bin/env -S node --flag`). `ts-node`, `nodemon`, `node18` and a folder called `node`
do not count. Through `env`, only `-S`, `--split-string`, `-i`, `--ignore-environment` and `NAME=value` words are
stepped over; any other option leaves the file unknown. Files with an extension are treated as before.

A folder walk now also finds a shebang script that starts with a UTF-8 BOM, in every shebang language. Such a file
was already read when named directly.

## Why
Command-line tools written in JavaScript often have no extension, so their comments were never checked.

## Verification
Unit tests in `tests/test_node_shebang.py` cover accepted and rejected shebang lines, a folder walk with `check`,
`scan` then `apply`, a hook call, and LF, CRLF and BOM files. The shebang line is not listed as a comment and stays
byte for byte. `edit.apply` was tested with the checker lookup finding no `node`, and with a stand-in checker that
rejects the result, which refuses the edit.

## Limitations
- `node` was not installed where this was tested, so the test that uses a real `node --check` was skipped.
- As for other JavaScript, `node --check` reads the file as CommonJS, so ES modules get no `node` check.
- Options glued to `env`, such as `-Snode`, are not recognised.
