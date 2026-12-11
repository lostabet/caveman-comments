# Native hooks: owner decision gate

**Status: owner decision recorded. Option 1 (context-injection hooks) is approved and implemented. Structural
enforcement (`PostToolUse` or `Stop` checkers) is deferred and not implemented.**

Caveman Comments is an instruction to a model. Nothing checks or enforces the comments an agent writes. This page
records what the owner approved, what stays forbidden, and the facts behind the decision.

## Decision record

| Date | Decision | Scope approved | Recorded by |
|---|---|---|---|
| 2026-12-10 | Option 1 approved: context-injection hooks | `SessionStart`, `SubagentStart` and `UserPromptSubmit` hooks that only add the mandatory documentation and caveman-voice rules from `skills/caveman-comments/SKILL.md` as context, modeled on existing context-injection plugins such as superpowers. Hosts: Claude Code (plugin, and `install.py --hooks` on request); Codex only as a documented manual `.codex/hooks.json` entry that the user trusts with `/hooks`. New dependency: none (Python 3.9+ standard library; the hook runs `python3`). New permission: Codex users must trust the hook in `/hooks`; Claude Code runs plugin hooks while the plugin is enabled | Nate (owner) |
| 2026-12-10 | Deferred: structural checker | none. A `PostToolUse` or `Stop` hook that checks or blocks the agent's output stays a future option and needs a new decision | Nate (owner) |

Only the owner makes these decisions. An approval must name the option, the hosts, any new dependency, and any new
permission the user will be asked for. Anything not named stays forbidden.

## The gate

Approved and shipped (Option 1):

- `hooks/hooks.json` and `hooks/caveman_comments_context.py`, a Python 3.9+ standard-library script. On
  `SessionStart` and `SubagentStart` it adds the full body of `SKILL.md` (front matter removed) wrapped in
  `<EXTREMELY_IMPORTANT>` tags; on `UserPromptSubmit` it adds a short reminder of the persona and both mandatory
  goals. It reads `SKILL.md` each time, so it never holds a second copy of the rules. It prints nothing where the project's `.caveman.json` says `"enabled": false`.
- The same three hooks inline in `.claude-plugin/marketplace.json`, because the marketplace copies only the skill
  folder into Claude Code's plugin cache (see [INSTALL.md](INSTALL.md#context-hooks)).
- `install.py --agent claude --hooks` for Claude Code without the plugin (the flag is off unless given; once the
  hooks are installed they run in every session), and a documented manual setup for Codex.

The hooks are built in. In Claude Code they are active automatically: the plugin runs them while it is enabled, and a
`--hooks` install runs them from Claude Code's settings. Codex plugins cannot bring hooks, so in Codex and other agents
`SKILL.md` and the always-on rule carry the rules instead.

These hooks add context only. They never block a prompt or a turn, never exit with code 2, never check or rewrite a
file, and make no network call.

Still forbidden until the owner records a new approval above:

- a native enforcement hook for any host: a Claude Code `Stop` or `PostToolUse` checker, the same in a Codex
  `hooks.json` entry, a Gemini CLI `AfterAgent` hook, or the equivalent in another host;
- any hook event other than the three approved ones;
- a new dependency (runtime or test; `install.py`, `hooks/` and `tests/` stay Python 3.9+ standard library only);
- a new permission requirement beyond the one named in the decision record (a command the agent must be allowed to
  run, a network call, or an API key).

The portable skill folder, `skills/caveman-comments/`, names no hook and holds no host file. The tests in
`tests/test_host_enforcement_design_gate.py` fail if a hook for any other event, a blocking hook, or a dependency
manifest appears.

## Host hook capabilities

Source: the host research of 2026-12-08 with the CLI versions listed in [HOSTS.md](HOSTS.md). Writing this page did not
run any host again. Rows marked "not live-tested" describe what the host offers, not something this project has run.

| Host and version | Hook point | What it would take | State for this project |
|---|---|---|---|
| Claude Code 2.1.339 | `SessionStart`, `SubagentStart`, `UserPromptSubmit` (context) and `Stop` hook (runs when the agent finishes a turn); hooks can also be declared by a plugin | A command hook in the user's or project's settings, or a `hooks` entry shipped with the plugin. The marketplace plugin source is `./skills/caveman-comments` with `strict: false`, so only the two skill files reach the plugin cache; the context hooks are therefore inline in the marketplace entry and read `SKILL.md` from the cache | Context hooks shipped; tested offline only, not live-tested here |
| Codex CLI (`codex-cli`) 0.166.0 | Hooks configured in `hooks.json` | The user must review and trust each hook through the `/hooks` command before it runs. The older `plugin_hooks` mechanism has been removed, so a plugin cannot bring its own hook | Manual setup documented; not live-tested here |
| Gemini CLI 0.64.0 | `AfterAgent` hook | A hook entry in Gemini CLI settings | Blocked: every live session here was refused with `IneligibleTierError` before the model ran, so the hook could not be exercised ([COMPATIBILITY.md](COMPATIBILITY.md)) |
| Antigravity, Copilot, Cursor, Devin, Ollama | Not researched for hooks | Unknown | Unknown; nothing may be claimed |

What this means:

- No single mechanism covers every host. Each host has its own config file, trust step and event name, so hooks are
  per-host files outside the portable skill folder.
- On Codex the user must approve the hook by hand, so it cannot be turned on silently by an installer. `install.py`
  prints where to read about it and writes no Codex hook file.
- On Gemini CLI nothing could be verified, so no Gemini hook ships.

## What a deterministic check can and cannot do

This part explains why the structural checker was deferred. A hook runs a program after the agent writes. Without
calling a model, that program can only check structure, for example:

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

## Options

1. **Context injection (approved, shipped).** Re-state the rules at session start, subagent start and each prompt.
   Nothing is checked; the agent is reminded more often. No dependency beyond `python3`.
2. **Optional structural hook, Claude Code first (deferred).** An opt-in `PostToolUse` or `Stop` hook running a
   standard-library structural check, installed only on request. Needs: a new owner approval, a decision on whether
   it may block the turn, and a live Claude Code test before any "Verified" claim.
3. **Option 2 plus Codex (deferred).** Same check registered in `hooks.json`; documentation must tell the user to
   trust it with `/hooks`. Needs a live Codex test.
4. **Model-graded hook (not approved).** Only this can judge accuracy, meaning or voice. Adds a model call, a network
   dependency and a key or permission. Highest cost and risk.

Gemini CLI `AfterAgent` stays out of every option until a live session can reach the model.
