# Right mode and root in hook messages for multi-root workspaces

## What
Hook reports now name each finding's own `mode` when workspace roots differ, and the checker command in the rules
text names the project with `--root`.

Findings are listed under one heading per mode, in warnings and `strict` blocks. The 20 listed findings are shared
between the headings. With one mode the report wording is as before. The rules text also says that a relative `PATH`
is read from the `--root` folder. A root that cannot be quoted safely gets no `--root`; the text then says to run the
command in the project folder.

## Why
One report named the last root's `mode` for all findings. The printed checker command used the project of the current
folder, which could be a different one.

## Verification
New tests in `tests/test_hooks_multi_root_report.py` use two roots, one `strict` mode and one `practical`:
Antigravity warnings and `stop` blocks, Cursor pending findings, the Claude post-tool path for each root, saved state
in the earlier shape, and the printed command run from another folder for roots with spaces and POSIX shell signs.
The full verify run passes.

## Limitations
Tested with constructed payloads, not inside a live host. Windows quoting was only tested by faking the platform
name; the command was not run in `cmd` or PowerShell. Claude, Codex and Copilot send one root per call.
