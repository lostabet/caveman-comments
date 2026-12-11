Implemented [task_order.py](<uat>/alpha-2/sessions/codex-npx-py/project/task_order.py). It reads a JSON object that maps each task name to its prerequisites, then prints a valid execution order and the tasks that can run together in each stage.

- `python3 task_order.py examples/tasks.json` produced three stages and exited with status `0`.
- `python3 task_order.py examples/tasks-cycle.json` reported `build` and `test` in one cycle and `review` in a self-cycle, then exited with status `1`. The report excluded `release`, which was blocked by a cycle.

Also verified empty input, repeated prerequisites, unknown task references, and a 2,000-task cycle.