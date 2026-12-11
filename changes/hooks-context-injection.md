# Optional context-injection hooks (owner-approved Option 1)

## What
Optional hooks now repeat the mandatory Caveman Comments rules at `SessionStart`, `SubagentStart` and `UserPromptSubmit`, through the Claude Code plugin, `install.py --agent claude --hooks`, or a documented manual Codex setup; they add context only and never block or check anything.

- `hooks/caveman_comments_context.py` (Python 3.9+ standard library) reads `skills/caveman-comments/SKILL.md` on every run. On `SessionStart` and `SubagentStart` it adds the "Completion contract (mandatory)" part; on `UserPromptSubmit` it adds the skill's description, to keep the per-turn cost small. It prints nothing where the project root's `.caveman.json` says `"enabled": false`, and it always exits 0, so a broken install never blocks a prompt.
- `hooks/hooks.json` wires the script for a plugin loaded from the repository root (`--plugin-dir`). `.claude-plugin/plugin.json` does not name that file again, because Claude Code loads it by default.
- `.claude-plugin/marketplace.json` keeps `"source": "./skills/caveman-comments"`, so the plugin cache still holds only the two skill files. The three hooks are inline in the entry as `python3 -I -c` code that reads `SKILL.md` from `${CLAUDE_PLUGIN_ROOT}`. The script holds the same code as `INLINE_PROGRAM` and builds the entry with `plugin_hooks()`.
- `install.py --hooks` (Claude Code only, opt-in) copies the script to the Claude folder's `hooks/` and adds one entry per event to `settings.json`. Other keys and hooks are kept in order. It never adds an entry twice. Uninstall removes only what `.install.json` records. In project scope the commands use `$CLAUDE_PROJECT_DIR`. Invalid settings files, paths that cannot be quoted, and `--hooks` with another agent are refused before anything is written.
- `install.py --agent codex` prints a note: Codex CLI 0.166.0 removed `plugin_hooks`, so the user adds `.codex/hooks.json` entries by hand and trusts them with `/hooks`. `docs/INSTALL.md` shows the entries.
- `docs/ENFORCEMENT_GATE.md` records the owner decision: Option 1 approved, and the `PostToolUse`/`Stop` structural checker deferred. `tests/test_host_enforcement_design_gate.py` now allows only the three approved events and fails on any other event, any blocking output, any hook in the skill folder, any dependency manifest, or a non-standard-library import.

## Why
Skills load on demand, so long sessions, compacted sessions and subagents can lose the rules. The owner approved context injection (modeled on existing context-injection plugins such as superpowers) as the way to repeat them. A deterministic checker cannot judge accuracy, meaning or voice, so it stays deferred.

## Verification
`verify.sh` passed. `tests/test_hooks_context_injection.py` covers the following:
- the script's output for each event, its text taken from `SKILL.md`, CRLF input, the opt-out (including a BOM, and values that must not count as off), missing or broken `SKILL.md`, bad payloads, and exit code 0 in every case;
- the marketplace entry against `plugin_hooks()`, and the inline code against the script, side by side on a copy of the plugin cache;
- the commands from `hooks/hooks.json`, the marketplace entry and an `install.py --hooks` install, each run through `sh`;
- install, reinstall, dry run and uninstall in user and project scope, with the user's own hooks kept byte for byte, plus every refusal path.

The updated gate tests pass.

## Limitations
No live Claude Code or Codex session has run these hooks. The inline `hooks` object in the marketplace entry and the duplicate-file behaviour of `plugin.json` follow the Claude Code plugin documentation and were not tried live. The Codex `hooks.json` example is untested, and `SubagentStart` may not exist in Codex. Every hook runs `python3`, which native Windows often lacks. `install.py --hooks` rewrites `settings.json` with 2-space indentation, so the file's spacing can change even though its content is kept. With both the plugin and `install.py --hooks` enabled, the rules are injected twice.
