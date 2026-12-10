# Caveman Comments

**Big words bad. Short words good. Code stays the same.**

Install once. Code normally. Get caveman comments.

Version `0.1.0-alpha.1`, an early alpha.

| Caveman | Plain English |
|---|---|
| Skill for code bots. Bot writes code notes like blunt cave man. | A skill that asks your coding agent to write source-code comments in short, blunt, funny caveman English. |
| Notes and docstrings talk funny. Bot talk, code, read-me stay plain. | Comments, docstrings and the prose of doc comments use the caveman voice. Chat replies, code, identifiers, doc tags, types, commit messages, READMEs, error messages and UI text stay in normal English. |
| Tell all. Use small words. | The agent is asked to document code thoroughly, in simple words. Humor comes last. |
| No app. No word cop. Bot does work. | Two text files and an installer. Nothing checks or rewrites what your agent writes. |

"Code stays the same" is the aim: the skill is about how comments are worded, not what the code does. It is an
instruction to a model, and nothing enforces it, so read the diff.

The voice is a made-up cartoon caveman. It is not an imitation of any real people or language.

## Documentation first

The governing idea: **Engineering-grade information delivered in caveman-grade vocabulary.**

The skill treats documentation as an engineering deliverable, not an optional courtesy. It asks the agent to document
source code thoroughly as it writes it: what the code does, why it exists, how it works, what it depends on, and what
happens when things go wrong, with limitations, assumptions, warnings and maintenance notes where they apply. Only the
vocabulary is caveman. The information is not cut down to fit the joke.

When these goals pull against each other, the skill puts them in this order:

1. Thorough documentation.
2. Accurate and complete communication.
3. Simple language.
4. Entertaining caveman personality.

There are no comment-length limits and no comment-density quotas.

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
| Grab files. Run one line. Want look first? Add `--dry-run`. | You need a clone of this repository and Python 3.9 or newer. The installer fetches nothing and has no dependencies. |

    git clone https://github.com/lostabet/caveman-comments
    cd caveman-comments
    python3 install.py --agent claude --dry-run
    python3 install.py --agent claude

`--agent` takes `antigravity`, `claude`, `copilot`, `codex` (or `chatgpt`), `cursor`, `windsurf` (or `devin`),
`gemini` or `generic` (or `ollama`). Use `python` or `py` if that is what your system calls Python.

By default this installs for your user account, with a short always-on rule, so new sessions in any project are asked
to write caveman comments. Then code as you normally do. Two cases need one more step:

- **Cursor** has no file for user rules. Paste the rule the installer prints into Cursor's settings, or install into a
  project with `--project DIR`.
- **`generic` and `ollama`** get a system prompt file that you load into your tool yourself.

To turn it off in one project, put this in `.caveman.json` at the project root:

```json
{"enabled": false}
```

Comments that are already in your code are left alone, unless the agent changes the code they describe or you ask.

Options and the files written for each agent: [docs/INSTALL.md](docs/INSTALL.md).

## Uninstall

| Caveman | Plain English |
|---|---|
| Take skill out. Your stuff stay. | Uninstall removes what the installer added. Files you edited or added are left in place and named. |

    python3 install.py uninstall --agent claude --dry-run
    python3 install.py uninstall --agent claude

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
| Installer not call out. Your bot may. | The installer makes no network requests and sends no usage data. Your agent and its model provider handle your code under their own terms. |

What is stored on your computer: [docs/PRIVACY.md](docs/PRIVACY.md).

## Which agents

| Caveman | Plain English |
|---|---|
| One live bot try: Claude Code, in one project. Rest: paths from maker docs, not tried live. | Claude Code passed a short live test at project scope. For the other agents only installing and uninstalling is tested. |

How well a model follows the style depends on the agent and model. Details:
[docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

## Early alpha: what to expect

| Caveman | Plain English |
|---|---|
| This is first try. Not done. You tell us what bad, we make next one good. | `0.1.0-alpha.1` is an early alpha. Community feedback shapes what the next versions change. |
| Bot not same each time. Some notes great. Some notes meh. | Creative quality is inconsistent: the same agent and model can write lively comments one time and flat ones the next. |
| Bot sometimes use Ug wrong. | The agent sometimes uses Ug incorrectly, for example for the program's user instead of the reader, or in a sentence that describes instead of instructs. |
| No say "always right". No say "works on all bots". | There is no claim of perfect accuracy or of universal compatibility with every agent, model or language. |

Known limitations of this release:

- **Inconsistent creative quality.** The skill is an instruction to a model, so results vary between agents, models
  and sessions. Some comments will be funny and clear, some will be plain, and some may be awkward.
- **Occasional incorrect Ug usage.** [Ug means the reader](#who-is-ug). Models do not always follow that. In the recorded
  tests they sometimes used Ug for the user of the program, or in a sentence that describes what happens instead of
  telling the reader what to do ([docs/COMPATIBILITY.md](docs/COMPATIBILITY.md)).
- **No claim of perfect accuracy.** Nothing checks that a comment is true or complete. A caveman comment can drop or
  bend a fact, so review the diff as you would any generated text.
- **No claim of universal compatibility.** Only Claude Code has a live test, at project scope. For the other agents
  only installing and uninstalling is tested; see [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).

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
