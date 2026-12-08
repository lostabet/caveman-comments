# Host facts for the installer

Checked 2026-12-08. Anything marked UNVERIFIED must not be relied on without a live test. Most pages were read through
a summarising fetcher. CLI versions seen: claude 2.1.339, codex 0.166.0, agy 1.5.23, gemini 0.64.0. This research
started no agent session.

## 0. Design consequences
- Skills are loaded on demand everywhere. "Every session" needs an instruction file.
- `.agents/skills/` (project) is read by Antigravity, Codex, Copilot, Cursor, Gemini, Devin; Claude needs `.claude/skills/`.
- Do not assume a name on PATH is the vendor binary; wrappers can shadow it.

## Common SKILL.md rules (https://agentskills.io/specification)
`name` required, 1–64 chars, `a-z0-9-`, no leading/trailing/double hyphen, equals folder name. `description` required, 1–1024. Optional: `license`, `compatibility` (≤500), `metadata` (string map), `allowed-tools`. Keep body under 500 lines. Use only these keys for portability.

## 1. Google Antigravity (app, IDE, `agy`)

**Skills** (https://antigravity.google/docs/skills/): project `.agents/skills/<n>/` (also `.agent/skills`; parents to repo root for app and CLI); user `~/.gemini/config/skills/<n>/`. CLI also reads `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`. `description` required, `name` optional. Preloaded body truncated at 24,000 bytes; per read 800 lines/45 KiB.

**Always-on** (https://antigravity.google/docs/rules/): project `AGENTS.md`/`GEMINI.md` (also under `.agents/`), `.agents/rules/*.md`; user `~/.gemini/{AGENTS,GEMINI}.md`, `~/.gemini/config/{AGENTS,GEMINI}.md`, `~/.gemini/config/rules/*.md`. Files in `rules/` need frontmatter `trigger: always_on|model_decision|glob|manual`, else silently dropped. 24,000 bytes per file; 20,000-token total. Cumulative; no precedence documented. For user scope, an own file `~/.gemini/config/rules/caveman-comments.md` with `trigger: always_on` avoids editing user files.

**Subagents** (https://antigravity.google/docs/subagents.md): no parent history; safety scopes inherited; custom agents' `skills`/`plugins` default `[]`. Inheritance of rules and skills: UNVERIFIED.

## 2. Claude Code

**Skills** (https://code.claude.com/docs/en/skills): user `~/.claude/skills/<n>/`; project `.claude/skills/<n>/` (cwd up to repo root). Personal beats project. `description`+`when_to_use` truncated at 1,536 chars in listing. After compaction, re-attached skills keep first 5,000 tokens each. Symlinked skill folders work.

**Always-on** (https://code.claude.com/docs/en/memory): managed, then `~/.claude/CLAUDE.md`, then `./CLAUDE.md` or `./.claude/CLAUDE.md`, `./CLAUDE.local.md`; also `~/.claude/rules/*.md`, `.claude/rules/*.md`. Concatenated, closer read last. Target under 200 lines (guidance). `@path` imports, depth 4. `AGENTS.md` is read by default only if no project CLAUDE.md/CLAUDE.local.md exists. A user rules file in `~/.claude/rules/` is the non-destructive route.

**Subagents** (https://code.claude.com/docs/en/sub-agents): receive the CLAUDE.md hierarchy and rules, except built-in Explore, Plan, web-fetch (and `omitClaudeMd`).

## 3. GitHub Copilot (CLI and VS Code)
`copilot --help` not checked (CLI not installed).

**Skills** (https://docs.github.com/en/copilot/concepts/agents/about-agent-skills): project `.github/skills`, `.claude/skills`, `.agents/skills`; user `~/.copilot/skills`, `~/.agents/skills`. VS Code Copilot harness table lists `.github/skills`, `~/.copilot/skills`; name ≤64 matching folder, description ≤1024 (https://code.visualstudio.com/docs/agents/reference/agent-skills-reference).

**Always-on** (https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions): user `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/**/*.instructions.md` (`$COPILOT_HOME` overrides); project `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md` (`applyTo` frontmatter), `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`. Combined, no general precedence; size limit none stated. VS Code reads different files per harness (https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference).

**Subagents**: instruction-file inheritance UNVERIFIED.

## 4. OpenAI Codex CLI

**Skills** (https://learn.chatgpt.com/docs/build-skills): project `.agents/skills` (cwd up to root); user `~/.agents/skills`; admin `/etc/codex/skills`. `name`, `description` required. Listing budget 2% of context (8,000 chars if unknown). Symlinks followed.

**Always-on** (https://learn.chatgpt.com/docs/agent-configuration/agents-md): `$CODEX_HOME` (default `~/.codex`) `AGENTS.override.md` else `AGENTS.md`; then per directory root→cwd: override, `AGENTS.md`, fallback names; one per directory; later wins. `project_doc_max_bytes` 32 KiB. An existing override file hides `AGENTS.md`: installer must detect it.

**Subagents** (https://learn.chatgpt.com/docs/agent-configuration/subagents): skills inherit. AGENTS.md inheritance UNVERIFIED.

## 5. Cursor
`cursor.com/docs/...` now redirects to `docs.grok.com/build/agents-window/...`.
- Skills (https://docs.grok.com/build/agents-window/skills): `.agents/skills`, `.cursor/skills`, same under `~`; also reads `.claude/skills`, `.codex/skills`. `name`, `description` required.
- Rules (https://docs.grok.com/build/agents-window/rules): `.cursor/rules/*.mdc` with `alwaysApply: true`; `AGENTS.md`. User rules are set in the UI (no file documented). Team > project > user. Under 500 lines advised.

## 6. Windsurf (now Devin Desktop)
Cascade is legacy and can no longer start conversations (https://docs.devin.ai/desktop/cascade/cascade). Target Devin Local.
- Skills (https://docs.devin.ai/desktop/cascade/skills): `.devin/skills`, `.agents/skills`, `.windsurf/skills`; user `~/.config/devin/skills`, `~/.agents/skills`.
- Rules (https://docs.devin.ai/desktop/cascade/memories): `AGENTS.md`; `.devin/rules/*.md` with `trigger: always_on`; `~/.devin/rules/*.md`. No limit stated.
- Subagents: UNVERIFIED.

## 7. Gemini CLI
Consumer service stopped 2026-06-18; enterprise licences and paid API keys keep it (https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).
- Skills (https://geminicli.com/docs/cli/skills/): `.gemini/skills` or `.agents/skills`, same under `~`; `.agents` wins. Activation asks the user.
- Always-on (https://geminicli.com/docs/cli/gemini-md/): `~/.gemini/GEMINI.md`, workspace and parents; `context.fileName` configurable. No limit stated.
- Subagents: UNVERIFIED.

## 8. Generic / Ollama
Ollama's integration page lists agents run via `ollama launch` (https://docs.ollama.com/integrations); no Ollama skill mechanism found there. Portable path: put the prompt in a Modelfile `SYSTEM """..."""` (https://docs.ollama.com/modelfile).

## 9. GitHub Actions pins (`git ls-remote`, 2026-12-08)
| Action | Tag | Commit SHA |
|---|---|---|
| actions/checkout (https://github.com/actions/checkout/releases/tag/v7.0.1) | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| actions/setup-python (https://github.com/actions/setup-python/releases/tag/v7.1.0) | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| actions/upload-pages-artifact (https://github.com/actions/upload-pages-artifact/releases/tag/v5.0.0) | v5.0.0 | `fc324d3547104276b827a68afc52ff2a11cc49c9` |
| actions/deploy-pages (https://github.com/actions/deploy-pages/releases/tag/v5.0.1) | v5.0.1 | `368f82528645a54fb793d4d04e342629a3f51346` |

`upload-pages-artifact` excludes dotfiles unless `include-hidden-files: true` (https://github.com/actions/upload-pages-artifact/blob/v5.0.0/action.yml). Whether CPython 3.9 is still installable on current runners: UNVERIFIED.
