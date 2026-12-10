# Native enforcement: owner decision gate

**Status: awaiting owner decision. No enforcement is approved or implemented.**

Caveman Comments is an instruction to a model. Nothing checks or enforces the comments an agent writes. This page
lists the facts the owner needs to decide whether an optional native enforcement hook should ever be added, and
states the rule that applies until then.

## The gate

Until the owner records an approval in the [Decision record](#decision-record) below, no change may add any of the
following:

- a native enforcement hook for any host (a Claude Code `Stop` or plugin hook, a Codex `hooks.json` entry, a Gemini
  CLI `AfterAgent` hook, or the equivalent in another host);
- a new dependency (runtime or test; `install.py` and `tests/` stay Python 3.9+ standard library only);
- a new permission requirement (a hook the user must trust, a command the agent must be allowed to run, a network
  call, or an API key).

The product stays what it is today: `skills/caveman-comments/SKILL.md`, `skills/caveman-comments/references/style.md`,
`install.py` and `.claude-plugin/`. The tests in `tests/test_host_enforcement_design_gate.py` fail if a hook
configuration, a hook declaration in the plugin manifests, or a dependency manifest appears while this page still says
the decision is pending.

## Host hook capabilities

Source: the host research of 2026-12-08 with the CLI versions listed in [HOSTS.md](HOSTS.md). Writing this page did not
run any host again. Rows marked "not live-tested" describe what the host offers, not something this project has run.

| Host and version | Hook point | What it would take | State for this project |
|---|---|---|---|
| Claude Code 2.1.339 | `Stop` hook (runs when the agent finishes a turn); hooks can also be declared by a plugin | A command hook in the user's or project's settings, or a `hooks` entry shipped with the plugin. The current plugin source is `./skills/caveman-comments` with `strict: false`, so only the two skill files reach the plugin cache; shipping a plugin hook would change that layout | Available; not live-tested here |
| Codex CLI (`codex-cli`) 0.166.0 | Hooks configured in `hooks.json` | The user must review and trust each hook through the `/hooks` command before it runs. The older `plugin_hooks` mechanism has been removed, so a plugin cannot bring its own hook | Available only with user trust; not live-tested here |
| Gemini CLI 0.64.0 | `AfterAgent` hook | A hook entry in Gemini CLI settings | Blocked: every live session here was refused with `IneligibleTierError` before the model ran, so the hook could not be exercised ([COMPATIBILITY.md](COMPATIBILITY.md)) |
| Antigravity, Copilot, Cursor, Devin, Ollama | Not researched for hooks | Unknown | Unknown; nothing may be claimed |

What this means for a design:

- No single mechanism covers every host. Each host has its own config file, trust step and event name, so enforcement
  would be per-host code, which the portable skill folder must not contain.
- On Codex the user must approve the hook by hand, so it cannot be turned on silently by an installer.
- On Gemini CLI nothing could be verified, so any Gemini hook would ship untested.

## What a deterministic check can and cannot do

A hook runs a program after the agent writes. Without calling a model, that program can only check structure, for
example:

- each changed source file starts with an SPDX line and has a header comment;
- functions and classes have a docstring or doc comment at all;
- `Ug` does not appear in places that are plainly not instructions (a weak, pattern-based guess);
- comments exist in changed regions of code.

It cannot prove any of the things the skill actually asks for:

- **Accuracy:** whether a comment says what the code does. That needs understanding the code.
- **Meaning:** whether negations, conditions, units, limits and reasons survived the caveman wording.
- **Voice:** whether the text is simple, blunt, funny caveman speech at one steady level, and whether `Ug` addresses
  only the reader being instructed.
- **Depth:** whether a docstring is a real explanation or a restated name. Length is a poor proxy.

Even the structural checks need a comment parser per language. The earlier engine had lexers and a word checker for
this; it was removed from `main` and kept on `archive/engine-v1` ([ARCHITECTURE.md](ARCHITECTURE.md)). A check that
judges accuracy, meaning or voice would need a model call from inside the hook, which brings a network dependency,
cost, an API key or host permission, and its own model errors.

## Options for the owner

1. **No native enforcement (current state).** The skill stays an instruction; the user reads the diff. Nothing to
   install, trust or maintain.
2. **Optional structural hook, Claude Code first.** An opt-in `Stop` hook running a standard-library structural check,
   installed only on request (for example a separate `install.py` flag), never by the plugin or `npx skills add`.
   It reports; it does not rewrite files. Needs: owner approval, a decision on whether it may block the turn, and a
   live Claude Code test before any "Verified" claim.
3. **Option 2 plus Codex.** Same check registered in `hooks.json`; documentation must tell the user to trust it with
   `/hooks`. Needs a live Codex test.
4. **Model-graded hook.** Only this can judge accuracy, meaning or voice. Adds a model call, a network dependency and a
   key or permission. Highest cost and risk.

Gemini CLI `AfterAgent` stays out of every option until a live session can reach the model.

## Decision record

| Date | Decision | Scope approved | Recorded by |
|---|---|---|---|
| pending | pending | none | pending |

Only the owner fills in this table. An approval must name the option, the hosts, any new dependency, and any new
permission the user will be asked for. Anything not named stays forbidden.
