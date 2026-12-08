# Caveman Comments

**Big words bad. Short words good. Code stays the same.**

| Caveman | Plain English |
|---|---|
| This is a skill for code bots. It makes notes in code short and blunt. | An agent skill that has your coding agent write source comments in short, blunt caveman English. |
| It is not an app. Your bot does the talk. A small tool checks the words. | It is not a standalone app and has no model of its own. Your agent writes; a bundled Python script checks words and applies rewrites. |
| Bot is told: true comes first. If short talk is not true, the old note stays. | The agent is told to put accuracy first and to leave a comment alone if it cannot be both true and short. |

The voice is a made-up, pop-culture caveman. It is not an imitation of any real people or language. English only.

## What it looks like

Before:

```python
# Initialize the retry counter before entering the loop.
retries = 0
```

After:

```python
# set `retries` to 0, then loop.
retries = 0
```

The checker on the first file:

```text
src/a.py:1: comment 0: `Initialize`: two or more syllables
src/a.py:1: comment 0: `retry`: two or more syllables
src/a.py:1: comment 0: `counter`: two or more syllables
src/a.py:1: comment 0: `before`: two or more syllables
src/a.py:1: comment 0: `entering`: two or more syllables
```

The checker counts syllables. It does not judge whether a comment is true or sounds like a caveman; that is left to
the agent and to you. More examples: [docs/VARIANTS.md](docs/VARIANTS.md#examples).

## Install

| Caveman | Plain English |
|---|---|
| Grab the files. Run one line. Add `--dry-run` to look first. | You need a clone of this repository and Python 3.9 or newer. Nothing is fetched and there are no packages to add. |

Get the files, then work from the clone:

    git clone https://github.com/lostabet/caveman-comments
    cd caveman-comments
    python3 install.py --agent claude --dry-run
    python3 install.py --agent claude

`--agent` takes `antigravity`, `claude`, `copilot`, `codex` (or `chatgpt`), `cursor`, `windsurf` (or `devin`),
`gemini` or `generic` (or `ollama`). Use `python` or `py` if that is what your system calls Python.

By default the skill is installed for your user account and stays **off** until you ask for it or a project has a
`.caveman.json`. To turn it on for a project, put this file at the project root:

```json
{"enabled": true}
```

All options and the files written for each agent: [docs/INSTALL.md](docs/INSTALL.md).

## Uninstall

| Caveman | Plain English |
|---|---|
| Want old notes back? Get them back first. Then take the skill out. | If you used `preserve`, restore the original comments before you uninstall. |

    python3 install.py uninstall --agent claude --dry-run
    python3 install.py uninstall --agent claude

Files you edited or added are left in place and named. Preservation records (`.caveman/` in a project) and the hooks'
state folder are not removed.

## Variants

| Caveman | Plain English |
|---|---|
| Pick the words. Pick what we do with old notes. | `mode` sets the word rule. `existing` sets what happens to comments that were already there. |

| Variant | Words | Old comments |
|---|---|---|
| `practical+leave` (default) | one syllable, plus listed tech terms | not restyled |
| `practical+convert` | one syllable, plus listed tech terms | rewritten when you ask; no record |
| `practical+preserve` | one syllable, plus listed tech terms | rewritten when you ask; originals recorded |
| `strict+leave` | one syllable | not restyled |
| `strict+convert` | one syllable | rewritten when you ask; no record |
| `strict+preserve` | one syllable | rewritten when you ask; originals recorded |

New comments are caveman in all six. Hook enforcement is a separate setting: `off`, `warn` (default) or `strict`.
How to choose and set them: [docs/VARIANTS.md](docs/VARIANTS.md).

## What it reads

JavaScript, TypeScript, CSS, Python, shell (`sh`, `bash`), YAML, TOML, PowerShell, Lua, SQL and HTML. JSX and TSX are
not supported. A file the tool cannot read with certainty is skipped, and some valid files are skipped.

## Safety

| Caveman | Plain English |
|---|---|
| Not sure? Then we do not touch it. | The tool refuses rather than guesses. |
| Law text, tool marks and to-do notes stay. | Licence text, tool directives, `TODO` notes, URLs, commented-out code and other special comments are protected. |
| The tool can be wrong. Save your code in `git` first, and read the diff. | The checks lower risk; they do not prove an edit is safe. |

The checks cover the tool's own `apply` and `restore` commands. They do not cover edits your agent makes with its own
editor. What is checked and what is not: [docs/SAFETY.md](docs/SAFETY.md).

**Provided as is, without warranty of any kind** (see [LICENSE](LICENSE)). Use version control and review every change.

## Privacy

| Caveman | Plain English |
|---|---|
| This tool does not call out. Your bot may. | The installer and scripts make no network requests and send no usage data. Your agent and its model provider handle your code under their own terms. |

What is stored on your computer: [docs/PRIVACY.md](docs/PRIVACY.md).

## Which agents

| Caveman | Plain English |
|---|---|
| We built for lots of bots. We ran three live. The rest, not yet. | Claude Code, Codex CLI and Antigravity CLI were tried in short live sessions. **Other adapters have not been run inside a live agent.** |

What each agent gets, and what is unconfirmed: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## More

- Word rules (language spec): [docs/LANGUAGE.md](docs/LANGUAGE.md); style guide:
  [style.md](skill/caveman-comments/references/style.md)
- What the agent is told: [SKILL.md](skill/caveman-comments/SKILL.md)
- Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md); hooks: [docs/HOOKS.md](docs/HOOKS.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md); conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- Security reports: [SECURITY.md](SECURITY.md); who decides: [docs/GOVERNANCE.md](docs/GOVERNANCE.md)

## License

MIT, see [LICENSE](LICENSE). The word check uses the CMU Pronouncing Dictionary, which keeps its own terms:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This project is not affiliated with or endorsed by any agent or model vendor named here, or by any other project that
uses the word "Caveman".
