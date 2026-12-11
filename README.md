# Caveman Comments

**Big words bad. Short words good. Code stays the same.**

Install once. Code normally. Get caveman comments.

Version `0.1.0-alpha.1`, an early alpha.

| Caveman | Plain English |
|---|---|
| Skill for code bots. Bot writes code notes like blunt cave man. | A skill that asks your coding agent to write source-code comments in short, blunt, funny caveman English. |
| Notes and docstrings talk funny. Bot talk, code, read-me stay plain. | Comments, docstrings and the prose of doc comments use the caveman voice. Chat replies, code, identifiers, doc tags, types, commit messages, READMEs, error messages and UI text stay in normal English. |
| Tell all. Use small words. Be funny too. | The agent is asked to document code thoroughly, in simple words, and in the caveman voice. Both are mandatory; neither is traded away for the other. |
| No app. No word cop. Bot does work. | One skill folder, an optional installer, Claude Code plugin files, and built-in hooks, active automatically in Claude Code, that only remind the agent of the rules. Nothing checks, blocks or rewrites what your agent writes. |

"Code stays the same" is the aim: the skill is about how comments are worded, not what the code does. It is an
instruction to a model, and nothing enforces it, so read the diff.

The voice is a made-up cartoon caveman. It is not an imitation of any real people or language.

## Purpose and maturity

| Caveman | Plain English |
|---|---|
| Big goal: bot tell all about code, tell it true, and talk like funny cave man. Every time. | The ultimate goal is consistently thorough, meaningful, technically accurate source-code documentation, written in an entertaining cartoon caveman voice. |
| Two musts. Not one. Not pick. | Both requirements are mandatory: thorough documentation and the caveman voice. |
| Alpha lay first stones. Work not done. | The current alpha releases establish the foundation. Both requirements are still under active development. |
| Each bot do it own way. | Current behavior varies between agents. |
| We say only what test show. | Public claims reflect demonstrated capabilities only. |

**Where the project is going.** The aim is that every agent, in every session, documents the source code it writes
thoroughly, meaningfully and with technical accuracy, and does it in the entertaining cartoon caveman voice. That is the
whole product. It is not reached yet.

**Both requirements are mandatory.** Thorough, accurate documentation is required, and the caveman voice is required.
Documentation in plain English fails the voice requirement, however good it is. Funny caveman comments that leave out
what a maintainer needs fail the documentation requirement, however funny they are. The skill ranks neither above the
other, and [Documentation first](#documentation-first) does not make either requirement optional.

**What the alpha releases are.** The current alpha releases establish the foundation: the skill, the install
methods, the purpose-based scope, the `Ug` convention, the built-in context hooks, and a recorded way of testing fresh
sessions. Both requirements are under active development, and the skill text will keep changing until they hold.

**What the product is.** Four parts, one set of rules:

- **The skill**, `skills/caveman-comments/` (`SKILL.md` and `references/style.md`). It is the one canonical copy of
  the rules, written for any agent that reads Agent Skills folders.
- **Built-in context hooks**, `hooks/hooks.json` and `hooks/caveman_comments_context.py`. At `SessionStart`,
  `SubagentStart` and `UserPromptSubmit` they read `SKILL.md` and repeat its mandatory rules to the agent. In Claude
  Code they are active automatically: the plugin runs them while it is enabled, and `install.py --agent claude --hooks`
  adds the same hooks to Claude Code's settings. Codex plugins cannot bring hooks, so in Codex and other agents
  `SKILL.md` and the always-on rule carry the rules instead. The hooks only add context: they never check, block or
  change anything. The owner approved exactly these three events (Option 1 in
  [docs/ENFORCEMENT_GATE.md](docs/ENFORCEMENT_GATE.md)). Hooks that check the agent's output after it writes
  (`PostToolUse` or `Stop`) are deferred: a possible future option, not part of the product.
- **Claude Code plugin files**, [.claude-plugin/](.claude-plugin/plugin.json). They point at the same skill folder.
- **`install.py`**, an optional installer for offline use, an always-on rule, Ollama, and (Claude Code only) the
  context hooks.

One recorded set of live Claude Code sessions has run the context hooks: they delivered the rules, and the output matched
the sessions without hooks ([QA_HISTORY.md, Phase 15](docs/QA_HISTORY.md#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin)).
Automated tests cover them too. See
[docs/INSTALL.md](docs/INSTALL.md#context-hooks).

**Behavior varies between agents.** The same skill does not give the same result everywhere. In the recorded test of
the `0.1.0-alpha.2` candidate, three Claude Code sessions wrote thorough documentation in a strong caveman voice. Two
OpenAI Codex sessions documented every function, but the voice was weak or missing, which fails the voice requirement.
Gemini CLI could not be tested. Details: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) and
[docs/QA_HISTORY.md](docs/QA_HISTORY.md).

**Claims follow evidence.** This README, the website and the docs claim only what a recorded test showed. "Expected"
and "untested" are said where nothing was shown.

**This does not lower the bar.** Saying that the project is an alpha does not weaken any acceptance criterion, does not
turn a failed requirement into a pass, does not authorize the release of `0.1.0-alpha.2`, and does not put off the work
to fix what failed. The `0.1.0-alpha.2` candidate failed its acceptance test, and that result stands until the failures
are fixed and a new test passes.

## Documentation first

The governing idea: **Engineering-grade information delivered in caveman-grade vocabulary.**

The skill treats documentation as an engineering deliverable, not an optional courtesy. It asks the agent to document
source code thoroughly as it writes it: what the code does, why it exists, how it works, what it depends on, and what
happens when things go wrong, with limitations, assumptions, warnings and maintenance notes where they apply. Only the
vocabulary is caveman. The information is not cut down to fit the joke.

The skill sets two goals, and both are mandatory and equal; neither ranks above the other:

- Thorough documentation.
- Entertaining caveman personality.

Useful information is never given up for brevity or humor, and the caveman voice is never given up for length or
formality. The skill applies to any code the agent writes, modifies or refactors, even when the request does not
mention comments, and asks the agent to reread its new or changed code and fill any documentation gaps before it
reports the work as done. There are no comment-length limits and no comment-density quotas.

### What gets the caveman voice

Scope follows **purpose**, not syntax. Text written to explain source code to a human gets the caveman voice, whatever
comment syntax carries it.

| Caveman speech | Stays exactly as it is | Normal English |
|---|---|---|
| Ordinary, block and inline comments; file headers; Python docstrings; the prose in JSDoc, Javadoc, Doxygen and Go doc comments | Code and identifiers, documentation tags, type declarations, functional metadata, executable examples, tool directives, shebangs and SPDX lines | Chat replies, reasoning, commit messages, READMEs and other standalone docs, UI text and error messages |

So in a Python docstring the description is caveman speech, while `Args:` and `Returns:` labels, parameter names,
types and doctest examples stay exact. An error message raised by the code stays in normal English, because the program
shows it to users.

## What it looks like

These examples show the style the skill asks for. They were written by hand and are not recorded output from a model.
Your agent's words will differ. They are short to show the voice; on real code the skill asks for fuller documentation.

A file header in `Styles.html`, before:

```html
<!--
  Master styling engine for the Loyalty Review Hub.
  Ensures accessibility and readability across all 56+ themes.
  Included by Index.html, overridden by Themes.html.
-->
```

After:

```html
<!--
  Big words for boss:
  Makes all looks good on Loyalty Review Hub. Has sizes, moves, and style plan so all 56+ themes easy read.
  Needs: Index.html. Changed by: Themes.html.
-->
```

`retry_cache.py`, before:

```python
# Retrieves values through a cache, retrying failed requests with exponential backoff.
import time

_cache = {}


def get(key, fetch, max_tries=5):
    # Return the cached value immediately if one is available.
    if key in _cache:
        return _cache[key]
    for attempt in range(max_tries):
        try:
            _cache[key] = fetch(key)
            return _cache[key]
        except OSError:
            # Propagate the error once the final attempt has failed.
            if attempt == max_tries - 1:
                raise
            time.sleep(2 ** attempt)  # Double the delay after every failure.
```

After (same code, new comments):

```python
# Get thing, keep thing. Ask fail? Wait, ask again. More fail, more wait.
import time

_cache = {}


def get(key, fetch, max_tries=5):
    # Have it already? Give back now.
    if key in _cache:
        return _cache[key]
    for attempt in range(max_tries):
        try:
            _cache[key] = fetch(key)
            return _cache[key]
        except OSError:
            # Last try fail? Throw error up.
            if attempt == max_tries - 1:
                raise
            time.sleep(2 ** attempt)  # Each fail, wait twice as long.
```

## Who is Ug?

Ug means YOU, the person reading the comment. Ug is not the AI's name, and Ug is not a narrator. When a comment tells
the reader to do something, it addresses the reader as Ug:

- `Ug run` means "You run".
- `Ug check` means "You check".
- `Ug no touch` means "Do not touch".

A comment that only describes what the code does does not use Ug.

## Install

| Caveman | Plain English |
|---|---|
| One line. Done. | The quick install is one command with the standard Agent Skills tool. |
| Want other way? Many ways. You pick. | The other ways below are documented options, not leftovers. Pick the one that suits your setup. |

### Quick install

    npx skills add lostabet/caveman-comments

This uses the open [Agent Skills](https://agentskills.io/specification) tool, which needs Node.js. It copies the
standard `skills/caveman-comments/` folder into the skills folder of the agents you choose. It is the recommended
way, and the one other skills use. This project has not yet recorded a live run of it; see
[Known limitations](#early-alpha-what-to-expect).

Then code as you normally do. Skills load on demand, so an agent uses the skill when its description fits the work,
which for this skill is whenever it writes or changes source code. If you want an explicit rule that is on in every
session, use `install.py` below.

### Other ways to install

| Method | Good for | Needs |
|---|---|---|
| `npx skills add lostabet/caveman-comments` | Most people, any supported agent | Node.js, network |
| Claude Code plugin | Claude Code users who manage plugins in Claude Code | Claude Code, network |
| Native skills folder (manual copy) | Any agent that reads Agent Skills folders, no tools at all | A copy of the files |
| `install.py` (optional) | Offline use, no Node.js, an always-on rule, or Ollama | Python 3.9+ |
| Release download | One exact version | A browser, or the release archive |
| `git clone` | Following the latest changes, contributing | `git` |

**Claude Code plugin.** This repository is also a Claude Code plugin marketplace. In Claude Code:

    /plugin marketplace add lostabet/caveman-comments
    /plugin install caveman-comments@caveman-comments

The plugin points at the same `skills/caveman-comments/` folder. Installing through it has not yet been tried in a live
session.

**Native skills folder (manual install).** The skill is a plain folder that follows the Agent Skills standard. Copy
`skills/caveman-comments/` (both files) into your agent's skills folder, for example `.claude/skills/` in your home
folder for Claude Code, or `.agents/skills/` in your home folder for Codex. The folder for each agent is in [docs/INSTALL.md](docs/INSTALL.md#manual-install).
Nothing else is needed.

**`install.py` (optional).** Use it when you work offline, have no Node.js, want an explicit always-on rule, or want a
system prompt file for Ollama. It needs Python 3.9 or newer, fetches nothing and has no dependencies. From a clone or
an unpacked release:

    git clone https://github.com/lostabet/caveman-comments
    cd caveman-comments
    python3 install.py --agent claude --dry-run
    python3 install.py --agent claude

`--agent` takes `antigravity`, `claude`, `copilot`, `codex` (or `chatgpt`), `cursor`, `windsurf` (or `devin`),
`gemini` or `generic` (or `ollama`). Use `python` or `py` if that is what your system calls Python. `--dry-run` lists
what would change and changes nothing.

By default this installs for your user account, with a short always-on rule, so new sessions in any project are asked
to write caveman comments. Two cases need one more step:

- **Cursor** has no file for user rules. Paste the rule the installer prints into Cursor's settings, or install into a
  project with `--project DIR`.
- **`generic` and `ollama`** get a system prompt file that you load into your tool yourself.

Use one method per skills folder. `install.py` will not overwrite a copy that another tool put there.

**Built-in context hooks.** The Claude Code plugin includes them, and they are active automatically while the plugin
is enabled. Without the plugin, add them for Claude Code with `python3 install.py --agent claude --hooks`; after that
they run automatically in every session, and uninstall removes only the entries it added. Use one source of
hooks per host, or the rules are injected twice. Codex has a manual, untested setup in
[docs/INSTALL.md](docs/INSTALL.md#context-hooks).

**A specific version.** Releases are listed on the
[GitHub releases page](https://github.com/lostabet/caveman-comments/releases). Each release offers source archives of
that exact version, for example
`https://github.com/lostabet/caveman-comments/archive/refs/tags/v0.1.0-alpha.1.zip` once the `v0.1.0-alpha.1` release
is published. In a clone, `git checkout v0.1.0-alpha.1` does the same.

**Offline.** Download a release archive (or make a clone) on a machine with network access and carry it over. Then
either copy `skills/caveman-comments/` into your agent's skills folder by hand, or run `install.py` from the unpacked
folder. Neither step uses the network.

### Turn it off in one project

Put this in `.caveman.json` at the project root:

```json
{"enabled": false}
```

Comments that are already in your code are left alone, unless the agent changes the code they describe or you ask.

All methods, options and the files written for each agent: [docs/INSTALL.md](docs/INSTALL.md).

## Updates and removal

| Caveman | Plain English |
|---|---|
| New skill? Get it same way you got it. Take skill out? Your stuff stay. | Update and remove with the method you installed with. Removing the skill leaves your own files in place. |

- **`npx skills add`:** run the same command again to get the latest version, and use the tool's own remove command
  to take it out (`npx skills --help` lists its commands).
- **Claude Code plugin:** update or uninstall it from the `/plugin` menu in Claude Code.
- **Manual copy:** replace or delete the `caveman-comments` folder you copied.
- **`install.py`:** run the install line again from a newer clone or release to update. To remove:

      python3 install.py uninstall --agent claude --dry-run
      python3 install.py uninstall --agent claude

  Uninstall removes what the installer added. Files you edited or added are left in place and named.

Comments your agent already wrote stay in your code.

## Safety

| Caveman | Plain English |
|---|---|
| No one check bot words. Bot can be wrong. | Nothing verifies that a comment is true, or that the agent changed only comments. |
| Save code in `git` first. Read diff. | Use version control and review every change. |

**Provided as is, without warranty of any kind** (see [LICENSE](LICENSE)). More: [docs/SAFETY.md](docs/SAFETY.md).

## Privacy

| Caveman | Plain English |
|---|---|
| Installer not call out. Hooks not call out. Your bot may. | The installer and the built-in context hooks make no network requests and send no usage data. Your agent and its model provider handle your code under their own terms. |

What is stored on your computer: [docs/PRIVACY.md](docs/PRIVACY.md).

## Which agents

| Caveman | Plain English |
|---|---|
| Two bots tried live: Claude Code and Codex. Rest: paths from maker docs, not tried live. | Claude Code and OpenAI Codex have live tests, on Linux under WSL. For the other agents only installing and uninstalling is tested. |

The skill follows the Agent Skills standard, so these agents are expected to read it: Claude Code, OpenAI Codex,
Google Antigravity, GitHub Copilot, Cursor and Windsurf (Devin Desktop). Gemini CLI asks you to allow a skill before it
activates it. Ollama and other tools that cannot read skill folders need the system prompt that `install.py` writes.
OpenCode is untested. "Expected" is not "tested": only Claude Code on Linux (including WSL) has a live result.

How well a model follows the style depends on the agent and model. The full host and operating system matrix, with
what is verified, expected, host-limited and untested: [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Early alpha: what to expect

| Caveman | Plain English |
|---|---|
| This is first try. Not done. You tell us what bad, we make next one good. | `0.1.0-alpha.1` is an early alpha. Community feedback shapes what the next versions change. |
| Bot not same each time. Some notes great. Some notes meh. | Creative quality is inconsistent: the same agent and model can write lively comments one time and flat ones the next. |
| Bot sometimes use Ug wrong. | The agent sometimes uses Ug incorrectly, for example for the program's user instead of the reader, or in a sentence that describes instead of instructs. |
| No say "always right". No say "works on all bots". | There is no claim of perfect accuracy or of universal compatibility with every agent, model or language. |

The alpha label describes where the project is, not a lower standard. Thorough documentation and the caveman voice are
both mandatory, both are under active development, and the current behavior varies between agents (see
[Purpose and maturity](#purpose-and-maturity)).

Known limitations of this release:

- **Inconsistent creative quality.** The skill is an instruction to a model, so results vary between agents, models
  and sessions. Some comments will be funny and clear, some will be plain, and some may be awkward.
- **Occasional incorrect Ug usage.** [Ug means the reader](#who-is-ug). Models do not always follow that. In the recorded
  tests they sometimes used Ug for the user of the program, or in a sentence that describes what happens instead of
  telling the reader what to do ([docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)).
- **No claim of perfect accuracy.** Nothing checks that a comment is true or complete. A caveman comment can drop or
  bend a fact, so review the diff as you would any generated text.
- **No claim of universal compatibility.** Only Claude Code and Codex have live tests, on Linux under WSL. For the
  other agents only installing and uninstalling is tested; see [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

Install methods not yet tried live: release downloads, and installs on macOS and native Windows. `npx skills add`
and the Claude Code plugin were tried live from a local clone, and installing, updating and removing them from GitHub
worked without a live session. Automated
tests cover `install.py` on Linux, and CI is set up to run them on macOS and Windows.

## Feedback and security

| Caveman | Plain English |
|---|---|
| See bad note? Tell us. Want talk? Come talk. Find hole? Tell us quiet, not loud. | Report problems in Issues, ask and share in Discussions, and report vulnerabilities privately. |

- **Bugs, wrong Ug usage, weak comments, install problems:** open a
  [GitHub issue](https://github.com/lostabet/caveman-comments/issues/new/choose) and pick the form that fits. Each form
  adds its own label; see [CONTRIBUTING.md](CONTRIBUTING.md).
- **Questions, ideas and examples of what your agent wrote:**
  [GitHub Discussions](https://github.com/lostabet/caveman-comments/discussions).
- **Security vulnerabilities:** do not open a public issue. Use
  [private vulnerability reporting](https://github.com/lostabet/caveman-comments/security/advisories/new) (the
  repository's **Security** tab, then **Report a vulnerability**). What counts and what to include:
  [SECURITY.md](SECURITY.md).

## More

- What the agent is told: [SKILL.md](skills/caveman-comments/SKILL.md) and
  [style.md](skills/caveman-comments/references/style.md)
- Claude Code plugin and marketplace manifests: [.claude-plugin/](.claude-plugin/plugin.json). They point at the same
  `skills/caveman-comments/` folder; there is no second copy of the skill.
- The style rules explained: [docs/LANGUAGE.md](docs/LANGUAGE.md); design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Contributing: [CONTRIBUTING.md](CONTRIBUTING.md); conduct: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- Security reports: [SECURITY.md](SECURITY.md); who decides: [docs/GOVERNANCE.md](docs/GOVERNANCE.md)

An earlier, larger version of this project is kept on the `archive/engine-v1` branch. It is not part of this release.
Why it was replaced: [DEVELOPMENT_HISTORY.md](DEVELOPMENT_HISTORY.md) (background reading, not needed to use the skill).

## License

MIT, see [LICENSE](LICENSE). Third-party notices: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This project is not affiliated with or endorsed by any agent or model vendor named here, or by any other project that
uses the word "Caveman".
