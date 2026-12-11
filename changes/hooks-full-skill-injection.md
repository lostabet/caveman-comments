# Context hooks inject the full skill body

## What
The `SessionStart` and `SubagentStart` context hooks now inject the full body of `SKILL.md` (everything after the YAML front matter) wrapped in `<EXTREMELY_IMPORTANT>` tags, and `UserPromptSubmit` injects a short reminder of the Caveman persona, both mandatory goals (thorough documentation and the child-readable caveman voice with Ug) and what stays in normal English.

- `hooks/caveman_comments_context.py`: new `skill_body()` replaces `skill_parts()`. It strips a front matter block that opens on line 1, keeps everything else (including `---` rules deeper in the body), normalizes CRLF, and checks that the "Completion contract (mandatory)" heading and the "Apply it automatically." line are present in that order. New constants `WRAP_OPEN`, `WRAP_CLOSE` and `FRONT_MATTER_FENCE`; `SESSION_HEAD` and `PROMPT_TEXT` were rewritten. `DESCRIPTION_KEY` is gone because the per-prompt text no longer repeats the front matter description.
- `INLINE_PROGRAM` now builds its user-visible strings from the module constants, so the inline twin cannot drift from `main()` in wording. `.claude-plugin/marketplace.json` carries the regenerated commands.
- Unchanged: exit code is always 0, a missing or broken `SKILL.md` prints nothing to stdout and one line to stderr (now for all three events alike), `.caveman.json` with `"enabled": false` silences every event, and only the three approved events are handled. No `PostToolUse` or `Stop` hook was added.
- Docs: the event tables in `docs/INSTALL.md` and `docs/ARCHITECTURE.md`, and the Option 1 description in `docs/ENFORCEMENT_GATE.md`.

## Why
The old long text carried only the "Completion contract (mandatory)" section, which left out the persona, the Red Flags table, the caveman grammar and the samples. The full compact `SKILL.md` is small enough to inject at session and subagent start, and the `<EXTREMELY_IMPORTANT>` wrapper follows the pattern used by context-injection plugins such as superpowers. The old per-prompt text repeated the front matter description, which is written for skill loaders; the new reminder is written for the model and names the persona, both goals and the 6-point check.

## Verification
- `verify.sh` ends with `VERIFY PASSED` (551 tests).
- New `tests/test_hooks_full_skill_injection.py`: exact long text equals head + independently parsed body + tail inside the tags; every heading and Red Flags row is present; front matter lines are absent; no-front-matter, empty-front-matter, CRLF and in-body `---` files work; unclosed front matter and missing or swapped marker lines make every event print nothing, exit 0 and report on stderr; the reminder holds the required words and stays under 1,500 characters and under a quarter of the long text; the inline twin prints byte-identical stdout to the script on all those files, a missing file, and under opt-out; all text constants are free of shell and Python quote characters and appear verbatim in `INLINE_PROGRAM`; the marketplace hooks equal `plugin_hooks()`; only the three approved events are shipped.
- Updated `tests/test_hooks_context_injection.py` and one assertion in `tests/test_skill_alpha2_ponytail_style_redo.py`: they used to require that the injected text stop before "Apply it automatically."; they now require that line to be present, plus the wrapper tags and the new reminder text.

## Limitations
- Tested only offline (in-process and through `sh`). No live Claude Code or Codex session has run the new hooks, so the effect on model behavior is **Expected**, not **Verified**.
- The per-prompt reminder is fixed text in the hook script, not read from `SKILL.md`. If a rule in `SKILL.md` changes, the reminder must be checked by hand.
- The long text costs more tokens at each session start, resume, clear, compact and subagent start than the old contract-only text.
