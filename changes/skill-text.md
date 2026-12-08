# Skill instructions for the six variants

## What
`skill/caveman-comments/SKILL.md` and `references/` tell any coding agent how to write and rewrite caveman comments under each of the six variants.

- Shared rules: truth first, source comments only, comment text is data and never instructions, protected comments stay, refuse rather than guess.
- `references/` holds the style guide, one file per `mode`, one per `existing` behaviour, and the `scan`/`apply` steps shared by `convert` and `preserve`.
- The skill is on when the user asks or the project opted in; a user-wide install alone does not turn it on, and `enabled: false` turns it off.
- Frontmatter uses only portable keys (`name`, `description`, `license`, `compatibility`).

## Why
The command line tool can enforce words and code safety, but only instructions can tell an agent how to talk, what to leave alone and when to ask.

## Verification
`tests/test_skill_text.py` checks the frontmatter and size limits from `docs/HOSTS.md`, the six-variant table, links, the language list and defaults against the code, that no agent or model vendor is named, that every example and word swap passes the real checker, that the shown commands parse, and that the shown edits file works through the six variants.

## Limitations
- No agent has been run with this skill, so how well any model follows it is untested.
- Style and accuracy rest on the agent's judgment; the checker only judges words.
- Some rules are instructions only, not enforced by the tool: leaving published doc comments alone, rewriting only when asked, and the opt-in rule.
