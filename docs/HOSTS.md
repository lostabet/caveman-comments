# Host facts for installer and hook adapters

Checked 2026-12-08. Anything marked UNVERIFIED must not be coded against without a live test. Most pages were read through a summarising fetcher (Antigravity hooks/subagents and the changelogs were checked as raw text), so test each adapter against a captured real payload. CLI versions seen: claude 2.1.339, codex 0.166.0, agy 1.5.23, gemini 0.64.0. No agent session was started.

## 0. Design consequences
- Skills are loaded on demand everywhere. "Every session" needs an instruction file or a SessionStart-type hook.
- Post-edit feedback: Claude, Codex, Copilot, Cursor, Devin and Gemini can add context after a tool. Antigravity's documented PostToolUse output is `{}`.
- Double firing: Copilot and Devin also read `.claude/settings*.json` hooks (sources in sections 3, 6). De-duplicate in the script.
- `.agents/skills/` (project) is read by Antigravity, Codex, Copilot, Cursor, Gemini, Devin; Claude needs `.claude/skills/`.
- Do not assume a name on PATH is the vendor binary; wrappers can shadow it.

## Common SKILL.md rules (https://agentskills.io/specification)
`name` required, 1–64 chars, `a-z0-9-`, no leading/trailing/double hyphen, equals folder name. `description` required, 1–1024. Optional: `license`, `compatibility` (≤500), `metadata` (string map), `allowed-tools`. Keep body under 500 lines. Use only these keys for portability.

## 1. Google Antigravity (app, IDE, `agy`)

**Skills** (https://antigravity.google/docs/skills/): project `.agents/skills/<n>/` (also `.agent/skills`; parents to repo root for app and CLI); user `~/.gemini/config/skills/<n>/`. CLI also reads `~/.gemini/antigravity-cli/skills/` and `~/.gemini/skills/`. `description` required, `name` optional. Preloaded body truncated at 24,000 bytes; per read 800 lines/45 KiB.

**Always-on** (https://antigravity.google/docs/rules/): project `AGENTS.md`/`GEMINI.md` (also under `.agents/`), `.agents/rules/*.md`; user `~/.gemini/{AGENTS,GEMINI}.md`, `~/.gemini/config/{AGENTS,GEMINI}.md`, `~/.gemini/config/rules/*.md`. Files in `rules/` need frontmatter `trigger: always_on|model_decision|glob|manual`, else silently dropped. 24,000 bytes per file; 20,000-token total. Cumulative; no precedence documented. For user scope, an own file `~/.gemini/config/rules/caveman-comments.md` with `trigger: always_on` avoids editing user files.

**Hooks** (https://antigravity.google/docs/hooks/): project `.agents/hooks.json`; user `~/.gemini/config/hooks.json`; plugin `hooks.json`. Top level maps a hook name to events (no Claude-style `"hooks"` wrapper):
```json
{"caveman-comments": {
  "enabled": true,
  "SessionStart":  [{"type":"command","command":"...","timeout":30}],
  "PreInvocation": [{"type":"command","command":"..."}],
  "PostToolUse":   [{"matcher":"write_file|edit_file","hooks":[{"type":"command","command":"..."}]}]
}}
```
Events: `SessionStart, PreToolUse, PostToolUse, PreInvocation, PostInvocation, Stop`. Only `type: command`; timeout in seconds, default 30. Matcher is a regex on the tool name; old names `write_to_file`/`replace_file_content` do not match.
- stdin (camelCase), all events: `conversationId, workspacePaths, transcriptPath, artifactDirectoryPath, modelName, lastUserInput, hookEventName, cwd`. `cwd` is the agent's, not the hook process's.
- PostToolUse adds `toolCall{id,name,args}, stepIdx, error`. Args: `write_file{Path,Content,Overwrite,Append}`, `edit_file{Path,Target,Replacement}`.
- PreInvocation adds `invocationNum, initialNumSteps`.
- SessionStart/PreInvocation output: `{"injectSteps":[{"userMessage":"..."}]}`; also `{"systemMessage":{"systemMessage":"..."}}` items. Injected steps persist in history.
- Stop output: `{"decision":"continue","reason":"..."}`; check input `continuationActive` to avoid loops.
- PreToolUse output: `decision` = `allow|auto_approve|deny|ask|force_ask|deny_unless_prior_grant`, `reason`.

Changelog (https://github.com/google-antigravity/antigravity-cli/blob/main/CHANGELOG.md), newer than the docs page:
- PostToolUse can return `overwriteResult`; input has `result` and `rootConversationId` (also inside subagents). Shapes UNVERIFIED.
- Windows: hook commands go to `cmd.exe` exactly as written.
- Workspace hooks load after the folder is trusted.
- User/workspace PreToolUse hooks fail open on errors.
- `edit_file` now applies multiple edits per call; multi-edit args UNVERIFIED. Read `Path` from disk.
- Compaction or resume event: none documented.

Adapter: PostToolUse records findings keyed by `conversationId`; next PreInvocation injects them once. Plugin hooks run with cwd = plugin root; non-zero exit is ignored (https://antigravity.google/docs/build-plugins/). Cwd for non-plugin hooks UNVERIFIED: use absolute paths.

**Subagents** (https://antigravity.google/docs/subagents.md): no parent history; safety scopes inherited; custom agents' `skills`/`plugins` default `[]`. Inheritance of rules and skills: UNVERIFIED. Hooks run inside subagents per the changelog.

## 2. Claude Code

**Skills** (https://code.claude.com/docs/en/skills): user `~/.claude/skills/<n>/`; project `.claude/skills/<n>/` (cwd up to repo root). Personal beats project. `description`+`when_to_use` truncated at 1,536 chars in listing. After compaction, re-attached skills keep first 5,000 tokens each. Symlinked skill folders work.

**Always-on** (https://code.claude.com/docs/en/memory): managed, then `~/.claude/CLAUDE.md`, then `./CLAUDE.md` or `./.claude/CLAUDE.md`, `./CLAUDE.local.md`; also `~/.claude/rules/*.md`, `.claude/rules/*.md`. Concatenated, closer read last. Target under 200 lines (guidance). `@path` imports, depth 4. `AGENTS.md` is read by default only if no project CLAUDE.md/CLAUDE.local.md exists. A user rules file in `~/.claude/rules/` is the non-destructive route.

**Hooks** (https://code.claude.com/docs/en/hooks): `~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`.
```json
{"hooks":{
 "SessionStart":[{"matcher":"startup|resume|clear|compact|fork","hooks":[{"type":"command","command":"python3","args":["/abs/hook.py"],"timeout":30}]}],
 "SubagentStart":[{"hooks":[{"type":"command","command":"python3","args":["/abs/hook.py"]}]}],
 "PostToolUse":[{"matcher":"Edit|Write","hooks":[{"type":"command","command":"python3","args":["/abs/hook.py"]}]}]
}}
```
- stdin: `session_id, transcript_path, cwd, hook_event_name, permission_mode` (not on every event); inside subagents `agent_id, agent_type`. SessionStart: `source`. PostToolUse: `tool_name, tool_input, tool_response, tool_use_id`. Write input `file_path, content`; Edit `file_path, old_string, new_string, replace_all`. `file_path` is absolute (backslashes on Windows). NotebookEdit fields UNVERIFIED.
- Inject: `{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"..."}}` (same for SessionStart, SubagentStart). Cap 10,000 chars. Phrase as facts, not commands.
- PostToolUse block: `{"decision":"block","reason":"..."}` or exit 2 with stderr. The edit has already happened.
- PostCompact cannot add context; use SessionStart `compact`.
- Windows: with `args` there is no shell and `command` must be a real `.exe`. Without `args`: Git Bash, else PowerShell. `shell: "bash"|"powershell"`. The interpreter name (`python3`/`python`/`py`) should be resolved at install time.
- Trust: interactive sessions hold all settings hooks until workspace trust is accepted; `-p`/SDK treats folder as trusted.
- Timeout default 600 s.

**Subagents** (https://code.claude.com/docs/en/sub-agents): receive the CLAUDE.md hierarchy and rules, except built-in Explore, Plan, web-fetch (and `omitClaudeMd`). Settings hooks fire for subagent tool calls. SubagentStart can inject context (web-fetch: managed hooks only).

## 3. GitHub Copilot (CLI and VS Code)
`copilot --help` not checked (CLI not installed).

**Skills** (https://docs.github.com/en/copilot/concepts/agents/about-agent-skills): project `.github/skills`, `.claude/skills`, `.agents/skills`; user `~/.copilot/skills`, `~/.agents/skills`. VS Code Copilot harness table lists `.github/skills`, `~/.copilot/skills`; name ≤64 matching folder, description ≤1024 (https://code.visualstudio.com/docs/agents/reference/agent-skills-reference).

**Always-on** (https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions): user `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/**/*.instructions.md` (`$COPILOT_HOME` overrides); project `.github/copilot-instructions.md`, `.github/instructions/**/*.instructions.md` (`applyTo` frontmatter), `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`. Combined, no general precedence; size limit none stated. VS Code reads different files per harness (https://code.visualstudio.com/docs/agents/reference/custom-instructions-reference).

**Hooks** (https://docs.github.com/en/copilot/reference/hooks-configuration): project `.github/hooks/*.json`; user `~/.copilot/hooks/*.json`; also inline in Copilot settings and `.claude/settings*.json`.
```json
{"version":1,"hooks":{
 "sessionStart":[{"type":"command","bash":"...","powershell":"...","timeoutSec":30}],
 "subagentStart":[{"type":"command","bash":"...","powershell":"..."}],
 "postToolUse":[{"type":"command","matcher":"edit|create","bash":"...","powershell":"..."}]
}}
```
- Matcher is a whole-value regex. Tools: `edit, create, view, bash, powershell, task`, …; `apply_patch` appears in the Claude-name mapping.
- camelCase stdin: sessionStart `{sessionId,timestamp,cwd,source: startup|resume|new,initialPrompt?}`; postToolUse `{sessionId,timestamp,cwd,toolName,toolArgs,toolResult{resultType,textResultForLlm}}`. PascalCase event names give snake_case (`hook_event_name, session_id, tool_name, tool_input, tool_result`).
- `toolArgs` field names for edit/create: UNVERIFIED.
- Output is top-level: `{"additionalContext":"..."}` (sessionStart, subagentStart, postToolUse; postToolUse cap 10 KB). Block/continue: `agentStop` `{"decision":"block","reason":"..."}`, with input `stop_hook_active`.
- Exit 0 parses JSON; exit 2 warns (denies for preToolUse); other non-zero fails open except preToolUse.
- Compaction: only `preCompact`; no post-compaction event listed.
- Trust: repository hooks need a trusted folder. Cloud agent runs only `.github/hooks`, `bash`/`command`.

**VS Code** (https://code.visualstudio.com/docs/copilot/customization/hooks): hooks are Preview; same locations; `chat.useHooks:false` disables repository hooks. VS Code edit-tool names and args: UNVERIFIED.

**Subagents**: `subagentStart` injects context; subagent-fired hooks carry `agentId`/`agentType`. Instruction-file inheritance UNVERIFIED.

## 4. OpenAI Codex CLI

**Skills** (https://learn.chatgpt.com/docs/build-skills): project `.agents/skills` (cwd up to root); user `~/.agents/skills`; admin `/etc/codex/skills`. `name`, `description` required. Listing budget 2% of context (8,000 chars if unknown). Symlinks followed.

**Always-on** (https://learn.chatgpt.com/docs/agent-configuration/agents-md): `$CODEX_HOME` (default `~/.codex`) `AGENTS.override.md` else `AGENTS.md`; then per directory root→cwd: override, `AGENTS.md`, fallback names; one per directory; later wins. `project_doc_max_bytes` 32 KiB. An existing override file hides `AGENTS.md`: installer must detect it.

**Hooks** (https://learn.chatgpt.com/docs/hooks): `~/.codex/hooks.json`, `.codex/hooks.json`, or `[hooks]` in `config.toml`. `codex features list` shows `hooks` stable, on. Disable: `[features] hooks=false`.
```json
{"hooks":{
 "SessionStart":[{"matcher":"startup|resume|clear|compact|fork","hooks":[{"type":"command","command":"...","commandWindows":"...","timeout":30}]}],
 "SubagentStart":[{"hooks":[{"type":"command","command":"..."}]}],
 "PostToolUse":[{"matcher":"apply_patch|Edit|Write","hooks":[{"type":"command","command":"..."}]}]
}}
```
- stdin: `session_id, transcript_path, cwd, hook_event_name, model` (+`permission_mode`, `turn_id` on some). SessionStart `source`; SubagentStart `agent_id, agent_type`; PostToolUse `tool_name, tool_use_id, tool_input, tool_response`.
- For `apply_patch`, the patch text is `tool_input.command`; parse it for file paths.
- Inject: `hookSpecificOutput.{hookEventName,additionalContext}`; over about 2,500 tokens spills to a file.
- PostToolUse `{"decision":"block","reason":"..."}` or exit 2 replaces the tool result; no undo.
- Trust: non-managed hooks do not run until reviewed in `/hooks`; trust is hash-bound, so every installer upgrade that changes the command needs re-review. Project hooks need a trusted project. Tell the user.
- Windows: `commandWindows` override; shell used UNVERIFIED.

**Subagents** (https://learn.chatgpt.com/docs/agent-configuration/subagents): skills inherit. AGENTS.md inheritance UNVERIFIED. SubagentStart exists; whether PostToolUse fires for subagent edits is UNVERIFIED (docs say subagent hooks use the parent session id).

## 5. Cursor
`cursor.com/docs/...` now redirects to `docs.grok.com/build/agents-window/...`.
- Skills (https://docs.grok.com/build/agents-window/skills): `.agents/skills`, `.cursor/skills`, same under `~`; also reads `.claude/skills`, `.codex/skills`. `name`, `description` required.
- Rules (https://docs.grok.com/build/agents-window/rules): `.cursor/rules/*.mdc` with `alwaysApply: true`; `AGENTS.md`. User rules are set in the UI (no file documented). Team > project > user. Under 500 lines advised.
- Hooks (https://docs.grok.com/build/agents-window/hooks): `~/.cursor/hooks.json`, `.cursor/hooks.json`: `{"version":1,"hooks":{"sessionStart":[{"command":"..."}],"postToolUse":[{"command":"...","matcher":"..."}]}}`. stdin has `conversation_id, hook_event_name, workspace_roots`; tool hooks `tool_name, tool_input`; `afterFileEdit` `file_path, edits`. Output `{"additional_context":"..."}` on sessionStart/postToolUse. Exit 2 blocks. Windows runs via PowerShell. Edit tool names UNVERIFIED. `subagentStart` is allow/deny only. Trust statements conflict: UNVERIFIED.

## 6. Windsurf (now Devin Desktop)
Cascade is legacy and can no longer start conversations (https://docs.devin.ai/desktop/cascade/cascade). Target Devin Local.
- Skills (https://docs.devin.ai/desktop/cascade/skills): `.devin/skills`, `.agents/skills`, `.windsurf/skills`; user `~/.config/devin/skills`, `~/.agents/skills`.
- Rules (https://docs.devin.ai/desktop/cascade/memories): `AGENTS.md`; `.devin/rules/*.md` with `trigger: always_on`; `~/.devin/rules/*.md`. No limit stated.
- Hooks (https://docs.devin.ai/cli/extensibility/hooks/overview.md): `.devin/hooks.v1.json` (events at top level); `.devin/config.json` or `~/.config/devin/config.json` under `hooks` (Windows `%APPDATA%\devin\config.json`); `.claude` files too. Claude-like entries; events `SessionStart, PostToolUse, PostCompaction`, …; inject `hookSpecificOutput.additionalContext`; exit 2 blocks. Edit tool names, subagents: UNVERIFIED.

## 7. Gemini CLI
Consumer service stopped 2026-06-18; enterprise licences and paid API keys keep it (https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).
- Skills (https://geminicli.com/docs/cli/skills/): `.gemini/skills` or `.agents/skills`, same under `~`; `.agents` wins. Activation asks the user.
- Always-on (https://geminicli.com/docs/cli/gemini-md/): `~/.gemini/GEMINI.md`, workspace and parents; `context.fileName` configurable. No limit stated.
- Hooks (https://geminicli.com/docs/hooks/, /reference/): `.gemini/settings.json` > `~/.gemini/settings.json` > system. `{"hooks":{"AfterTool":[{"matcher":"write_file|replace","hooks":[{"type":"command","command":"...","timeout":5000}]}]}}` (ms, default 60000). `SessionStart` sources `startup|resume|clear`. Inject `hookSpecificOutput.additionalContext`; stdout must be JSON only; exit 2 blocks. Changed project hooks trigger an untrusted warning. Windows, subagents: UNVERIFIED.

## 8. Generic / Ollama
Ollama's integration page lists agents run via `ollama launch` (https://docs.ollama.com/integrations); no Ollama skill or hook mechanism found there. Portable path: put the prompt in a Modelfile `SYSTEM """..."""` (https://docs.ollama.com/modelfile) and run the checker by CLI.

## 9. GitHub Actions pins (`git ls-remote`, 2026-12-08)
| Action | Tag | Commit SHA |
|---|---|---|
| actions/checkout (https://github.com/actions/checkout/releases/tag/v7.0.1) | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| actions/setup-python (https://github.com/actions/setup-python/releases/tag/v7.1.0) | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| actions/upload-pages-artifact (https://github.com/actions/upload-pages-artifact/releases/tag/v5.0.0) | v5.0.0 | `fc324d3547104276b827a68afc52ff2a11cc49c9` |
| actions/deploy-pages (https://github.com/actions/deploy-pages/releases/tag/v5.0.1) | v5.0.1 | `368f82528645a54fb793d4d04e342629a3f51346` |

`upload-pages-artifact` excludes dotfiles unless `include-hidden-files: true` (https://github.com/actions/upload-pages-artifact/blob/v5.0.0/action.yml). Whether CPython 3.9 is still installable on current runners: UNVERIFIED.

## 10. Name check
- GitHub repository search for `caveman-comments` in names returned 0 (https://github.com/search?q=caveman-comments&type=repositories). PyPI and npm return 404 (https://pypi.org/pypi/caveman-comments/json, https://registry.npmjs.org/caveman-comments).
- https://github.com/JuliusBrussee/caveman: Apache-2.0 (older parts MIT, see LICENSING.md). No source-comment-writing feature seen in the skill list or core skill; it tells agents not to shorten existing comments, and `caveman-review` writes review comments. Not every file was read.
- **Trademark risk, owner decision needed.** https://github.com/JuliusBrussee/caveman/blob/main/TRADEMARKS.md claims "Caveman" (applications pending, Nice classes 9 and 42) and says naming your own product "Caveman" or anything confusingly similar needs permission. `caveman-comments` is plausibly covered. Rename or ask permission before publishing. This is not legal advice.
