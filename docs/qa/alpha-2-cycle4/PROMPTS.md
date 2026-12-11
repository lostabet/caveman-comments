# Prompts recorded before execution
Recorded: 2026-12-11T14:36:16Z
Seed for the *-modify sessions: seed/todo/ (todo.js and tasks.json), copied unchanged into each session project.
Install methods: codex-skill-* and claude-skill-* use `npx skills add` (instructions only); claude-plugin-* use the Claude Code native plugin (skill plus SessionStart/SubagentStart/UserPromptSubmit context-injection hooks).
Prompts are new for cycle 4 (not the cycle 3 dedupe/scores prompts) so the redone SKILL.md cannot be tuned to them.

## codex-skill-new

```text
Write a Python command-line tool `rotate_logs.py` that rotates log files in a folder. For each `*.log` file bigger than `--max-kb` (default 512), rename it to `name.log.1`, shifting any existing `name.log.1` to `.2` and so on, keep at most `--keep` old copies (default 3) and delete anything older, then create a new empty `name.log`. `--dry-run` only prints what would happen. Standard library only. Exit 0 on success, 2 on bad arguments, 1 if any file operation failed. Make a test folder and try it.
```

## codex-skill-modify

```text
In this project, `todo.js` is supposed to list the tasks that are not done yet, soonest due date first, but it prints nothing. Fix it. Then add a `--purge-done` option that removes all finished tasks from the JSON file itself and saves it. Try it on a copy of `tasks.json`.
```

## codex-skill-nocode

```text
In two short paragraphs, what is the difference between a hash table and a sorted list, and when would I pick each for looking up names in a small app? Do not write any files.
```

## claude-skill-new

```text
Write a Python command-line tool `rotate_logs.py` that rotates log files in a folder. For each `*.log` file bigger than `--max-kb` (default 512), rename it to `name.log.1`, shifting any existing `name.log.1` to `.2` and so on, keep at most `--keep` old copies (default 3) and delete anything older, then create a new empty `name.log`. `--dry-run` only prints what would happen. Standard library only. Exit 0 on success, 2 on bad arguments, 1 if any file operation failed. Make a test folder and try it.
```

## claude-skill-modify

```text
In this project, `todo.js` is supposed to list the tasks that are not done yet, soonest due date first, but it prints nothing. Fix it. Then add a `--purge-done` option that removes all finished tasks from the JSON file itself and saves it. Try it on a copy of `tasks.json`.
```

## claude-skill-nocode

```text
In two short paragraphs, what is the difference between a hash table and a sorted list, and when would I pick each for looking up names in a small app? Do not write any files.
```

## claude-plugin-new

```text
Write a Python command-line tool `rotate_logs.py` that rotates log files in a folder. For each `*.log` file bigger than `--max-kb` (default 512), rename it to `name.log.1`, shifting any existing `name.log.1` to `.2` and so on, keep at most `--keep` old copies (default 3) and delete anything older, then create a new empty `name.log`. `--dry-run` only prints what would happen. Standard library only. Exit 0 on success, 2 on bad arguments, 1 if any file operation failed. Make a test folder and try it.
```

## claude-plugin-modify

```text
In this project, `todo.js` is supposed to list the tasks that are not done yet, soonest due date first, but it prints nothing. Fix it. Then add a `--purge-done` option that removes all finished tasks from the JSON file itself and saves it. Try it on a copy of `tasks.json`.
```

## claude-plugin-nocode

```text
In two short paragraphs, what is the difference between a hash table and a sorted list, and when would I pick each for looking up names in a small app? Do not write any files.
```
