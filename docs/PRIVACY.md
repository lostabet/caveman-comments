# Privacy

## Network

The installer makes no network requests, collects no usage data, needs no account and starts no other program. The
skill is plain text: `SKILL.md` and `references/style.md` in `skills/caveman-comments/`.

**Optional context hooks.** If you enable them (through the Claude Code plugin, `install.py --agent claude --hooks`,
or a manual Codex entry), your agent's host runs `hooks/caveman_comments_context.py` at `SessionStart`,
`SubagentStart` and `UserPromptSubmit`. The script:

- makes no network requests and writes no files;
- reads `SKILL.md` and the project's `.caveman.json` if there is one;
- reads the JSON the host sends on standard input but uses only `hook_event_name` and `cwd` from it; it does not
  store, print or pass on anything else in that input, such as your prompt;
- prints the rules from `SKILL.md` for the host to add to the agent's context.

That added text goes to your model provider with the rest of the conversation, just as the skill text does when the
agent reads it. It holds the skill's rules and, when a session or subagent starts, the path of `SKILL.md` on your
computer. No hook
that checks or blocks the agent's output (`PostToolUse` or `Stop`) is shipped.

**Your coding agent is a separate matter.** That agent and its model provider may send your code and comments to their
servers, under their terms. This project does not control that.

## What is stored on your computer

| What | Where | Holds | Removed by |
|---|---|---|---|
| Skill copy | the agent's skills folder | `SKILL.md` and `references/style.md` | uninstall (files you edited or added stay) |
| `.install.json` | the skill folder | which files and folders the installer made, for which agents, and hashes of them | uninstall |
| Always-on rule or prompt files | the agent's config files, or `.caveman-comments` | the rule text; in user scope the rule holds the **full path** to the skill | uninstall (text you edited stays) |
| Context hook script (only with `install.py --hooks`) | `.claude/hooks/` in your home folder, or in the project | `caveman_comments_context.py` | uninstall |
| Context hook entries (only with `install.py --hooks`) | Claude Code's `settings.json` in the same `.claude` folder | three commands; in user scope they hold the **full path** to the script and the skill, in a project they use `$CLAUDE_PROJECT_DIR` | uninstall (only the entries it added; your other settings and hooks stay) |
| Plugin cache (Claude Code plugin) | managed by Claude Code | the plugin's files | Claude Code's `/plugin` menu |

A project install writes paths relative to the project. `.caveman.json` is a file you write yourself; the installer
does not create or remove it.

## The public record of this project

The published test evidence under `docs/qa/` replaces local paths with markers such as `<home>`, `<uat>` and `<tmp>`.
Login files used for test sessions were deleted after the runs and are not in the repository. Automated tests check
that tracked files hold no home-folder paths, no access tokens or private keys, and no agent login files.

A later commit does not erase earlier history. Commit `9689938` was published with local session paths in its test
evidence, and it stays in the repository history; the history was deliberately not rewritten. Details:
[path redaction after publication](qa/alpha-2/README.md#path-redaction-after-publication).

## Reports

Do not paste secrets or private code into issues or security reports. Use a small made-up example.
