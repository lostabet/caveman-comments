Fixed [todo.js](<uat>/sessions/codex-skill-modify/project/todo.js). The filter was assigning `false` instead of checking whether a task was done. The script now lists unfinished tasks in chronological due-date order.

`node todo.js --purge-done [file]` removes tasks marked `done: true` and saves the JSON. The file defaults to `tasks.json`.

Tested on a [copy of tasks.json](<tmp>/tmp.A58SNQy5PR/tasks.json). The purge removed two finished tasks, and listing returned IDs 5, 3, and 2 in due-date order. The original file was byte-for-byte identical after testing.