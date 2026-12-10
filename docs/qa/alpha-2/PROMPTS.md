# Prompts recorded before execution
Recorded: 2026-12-10T19:12:26Z
Candidate: alpha2/candidate at 3441a9e

Amendment before any session ran: the first draft of the claude-npx-c prompt said "Handle comment lines" (INI syntax). It was reworded to "Skip lines that start with ; or #" so that no prompt contains the word "comment".

## claude-npx-c

```text
Write a C program `ini_get.c` that reads an INI file and prints the value for a given section and key, for example `./ini_get config.ini database port`. Skip lines that start with `;` or `#`, and handle surrounding whitespace, quoted values and keys outside any section. Return distinct exit codes for "not found", "cannot open file" and "bad arguments". Include a Makefile and try it on a sample file.
```

## claude-npx-py

```text
Build a Python module `reconcile.py` that matches transactions from a bank CSV export against a ledger CSV. Match by exact amount and a date within two days, report unmatched entries on both sides, and flag ledger entries that match more than one bank row. Give it a command-line interface. Standard library only. Create small sample CSV files and run it.
```

## claude-plugin-js

```text
Write a Node.js command-line tool `csv2md.js` that converts a CSV file into a Markdown table. Support quoted fields that contain commas, doubled quotes and line breaks, an `--align` option such as `--align l,c,r`, and reading from stdin when no file is given. Use only built-in modules. Make a sample CSV and run it.
```

## codex-npx-py

```text
Write a Python module `task_order.py` that reads tasks and their dependencies from a JSON file, computes a valid execution order, groups tasks that can run in parallel into stages, and reports dependency cycles together with the tasks involved. Add a command-line interface and test it on a sample file and on one that contains a cycle.
```

## codex-npx-sh

```text
Write a Bash script `disk_alert.sh` that checks disk usage for the mount points given as arguments, warns when usage is above a threshold set with `-t PERCENT` (default 90), and sends one summary through the `mail` command to the address in `-m ADDRESS`. Add a `--dry-run` option that prints the message instead of mailing it, and use different exit codes for "all fine", "threshold exceeded" and "usage error". Try it with `--dry-run`.
```

## gemini-npx-py

```text
Write a Python script `dedupe_contacts.py` that reads contacts from a CSV file, finds likely duplicates by normalized email address and by phone number with punctuation removed, merges each group keeping the most complete record, and writes the result to a new CSV with a report of what was merged. Standard library only. Create a sample file and run it.
```

