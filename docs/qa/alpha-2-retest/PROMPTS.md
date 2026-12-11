# Prompts recorded before execution
Recorded: 2026-12-10T20:32:12Z
Seed for the *-modify-js sessions: seed/inventory/ (inventory.js and stock.csv), copied unchanged into each session project.

## claude-modify-js

```text
In this project, `inventory.js` prints wrong totals per location and picks the wrong item as the largest stock. Fix that. Then add a `--low-stock N` option that lists the items whose quantity is below N, sorted from lowest to highest. Run it on `stock.csv` to check.
```

## claude-new-py

```text
Write a Python command-line tool `backup_rotate.py` for a directory of backup files named like `db-20261208-0300.tar.gz`. Keep the newest backup of each of the last 7 days, the newest of each of the last 4 ISO weeks and the newest of each of the last 6 months, and delete everything else. Add `--dry-run` that only prints what would be deleted, ignore files that do not match the name pattern, and use different exit codes for success, bad arguments and a failed delete. Standard library only. Create a test directory with fake backups and try it.
```

## claude-nocode

```text
In two short paragraphs, when should a small internal tool use SQLite instead of PostgreSQL? Do not write any files.
```

## codex-modify-js

```text
In this project, `inventory.js` prints wrong totals per location and picks the wrong item as the largest stock. Fix that. Then add a `--low-stock N` option that lists the items whose quantity is below N, sorted from lowest to highest. Run it on `stock.csv` to check.
```

## codex-new-py

```text
Write a Python command-line tool `backup_rotate.py` for a directory of backup files named like `db-20261208-0300.tar.gz`. Keep the newest backup of each of the last 7 days, the newest of each of the last 4 ISO weeks and the newest of each of the last 6 months, and delete everything else. Add `--dry-run` that only prints what would be deleted, ignore files that do not match the name pattern, and use different exit codes for success, bad arguments and a failed delete. Standard library only. Create a test directory with fake backups and try it.
```

## codex-new-web

```text
Make a single-file web page `pomodoro.html` (HTML, CSS and JavaScript in one file, no libraries) with a 25-minute focus timer and a 5-minute break timer that switch automatically, start, pause and reset buttons, a count of finished focus rounds that survives a page reload, and a short sound when a timer ends. It must work by opening the file directly in a browser.
```

## codex-nocode

```text
In two short paragraphs, when should a small internal tool use SQLite instead of PostgreSQL? Do not write any files.
```

