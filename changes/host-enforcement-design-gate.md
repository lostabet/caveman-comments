# Owner decision gate for native enforcement hooks

## What
`docs/ENFORCEMENT_GATE.md` lists the host hook points the owner needs to know about before any optional native enforcement is added, and makes owner approval a requirement first. Those hook points are the Claude Code 2.1.339 `Stop` and plugin hooks, Codex CLI 0.166.0 `hooks.json` with `/hooks` trust (`plugin_hooks` has been removed), and Gemini CLI 0.64.0 `AfterAgent`, which is blocked by `IneligibleTierError`. The page also says what a deterministic check cannot prove without a model call. Nothing is implemented. No hook, dependency or permission requirement was added.

## Why
Hooks would bring host-specific code, trust prompts and possibly dependencies into a product that is two skill files and an installer. A structural check also cannot judge the things the skill asks for (accuracy, meaning, voice, depth), so the trade-off is an owner decision, not an engineering detail.

## Verification
- `tests/test_host_enforcement_design_gate.py` checks that the gate page shows every host fact and the four things a check cannot prove. It also checks that the page says the decision is pending, marks no hook row as verified, and is linked from `docs/ARCHITECTURE.md`.
- While the decision table says pending, the same file checks the product. The plugin manifests must declare no `hooks` key, and the repository top, `.claude-plugin/` and the skill folder must hold no `hooks.json` or `hooks` folder. The repository top and `site/` must hold no dependency manifest. The skill text and `install.py` must name no hook mechanism, and `install.py` may import only standard-library modules (checked on Python 3.10+).
- The full test suite passed through the project verify script.

## Limitations
The host facts come from the 2026-12-08 host research recorded in `docs/HOSTS.md`. No host was run again for this change, and no hook was tried live on any host. Hook support in Antigravity, Copilot, Cursor, Devin and Ollama was not researched. The gate stays closed until the owner fills in the decision record on the page.
