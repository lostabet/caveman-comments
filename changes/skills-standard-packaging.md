# Standard skill packaging and Claude Code plugin manifests

## What
The skill now lives at `skills/caveman-comments/` and has Agent Skills front matter. Its new description tells
agents to use it whenever they create, modify, maintain or document source code. `.claude-plugin/plugin.json` and
`.claude-plugin/marketplace.json` list that same folder as the plugin's skill.

- `skill/caveman-comments/` moved to `skills/caveman-comments/`. That folder holds the only `SKILL.md` and
  `references/style.md`. `install.py` copies from the new path, and its behavior and output are unchanged.
- The front matter follows the [Agent Skills specification](https://agentskills.io/specification). It keeps
  `name: caveman-comments` and `license: MIT` and adds `metadata` (`author: lostabet`, `version: 0.1.0-alpha.1`).
- The `description` (under 1024 characters) now says the skill applies whenever an agent creates, modifies,
  maintains or documents source code. That covers comments, docstrings, doc comments and the prose of structured
  code documentation. It also says what stays normal English: chat, code, identifiers, doc tags, types, error
  messages, commit messages and standalone docs.
- The body of `SKILL.md` and all of `references/style.md` are unchanged. That includes Scope, the three creative
  paragraphs, the Ug convention, Documentation first and Leave alone.
- Tests, README, CONTRIBUTING, `docs/ARCHITECTURE.md`, `docs/LANGUAGE.md` and the website link use the new path.

## Why
`skills/<name>/SKILL.md` is the layout that Agent Skills tools and Claude Code plugins expect. An agent decides
whether to load a skill from its description alone. The old one-line description did not say when the skill
applies, so the agent might not recognize that a coding task needs it. The plugin manifests let Claude Code users
install the skill from this repository without `install.py`. They point at the canonical folder, so there is no
second copy to drift.

## Verification
`tests/test_skills_standard_packaging.py` checks the following:
- The front matter uses only keys the specification allows.
- The name fits the specification's pattern and matches its folder and `install.NAME`.
- The license is MIT, and the metadata author and version are as listed above.
- The description is non-empty, has at most 1024 characters and contains no angle brackets. It names when to use
  the skill and what stays normal.
- The body sections are still present and in order.
- `skills/caveman-comments/SKILL.md` is the only `SKILL.md` in the repository, and `skill/` is gone.
- `install.SOURCE` points at the canonical folder.
- Both manifests parse. They agree on name, version and license, list only `./skills/caveman-comments`, and hold
  no emails or local paths.

The existing tests point at the new path and still pass, with no test weakened.

## Limitations
The manifests were checked offline for shape only. Adding this repository as a Claude Code marketplace and
installing the plugin from it has not been tried in a live session. Whether the new description makes agents load
the skill more often has not been measured.
