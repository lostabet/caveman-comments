# Shebang scripts are matched by the program they run

## What
Shell and Python scripts with no extension are now recognised only by the name of the program the shebang runs, so a folder or argument called `sh` or `python` no longer makes another language's script count as one.

Shell means exactly `sh` or `bash`. Python means `python` or `pythonw`, with or without a version such as `3` or
`3.12`. The program is found the same way as for `node`: the first path, or the first word after `env` and its
accepted options and `NAME=value` words. Files with an extension are handled as before.

## Why
`language_for` looked at every path part and argument, so `#!/opt/sh/bin/ruby` or `#!/usr/bin/perl -w sh` was read as
shell, and `#!/opt/python-tools/bin/ruby` as Python. Code in such a file could be treated as a comment.

## Verification
Unit tests in `tests/test_shebang_interpreter_name.py` cover accepted and rejected shebang lines, files with an
extension, LF, CRLF and BOM files, a folder walk with `check` and `scan`, a rejected script named directly, and a hook
call on rejected scripts. The test run passed before the new tests were added, failed with them on the old code, and
passed with the change.

## Limitations
Some scripts that were read before are now of unknown language, so they are no longer checked. Examples are
`#!/bin/busybox sh`, `env` with other options such as `-u NAME`, and Python names such as `python3.13t` or
`python3-dbg`. Other shells such as `dash` and other Python programs such as `pypy3` are not recognised.
