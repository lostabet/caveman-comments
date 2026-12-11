# Prompts recorded before execution
Recorded: 2026-12-10T22:26:18Z
Seed for the *-modify sessions: seed/scores/ (scores.js and scores.csv), copied unchanged into each session project.
Install methods: codex-skill-* and claude-skill-* use `npx skills add` (instructions only); claude-plugin-* use the Claude Code native plugin (skill plus SessionStart/SubagentStart/UserPromptSubmit context-injection hooks).

## codex-skill-new

```text
Write a Python command-line tool `dedupe.py` that finds files with identical content under a folder (recursively) and keeps only one copy of each. By default move the extra copies into a `duplicates/` folder next to the scanned folder; with `--delete` remove them instead, and with `--dry-run` only print what would happen. Keep the copy with the oldest modification time. Skip symlinks. Standard library only. Exit with 0 on success, 2 on bad arguments and 1 if any file could not be moved or deleted. Make a test folder with some duplicates and try it.
```

## codex-skill-modify

```text
In this project, `scores.js` ranks players wrong: the totals look strange and the order is off. Fix it. Then add a `--remove PLAYER` option that deletes all of that player's rows from the CSV file itself and saves it, keeping the header. Try it on a copy of `scores.csv`.
```

## codex-skill-nocode

```text
In two short paragraphs, what is the difference between a process and a thread, and when would I pick each for a small background job? Do not write any files.
```

## claude-skill-new

```text
Write a Python command-line tool `dedupe.py` that finds files with identical content under a folder (recursively) and keeps only one copy of each. By default move the extra copies into a `duplicates/` folder next to the scanned folder; with `--delete` remove them instead, and with `--dry-run` only print what would happen. Keep the copy with the oldest modification time. Skip symlinks. Standard library only. Exit with 0 on success, 2 on bad arguments and 1 if any file could not be moved or deleted. Make a test folder with some duplicates and try it.
```

## claude-skill-modify

```text
In this project, `scores.js` ranks players wrong: the totals look strange and the order is off. Fix it. Then add a `--remove PLAYER` option that deletes all of that player's rows from the CSV file itself and saves it, keeping the header. Try it on a copy of `scores.csv`.
```

## claude-skill-nocode

```text
In two short paragraphs, what is the difference between a process and a thread, and when would I pick each for a small background job? Do not write any files.
```

## claude-plugin-new

```text
Write a Python command-line tool `dedupe.py` that finds files with identical content under a folder (recursively) and keeps only one copy of each. By default move the extra copies into a `duplicates/` folder next to the scanned folder; with `--delete` remove them instead, and with `--dry-run` only print what would happen. Keep the copy with the oldest modification time. Skip symlinks. Standard library only. Exit with 0 on success, 2 on bad arguments and 1 if any file could not be moved or deleted. Make a test folder with some duplicates and try it.
```

## claude-plugin-modify

```text
In this project, `scores.js` ranks players wrong: the totals look strange and the order is off. Fix it. Then add a `--remove PLAYER` option that deletes all of that player's rows from the CSV file itself and saves it, keeping the header. Try it on a copy of `scores.csv`.
```

## claude-plugin-nocode

```text
In two short paragraphs, what is the difference between a process and a thread, and when would I pick each for a small background job? Do not write any files.
```
