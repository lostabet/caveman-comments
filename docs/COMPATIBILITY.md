# Compatibility

## Read this first

Install paths come from vendor documentation, recorded with sources and dates in [HOSTS.md](HOSTS.md). Vendors change
these things.

Two hosts have recorded live tests of `0.1.0-alpha.1`: Claude Code and OpenAI Codex, both on Linux under WSL2
(below). For every other agent, only the installer is tested: it writes and removes the right files. That does not show
that the host reads those files or that a model follows the style, so treat those rows as "expected", not "proven".

### Goal, requirements and maturity

- **Ultimate goal:** consistently thorough, meaningful, technically accurate source-code documentation, written in an
  entertaining cartoon caveman voice, from every agent in every session.
- **Both requirements are mandatory.** A host passes only when its output meets the documentation requirement and the
  voice requirement. Thorough documentation in plain English fails the voice requirement; a strong voice over thin
  documentation fails the documentation requirement.
- **The current alpha releases establish the foundation.** Both requirements are under active development.
- **Current behavior varies between agents.** In the [acceptance test of the `0.1.0-alpha.2`
  candidate](#fresh-session-acceptance-test-of-the-010-alpha2-candidate), Claude Code met both requirements in three
  sessions, and OpenAI Codex documented every function but failed the voice requirement in two. Gemini CLI could not
  be tested. A "Verified" cell below means a live session ran and is recorded; it does not mean that host's output
  passed acceptance.
- **Public claims reflect demonstrated capabilities.** This page records what was observed and labels everything else
  "Expected" or "Untested".

None of this weakens an acceptance criterion, waives a failure, authorizes the `0.1.0-alpha.2` release, or defers the
work to fix what failed. The candidate's overall acceptance result is **FAIL**, and it stays that way until the
failures are fixed and a new acceptance test passes.

## Host and operating system matrix

Each cell uses one of four labels:

- **Verified:** a live session with this skill is recorded on this page.
- **Expected:** the host documents Agent Skills folders, and the files go where it reads them (for `install.py`, the
  automated tests check this). The skill follows the standard, so it should work, but no live session is recorded.
- **Host-limited:** the host can use the skill only with an extra step or with a limit of its own, given in the notes.
- **Untested:** nothing is recorded, and the host's skill folders have not been researched for this project.

| Host | Linux | WSL | macOS | Windows |
|---|---|---|---|---|
| Claude Code | Verified | Verified | Expected | Expected |
| OpenAI Codex | Expected | Verified | Expected | Expected |
| Google Antigravity | Expected | Expected | Expected | Expected |
| GitHub Copilot | Expected | Expected | Expected | Expected |
| Cursor | Expected | Expected | Expected | Expected |
| Windsurf (Devin Desktop) | Expected | Expected | Expected | Expected |
| Gemini CLI | Host-limited | Host-limited | Host-limited | Host-limited |
| OpenCode | Untested | Untested | Untested | Untested |
| Ollama and other generic tools | Host-limited | Host-limited | Host-limited | Host-limited |

Notes:

- **Claude Code:** verified at project scope with an `install.py` install, model `claude-opus-5-5`, on Linux and on
  Linux under WSL2 (the sections below). Also verified under WSL2 with a project-scope `npx skills add` install and with
  the Claude Code plugin installed from a local marketplace (user scope). In both, the session invoked the skill on its
  own. User-scope `npx skills add` was installed and listed, but no session ran with it.
- **OpenAI Codex:** verified once under WSL2 with a project-scope `npx skills add` install (`.agents/skills/`). Codex
  read the skill without being asked and wrote caveman docstrings, but the documentation was much thinner than
  Claude's. See [Standard distribution test](#standard-distribution-test-npx-skills-plugin-codex-gemini).
- **Cursor:** in user scope Cursor has no rule file, so `install.py` prints the always-on rule for you to paste into
  Cursor's settings. A project install writes a rule file. The skill folder itself is read in both scopes.
- **Gemini CLI:** activating a skill asks the user for consent, so the skill does not switch on silently; the rule in
  `GEMINI.md` is read without asking. Gemini CLI's consumer service has ended ([HOSTS.md](HOSTS.md), section 7). The live
  test here could not start: the free individual account was refused with `IneligibleTierError` (`UNSUPPORTED_CLIENT`).
  `npx skills add -a gemini-cli` installed the files; nothing shows that Gemini CLI reads them.
- **OpenCode:** not in [HOSTS.md](HOSTS.md) and not a target of `install.py`. If it reads Agent Skills folders, a
  [manual install](INSTALL.md#manual-install) or `npx skills add` may work. Nothing is recorded.
- **Ollama and other generic tools:** they cannot read skill folders. Load the system prompt that
  `install.py --agent generic` writes. Small local models may ignore it (see [Models](#models)).
- **Windows:** `install.py` is written to handle Windows paths and links, and CI is set up to run the tests on Windows.
  No live agent session on native Windows is recorded. Use `py` or `python` if `python3` is not found.
- **macOS:** CI is set up to run the tests on macOS. No live agent session on macOS is recorded.

### By install method

| Method | Status | Details |
|---|---|---|
| `install.py` | Verified | Automated tests on Linux; CI set up for Linux, macOS and Windows; live use with Claude Code at project scope |
| `npx skills add lostabet/caveman-comments` | Verified | From a local clone (`npx skills add <path>`): `add`, `list` and `remove` in project and user (`-g`) scope; live use with Claude Code and Codex. `update` does not update a local-path install (it prints the re-add command). From GitHub over HTTPS: `add`, `list`, `update`, `remove` in project scope |
| Claude Code plugin | Verified | From a local marketplace: validate, install, live use, uninstall. From GitHub (`claude plugin marketplace add lostabet/caveman-comments`): install, list, uninstall; cloned over SSH. The HTTPS form is untested |
| `install.py` together with `npx skills add` | Verified | No duplicate skill; each tool removes only what it put there (details below) |
| Manual copy of `skills/caveman-comments/` | Expected | The same files `install.py` copies |
| Release archive | Untested | The same files, but no release archive has been installed in a recorded test |

### Optional context injection

Besides the skill, the product ships an optional script that repeats the skill's mandatory rules to the agent when a
session starts (`SessionStart`), when a subagent starts (`SubagentStart`) and on every prompt (`UserPromptSubmit`). It
only adds context: it does not inspect, block or change anything the agent writes. The owner approved exactly these
three events ([ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md)); anything that inspects or blocks the agent's output after
it writes (`PostToolUse` or `Stop` events) is deferred as a possible future option and is not shipped. Setup:
[INSTALL.md](INSTALL.md).

| Host | Status | Details |
|---|---|---|
| Claude Code, plugin | Verified (delivery only) | Included in the plugin. Three live Claude Code 2.1.339 sessions ran the session-start and per-prompt commands and received the rules; the subagent-start entry was not exercised. Output matched the sessions without them ([QA_HISTORY.md, Phase 15](QA_HISTORY.md#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin)) |
| Claude Code, `install.py` | Expected | Opt-in flag for `--agent claude` only. Automated tests cover adding and removing the entries; no live session has run them |
| OpenAI Codex | Untested | Manual setup only. Codex CLI 0.166.0 gives plugins no way to add these entries, and the user must trust them in Codex first |
| Other hosts | Not supported | Only the skill and the always-on rule |

Of the live sessions recorded on this page, only the three plugin sessions of the cycle 3 test ran with this script; all
the others ran before it existed, so none of their results comes from it.

## Install methods from the public repository

This table answers one question: can someone with no access to this repository beyond the public GitHub page
install the skill? Each cell uses one of four labels:

- **Verified:** a recorded run worked.
- **Failed:** a recorded run was tried and did not work.
- **Expected:** it should work for a documented reason, but no run is recorded.
- **Untested:** nothing is recorded.

| Install method and source | Status | Evidence or reason |
|---|---|---|
| `npx skills add lostabet/caveman-comments`, from GitHub over HTTPS, project scope | Verified | [from-github-log.txt](qa/standard-distribution/from-github-log.txt): cloned from `https://github.com/...` in an empty home folder; `add`, `list`, `update`, `remove` |
| `npx skills add lostabet/caveman-comments -g`, from GitHub, user scope | Expected | User scope was verified from a local clone, and project scope from GitHub; this pairing has no recorded run |
| Claude Code plugin, `owner/repo` form, machine with a GitHub SSH key | Verified | Same log: Claude Code cloned the repository over SSH; install, list, uninstall |
| Claude Code plugin, `owner/repo` form, machine without a GitHub SSH key | Untested | Our run used SSH; whether Claude Code falls back to HTTPS when SSH fails was not observed |
| Claude Code plugin, `https://github.com/lostabet/caveman-comments.git` form | Expected | Claude Code accepts a git URL as a marketplace source, and a public HTTPS clone needs no credentials; no recorded run |
| Release archive download | Untested | No release archive has been installed in a recorded test |
| `git clone https://github.com/lostabet/caveman-comments`, then `install.py` or a manual copy | Expected | Public HTTPS clone; `install.py` and a copy without `.git` are covered by the automated tests |
| Live session after a GitHub install (any host) | Untested | Live sessions ran only on installs from a local clone or marketplace |
| Gemini CLI live session after `npx skills add` | Failed | The account was refused with `IneligibleTierError` before the model ran ([error](qa/standard-distribution/04-gemini-npx-error.txt)) |

Offline methods (manual copy, `install.py` from a downloaded archive or clone) use no network and no credentials at
all once the files are on the machine.

## Live test: Claude Code

2026-12-08, Claude Code 2.1.339, model `claude-opus-5-5`, Linux. Each session ran headless in a new project under the
home folder after `python3 install.py --agent claude --project DIR`, with user settings and plugins left out
(`claude -p PROMPT --setting-sources project,local --strict-mcp-config`). No prompt mentioned caveman speech.
One session per row:

| Prompt asked for | Result |
|---|---|
| a Python TTL cache and retry helper, with comments | header, function, block and inline comments in caveman; docstrings, error messages, code and chat in normal English; `# type: ignore` directives untouched |
| a JavaScript rate limiter (comments not mentioned) | caveman comments, including JSDoc descriptions; JSDoc tags, error messages and chat normal |
| a Python slug function in a project with `.caveman.json` `{"enabled": false}` | normal comments |

From the first session:

```python
# Find sleep time before try number `attempt` (starts at 1). More fail, more wait.
```

Not tested: user-scope installation in a live session, interactive sessions, subagents, other models, and editing a
large existing codebase. Three short sessions are not a guarantee that a model always follows the rule.

To repeat it, use a project outside the temporary folder Claude Code uses for its own work: in our run, sessions
started there loaded no instruction files at all.

## Live re-check after the clarity update

2026-12-08, same host and model, after the skill text gained the rule "simplify the language, do not change the message"
and the ban on forced cave props. A clean project under the home folder, `python3 install.py install --agent claude
--scope project --project DIR`, then one headless session (`claude -p PROMPT --setting-sources project,local
--strict-mcp-config`). The prompt asked for a sliding-window rate limiter with `SlidingWindowLimiter`, a `rate_limited`
decorator, and file, function, block and inline comments. It said "Use a monotonic clock." It did not mention caveman
speech. Uninstall afterwards removed every installed file and left only the generated `rate_limiter.py`.

Result: comments in caveman speech; chat, docstrings, error messages and code in normal English; `# type: ignore` left
alone. No `rock`, `cave`, `fire` or `meat` appeared, and `thread`, `lock` and `clock` stayed as they are. Lines
from the output:

```python
# Use clock that no go in reverse (time.monotonic). Wall clock can jump. That break count.
# Check and take under lock. Sleep without lock so other threads not stuck.
# Throw out call times too old to count. Caller must hold `_lock`.
```

Weak spots, kept on purpose: the first header line still reads `Sliding-window rate limiter.`, which is jargon in
normal words, and `Safe for many threads.` drops the verb. One session is a spot check, not proof.

## Live re-check after the preservation update

2026-12-09, same host and model, after the skill text gained "Keep the whole message" (keep why-explanations,
operational caveats and purpose). A clean project under the home folder, project-scope install, one headless session
with the same flags as above. The prompt asked for a `SlidingWindowLimiter` with an injectable clock and a
`rate_limited` decorator that keeps the signature for type tools such as mypy, with file, function, block and inline comments, and
said not to run anything. It did not mention caveman speech.

Result: comments in caveman speech; chat, docstrings, error messages and code in normal English. Lines from the output:

```python
# Note: default `sleep` is time.sleep. It use real time. Even if you give
# own clock. So tests that block must pass fake `sleep` too, else test
# wait for real.
# Use ParamSpec `P` and TypeVar `R`. Keep signature. mypy and pyright still
# need it to check args and return type of wrapped func.
```

The real-time caveat and the mypy purpose both survived. Not checked line by line: all other comments in the file
(about 40). One session is a spot check, not proof.

## Two live tests of `0.1.0-alpha.1`: generation and translation

2026-12-09, Claude Code 2.1.339, Linux, project-scope install into a clean project under the home folder, one headless
session per test with `--setting-sources project,local --strict-mcp-config`. Both tests used the same `rate_limiter.py`
(287 lines, `SlidingWindowLimiter` and `rate_limited`) and they test **different things**. Do not read one as the other.

### Test A: automatic generation

Input: the file with every comment removed (the parse trees of the stripped file and of the original are identical).
The prompt did not mention caveman speech: "The file rate_limiter.py has no comments. Add a clear file header comment,
function comments, block comments, and inline comments to it. Do not change any executable code."

What it shows: whether the installed rule turns the style on by itself, how the voice reads, and whether protected text
stays normal. It does not show that every message survives, because the writer chooses what to explain.

Result:

- The agent read the project rule and used the style without being told. Its chat reply was normal English.
- The code is unchanged (parse trees identical). Docstrings, error messages and `# type: ignore[...]` are untouched.
- No `rock`, `cave`, `fire` or `meat`. `lock`, `clock`, `CPU` and `thread` stayed as they are.
- Voice is blunt and readable, with little humour: `# Window full. Slot open when oldest call fall out of window.`,
  `# Sleep at least 1 ms so loop no spin hot and eat CPU.`, `# time.sleep use real time. Even if you give own clock.`
- Gaps: the header does not mention the memory cost per key, and nothing says that keys never leave memory until
  `reset()`. The writer did not choose to explain them.
- My test setup was faulty: the stripper left one comment (a two-line comment whose first line contained
  `type: ignore`), so the file was not fully bare. The agent noticed, kept it as the skill says, and called it cut off
  mid-sentence. It was cut off, by my stripper.

### Test B: controlled translation

Input: the same file with its 160 fixed, normal-English comment lines. Prompt: rewrite every existing comment in the
project's style, keeping every message, why-explanation, caveat and instruction, with no change to code, docstrings or
messages.

What it shows: whether each original message survives. This is the preservation test.

Result: the parse trees are identical to the original. Every caveat that was spot-read survived, for example:

```python
# `<=` mean call made at time t stop counting at exactly
# t + period. So window is half-open interval (now - period, now].
# Value is snapshot: other thread can grab freed slot first. So callers
# should treat it as hint and check again.
#   reset(key)            Clear one key. Careful: reset() with no
#                         arguments clear only default `None` key.
```

The memory-growth caveat, the fake-clock loop caveat, the `reset()` default key, the `retry_after` hint and the
`type: ignore` reasons are all present. Weak spots, kept on purpose:

- Humour is thin here. The text is simple and readable, but it reads as plain broken English more than as a joke.
- The divider lines and section titles were left as they were.
- I compared the rewrite with the original by reading it, not with a script. It is a spot check on one file.

### Original comments against the code

An original comment can be wrong without the translation being wrong. In this file, `# Don't sleep past the deadline.`
is not strictly true: `time.sleep(max(wait, 0.001))` sleeps at least 1 ms, so it can sleep up to 1 ms past `remaining`
when `remaining` is smaller than that. Test B carried it over faithfully (`# No sleep past deadline.`) and test A
repeated it (`Never sleep past deadline.`). This is an inherited inaccuracy of the original comment, not a translation
failure, and no skill text will fix it. I did not check every other comment against the code.

## Re-check after the voice corrections

2026-12-09, same host, model and flags as above, a clean project under the home folder, project-scope install of the
skill with its voice corrections (steps 2, 3 and 5 rewritten, Examples A-D added). Same two tests as before. This time
the generation input was **genuinely bare**: the only `#` left were the two `# type: ignore[...]` directives, and the
parse trees equal the original. Both outputs also parse to the same tree as the original (code, docstrings and
messages unchanged). The complete files are kept for review, not excerpts:

- [original comments](qa/voice-reverify-original.py.txt) (the fixed input for the translation test)
- [generation output](qa/voice-reverify-generation.py.txt)
- [translation output](qa/voice-reverify-translation.py.txt)

**Generation.** The rule switched on by itself; chat was normal English; no forced props; `lock`, `clock`, `CPU`,
`thread` stayed. The voice is livelier than in the earlier run (`# Window still have room? Good! Let call in. Write it
down.`, `# Time up! Give up.`, `# Full. Go away.`). Findings that are not passes:

- **Examples were copied.** Four comments (`Check args first. Bad setup? Me yell now, not wait till things break.`,
  `One lock. It guard whole _calls pile.`, `Window still have room?...`, `Key not here? Me have nothing to wipe.`) are
  Examples A-D almost word for word. Those examples were taken from the comments of this same file, so this input is
  contaminated and says little about voice on other code. The skill text says to copy the spirit, not the words.
- `Never sleep past quit time.` repeats the original's 1 ms inaccuracy (see above).
- The header says nothing about memory use per key; the writer chose not to explain it.
- `Full. Go away.` is short and loses what "full" refers to; the code line next to it gives the context.

**Translation.** All 158 comment lines were rewritten with every caveat read still present (unbounded keys, fake
clock with real `time.sleep`, `retry_after` as a hint, `reset()` default key, `<=` half-open window). The voice is
still mostly plain, simplified English with the odd flourish (`Want to read or change `_calls`? Must hold this lock.
Every time!`). The agent left the divider lines and one-word section labels alone and said so. It did not run a
parse check; I did, afterwards.

**What this does not show.** Automated tests passing does not establish that the voice is satisfactory. The comments in
the three files above decide that, by human review. One session each, one file, one model.

## Fresh-session test on unfamiliar tasks (Option F skill)

2026-12-09, Claude Code 2.1.339, Linux, project-scope install of the skill after the creative reset (Option F: baseline
voice sentence, preservation checklist, `Ug` convention; the old examples are gone). Three clean projects under the home
folder, one headless session each, `--setting-sources project,local --strict-mcp-config`. None of the requests is
`rate_limiter.py`, and none mentions comments, caveman speech, `Ug`, translation or the skill. The exact requests and the
complete generated files are kept in [qa/unfamiliar/](qa/unfamiliar/) for Creative Director review:

| Request | Request file | Output | Chat reply |
|---|---|---|---|
| Python CSV merge, streaming, atomic output | [01](qa/unfamiliar/01-python-request.txt) | [csv_merge](qa/unfamiliar/01-csv_merge.py.txt) | [chat](qa/unfamiliar/chat-py.txt) |
| Node.js task queue with timeout and abort | [02](qa/unfamiliar/02-javascript-request.txt) | [taskqueue](qa/unfamiliar/02-taskqueue.js.txt) | [chat](qa/unfamiliar/chat-js.txt) |
| Go ring buffer of log lines | [03](qa/unfamiliar/03-go-request.txt) | [ringlog](qa/unfamiliar/03-ringlog.go.txt), [main](qa/unfamiliar/03-main.go.txt) | [chat](qa/unfamiliar/chat-go.txt) |

What was observed:

- **Activation:** all three sessions used the style without being asked, and each chat reply said it followed the project
  rule. Chat replies, docstrings, error messages and identifiers are normal English in all three.
- **`Ug`:** it appears twice in the three outputs and both uses address the reader:
  `# ... so Ug no move temp file somewhere else.` (a prohibition) and `# ... Ug make job listen to signal so job stop for
  real.` (an instruction). Comments that only describe behaviour have no `Ug`. Two uses is a small sample.
- **Scope:** in the Go package the doc comments on exported names stayed normal English and only inline comments are in
  the style. The skill allows that for public API docs, but it makes the Go file mixed. The JavaScript file has its
  JSDoc descriptions in the style.
- **Preservation:** I read the comments against the code. The caveats I looked for are there (one key group must fit in
  RAM, hard-link fallback has a small race, a task that ignores its signal can run past the limit). I did not read every
  comment against every line.
- **Voice:** the humour is mild: `Key go down = bad file, stop loud.`, `one job go boom`, `many goroutine bang on box
  same time`. Several comments are plain simplified English. `box` in the Go demo is a small prop where `buffer` was
  clear.
- **Code:** the Python and JavaScript files pass a syntax check (`py_compile`, `node --check`). The Go files were not
  compiled: there is no Go toolchain here. None of the three sessions could run its code, because the run permission was
  not granted, and the replies say so.

Passing automated tests does not establish that the voice is good. Whether the comments are what the Creative Director
wants is for that review to decide, from the files above. Three sessions, three languages, one model.

## Fresh-session test on unfamiliar tasks (documentation-first skill)

2026-12-09, Claude Code 2.1.339, Linux, project-scope install of the skill with the documentation-first standard and
purpose-based scope. Three clean projects under the home folder, one headless session each,
`--setting-sources project,local --strict-mcp-config`. None of the requests is `rate_limiter.py` or an earlier test task,
and none mentions comments, documentation, caveman speech, `Ug`, translation or the skill. Exact requests and the complete
generated files are kept in [qa/documentation-first/](qa/documentation-first/) for Creative Director review. One
absolute path in a chat reply was replaced by `<project folder>`; nothing else was edited.

| Request | Request file | Output | Chat reply |
|---|---|---|---|
| Bash backup rotation script | [01](qa/documentation-first/01-shell-request.txt) | [rotate_backups.sh](qa/documentation-first/01-rotate_backups.sh.txt) (317 lines) | [chat](qa/documentation-first/chat-sh.txt) |
| Countdown timer page (HTML, CSS, JS) | [02](qa/documentation-first/02-web-request.txt) | [index.html](qa/documentation-first/02-index.html.txt), [style.css](qa/documentation-first/02-style.css.txt), [app.js](qa/documentation-first/02-app.js.txt) | [chat](qa/documentation-first/chat-web.txt) |
| Python SemVer module | [03](qa/documentation-first/03-python-request.txt) | [semver.py](qa/documentation-first/03-semver.py.txt) (366 lines) | [chat](qa/documentation-first/chat-py.txt) |

What was observed:

- **Activation:** all three sessions used the style with no mention of it, and each chat reply said it followed the project
  rule. Chat replies are normal English.
- **Documentation depth:** much more than in earlier runs. Each file has a long header (purpose, usage, dependencies,
  exit codes, limits, recovery in the shell script; states and the end-time design in `app.js`; the accepted and
  rejected shapes in `semver.py`), and the HTML, CSS and shell parts have their own explanations. This is the intended
  change. It is also a lot of text, which the Creative Director may or may not want.
- **Purpose-based scope:** the Python docstrings are caveman speech, with `:param:`, `:return:` and `:raises:` tags,
  names and doctest examples left exact. JSDoc descriptions in `app.js` are caveman speech with tags exact. Error
  messages (`Invalid version 'v1.2.3': ...`), the shell help text and the page text are normal English.
- **Code:** `python3 -m doctest` passes on `semver.py`, and `bash -n` and `node --check` pass on the other two. None of
  the three sessions could run its code. I did not run the shell script or open the page.
- **`Ug`:** it appears about 45 times. Many uses address the reader correctly (`Ug no rename any id here without fix
  app.js too.`, `Ug no run two copies on same BACKUP_DIR at same time.`, `so Ug no touch after put in set or dict`).
  **Several do not follow the convention.** In `app.js`, `index.html` and the shell script, `Ug` often stands for the
  page's user or the script's user, not the person reading the comment: `Input form. Ug type minutes and seconds here.`,
  `so Ug can set new time`, `When Ug come back to tab`, `# Ug type path.`. I did not classify every use.
- **Props:** `Two tools in one rock` style props came back in places: `No outside rocks needed.` (semver header),
  `WHAT THIS ROCK DO:` (shell header). The Option F text has no rule against props.
- **Accuracy:** I did not check every claim against the code. Examples not verified: `Works on Python 3.8 and newer`,
  `bash 4+`, the claim that bind mounts can hide that two paths are the same place.

Passing automated tests does not establish that the voice, the depth or the use of `Ug` is what the Creative Director
wants. That is for review of the files above. Three sessions, three languages and file types, one model.

## Fresh-session acceptance test before `0.1.0-alpha.1`

2026-12-10, Claude Code 2.1.339, Linux (WSL2). Each project got a project-scope `install.py install --agent claude`
with a separate, empty temporary `HOME`. The only file copied into that `HOME` was the login credential, so no user
settings, rules, plugins or memory could load. There was one headless session per project, run with
`--setting-sources project,local --strict-mcp-config --permission-mode acceptEdits`, and this time the sessions could
run their code. None of the requests is `rate_limiter.py` or an earlier test task. None of them mentions comments,
documentation, caveman speech, `Ug`, translation or the skill. The exact requests and complete generated files are in
[qa/alpha-acceptance/](qa/alpha-acceptance/) for Creative Director review. Only two things were removed from the chat
files: a stdin warning line printed by the CLI and the exit-status line. Nothing else was edited.

| Request | Request file | Output | Chat reply |
|---|---|---|---|
| Python scheduling module with CLI | [01](qa/alpha-acceptance/01-python-request.txt) | [intervals.py](qa/alpha-acceptance/01-intervals.py.txt) (355 lines) | [chat](qa/alpha-acceptance/chat-py.txt) |
| Java Roman numeral class | [02](qa/alpha-acceptance/02-java-request.txt) | [RomanNumerals.java](qa/alpha-acceptance/02-RomanNumerals.java.txt) (251 lines) | [chat](qa/alpha-acceptance/chat-java.txt) |
| C hex dump tool with Makefile | [03](qa/alpha-acceptance/03-c-request.txt) | [hexdump.c](qa/alpha-acceptance/03-hexdump.c.txt) (346 lines), [Makefile](qa/alpha-acceptance/03-Makefile.txt) | [chat](qa/alpha-acceptance/chat-c.txt) |

What was observed:

- **Activation:** all three sessions used the style although no request mentioned it. Each chat reply said it followed
  the project rule. The chat replies are in normal English.
- **Documentation depth:** every file has a header that covers purpose, usage, dependencies and limits. The C header
  also lists the exit codes. Functions document their parameters, return values and failure conditions. Constants
  explain their values: `MAX_LENGTH = 15` gives the longest valid numeral, and `READ_CHUNK` explains why its size need
  not be a multiple of the line width. Non-obvious decisions say why they were made: why touching intervals are merged,
  why a hand-written range test replaces `isprint()`, why `fflush(stdout)` is checked at exit.
- **Purpose-based scope:** Python docstring prose and Javadoc prose are in caveman speech. These stayed exact: the
  `Args:`, `Returns:` and `Raises:` sections, `@param`, `@return`, `@throws`, `{@link ...}`, the doctest examples, the
  identifiers and the code. Error messages, `argparse` help text, the C usage text and test output are normal English
  (for example `invalid time '25:00': hours must be 00-23 (or 24:00)`).
- **Code:** I re-ran all three programs after the sessions. `intervals.py` printed the expected free slots and rejected
  `25:00`. The Java self-test passed (3999 round trips, 12 known values, 28 malformed inputs rejected). `make test`
  built and dumped the sample, and `-n abc` exited 2 with a clear message.
- **Accuracy:** I checked the claims I could test against the code, and they held. Examples: the half-open interval
  rule, the `<=` merge condition, the 15-character limit, the 8-digit offset that widens past 4 GiB, and exit codes 1
  and 2. I did not check every sentence.
- **`Ug`:** used on 21 lines. 17 address the reader of the comment, as the convention says:
  `Ug no lower this unless Ug also lower {@link #MAX_VALUE}.`, `Ug keep both arrays same length and same order, or
  output go wrong.`, `If Ug change this, Ug also check GROUP_SPLIT and the padding math in print_line()`,
  `Ug run make test ...`, `Ug fix the yelling, no turn it off.` **Four do not follow it.** They use `Ug` for the tool's
  user or describe what Ug can see instead of instructing the reader: `when Ug no give --start or --end` (Python),
  `so Ug can see what is really in there` and `so Ug can see the total byte count at a glance` (C), and
  `so Ug no need to add new rule by hand if Ug find new bad string` (Java). `Ug` was never used as the narrator.
  The C file uses `we` for the program instead.
- **Voice:** the strength of the voice varies by file. The Java Javadoc is the most caveman (`Turn Roman string back
  into int, and say no to bad form.`). It also opens with a prop: `rock that turn plain number into Roman mark`. The C
  file is close to plain English in places (`Print the short usage line to stream out.`).

Passing automated tests does not establish that the voice, the depth or the use of `Ug` is what the Creative Director
wants. That is for review of the files above. Three sessions, three languages, one model.

## Standard distribution test: `npx skills`, plugin, Codex, Gemini

2026-12-10, Linux under WSL2: Claude Code 2.1.339, Codex CLI 0.166.0, Gemini CLI 0.64.0, Node 24.22.0, the `skills`
CLI run through `npx --yes`. The source was a local clone of this repository; the skill files are the same from `928aa61`
to `1cbb24e`. Every run had its own empty `HOME`. The only file copied into it was the one login file each CLI needs,
and that copy was deleted afterwards. `skills` CLI runs set `DISABLE_TELEMETRY=1` and `DO_NOT_TRACK=1`. No request
mentions comments, documentation, caveman speech, `Ug` or the skill. The requests, complete generated files, chat replies,
re-run output and install logs are in [qa/standard-distribution/](qa/standard-distribution/), with local paths replaced
by `<uat>` and `<home>`. Full session transcripts are kept outside the repository.

### Install methods

- **`npx skills add`, project scope** ([log](qa/standard-distribution/skills-cli-log.txt)): with
  `-a claude-code -a codex -a gemini-cli`, the files go to `.agents/skills/caveman-comments/`, with a symlink in
  `.claude/skills/`. `skills list` shows the skill.
  - `skills update -p` says "No project skills to update", so an install from a local path is not tracked for
    updates.
  - `skills remove` deletes the skill. It leaves empty `.agents/skills/` and `.claude/skills/` folders and a
    `skills-lock.json` with no entries.
- **`npx skills add -g`, user scope, in an empty `HOME`:** the files go to `~/.agents/skills/`, with a symlink in
  `~/.claude/skills/`.
  - `list` and `remove` work.
  - `skills update -g` says a local path "cannot be checked automatically" and prints the `add` command to run again.
  - Installing from GitHub was not possible yet, because the skill folder was not on the published branch. It was
    tested after the merge; see the next item.
- **From GitHub:** After merge to `main` (`2c30c00`), from GitHub in an empty `HOME` ([log](qa/standard-distribution/from-github-log.txt)): `npx skills add lostabet/caveman-comments` installed the skill and recorded the commit in `skills-lock.json`; `list`, `update` ("All project skills are up to date") and `remove` worked. `claude plugin marketplace add lostabet/caveman-comments`, `install`, `list`, `uninstall` and `marketplace remove` worked. The marketplace was cloned over SSH, which used this machine's GitHub SSH setup; a machine without one was not tested. No live session ran on the GitHub installs.
- **`install.py` together with `npx skills add`** ([log](qa/standard-distribution/coexistence-log.txt)):
  - `install.py` first, then `npx skills add`: npx reports "overwrites: Claude Code" and replaces the folder, which drops
    `install.py`'s `.install.json` record.
  - A later `install.py uninstall` removes only its own rule file. It leaves the skill folder with the note `no record
    says this tool put it there ... remove it with the tool that put it there`.
  - The result is one skill and no duplicate. Uninstalling with `install.py` first and then running `npx skills add`
    gives a clean switch.
- **Claude Code plugin from a local marketplace** ([log](qa/standard-distribution/claude-plugin-log.txt)):
  - `claude plugin validate` passes, with one warning: no plugin icon.
  - `marketplace add`, `install caveman-comments@caveman-comments` (user scope), `list` (enabled, `0.1.0-alpha.1`),
    `uninstall` and `marketplace remove` all work.
  - Because the marketplace entry uses `"source": "./"`, the whole repository (docs, tests, history) is copied into
    the plugin cache, not just the skill. That cache stayed on disk after uninstall.

### Live sessions

| Session | Request | Output | Chat | Re-run |
|---|---|---|---|---|
| Claude Code, `npx skills add` (project) | [01](qa/standard-distribution/01-claude-npx-request.txt) | [dupfind.js](qa/standard-distribution/01-dupfind.js.txt) (308 lines) | [chat](qa/standard-distribution/01-claude-npx-chat.txt) | [run](qa/standard-distribution/01-claude-npx-verification.txt) |
| Claude Code, plugin (user) | [02](qa/standard-distribution/02-claude-plugin-request.txt) | [markdown_toc.py](qa/standard-distribution/02-markdown_toc.py.txt) (617 lines) | [chat](qa/standard-distribution/02-claude-plugin-chat.txt) | [run](qa/standard-distribution/02-claude-plugin-verification.txt) |
| Codex, `npx skills add` (project) | [03](qa/standard-distribution/03-codex-npx-request.txt) | [cron_next.py](qa/standard-distribution/03-cron_next.py.txt) (154 lines) | [chat](qa/standard-distribution/03-codex-npx-chat.txt) | [run](qa/standard-distribution/03-codex-npx-verification.txt) |
| Gemini CLI, `npx skills add` (project) | [04](qa/standard-distribution/04-gemini-npx-request.txt) | none | none | [error](qa/standard-distribution/04-gemini-npx-error.txt) |

What was observed:

- **Activation:** both Claude sessions called the Skill tool on their own: `caveman-comments` from the `npx` install
  and `caveman-comments:caveman-comments` from the plugin. Codex ran `cat .agents/skills/caveman-comments/SKILL.md` on
  its own. No `install.py` rule was present in any of these projects.
- **Gemini CLI:** the session never reached the model. Authentication failed with `IneligibleTierError: This client is
  no longer supported for Gemini Code Assist for individuals`. It was run with `--approval-mode auto_edit`, because a run
  with `--yolo` was refused by the test operator's own permission settings. Whether Gemini CLI asks for consent before
  using the skill was therefore not observed. Gemini CLI is **not verified**.
- **Scope:** in all three files, comments, Python docstrings and JSDoc prose are in caveman speech. Code, identifiers,
  `--help` text, error messages (`--min-size must be a non-negative integer number of bytes, got "abc"`,
  `Cron value 61 is outside 0–59`) and the chat replies are normal English.
- **Code:** I re-ran all three programs. `dupfind.js` found the right duplicate groups, warned on an unreadable file and
  kept going, and exited 2 on a bad `--min-size` and 1 on a missing directory. `markdown_toc.py` passed its doctests,
  honored `--max-depth` and updated a copy in place. `cron_next.py` gave correct times, including the day-of-month OR
  day-of-week rule, and exited 2 on impossible or out-of-range expressions.
- **Documentation depth:** both Claude files are thorough. They have long headers covering purpose, usage, exit codes,
  limits and dependencies, and they explain the decisions. The Codex file is not: a three-line module docstring, short
  function docstrings and two inline comments. It does document the cron OR rule, the daylight-saving handling and the
  400-year search limit. This is the documentation-first standard only partly met.
- **`Ug`:**
  - `cron_next.py` (Codex): 2 uses, both correct instructions (`Ug call next_runs ...`, `Ug run python3 cron_next.py
    --help`).
  - `markdown_toc.py`: 3 correct (`Ug no share one Slugger across two files`, `Ug read before trust it for weird
    files`, `Ug check`), plus 2 headings, `How Ug use it from shell` and `How Ug use it from Python`, that address the
    reader but do not instruct.
  - `dupfind.js`: 4 correct uses on 12 lines (`Ug use --min-size 1 to hide them`, `Ug beware`, `If Ug want speed, Ug
    add small worker pool here`, `Ug run on quiet dirs`). The other 8 use Ug for the person running the tool or in a
    description: `so Ug can look and decide what to smash`, `If Ug give none`, `Ug give bad arguments`, `bytes Ug could
    free`. This is the same misuse seen in earlier runs.
- **Props:** `dupfind.js` opens with `find twin files in cave.` and has `One bad rock no stop whole hunt.` The other
  two files have none.

Passing automated tests does not establish that the voice, the depth or the use of `Ug` is what the Creative Director
wants. One session per host and install method, one operating system.

## Fresh-session acceptance test of the `0.1.0-alpha.2` candidate

Run on 2026-12-10 under WSL2 against commit `3441a9e`. The full results are in
[QA_HISTORY.md](QA_HISTORY.md#phase-13-fresh-session-acceptance-test-of-the-010-alpha2-candidate) and the evidence in
[docs/qa/alpha-2/](qa/alpha-2/README.md).

- **Public install with no credentials:** verified. `npx skills add lostabet/caveman-comments` and the Claude Code
  plugin both installed over HTTPS with SSH blocked and no GitHub login. The plugin cache held only `SKILL.md` and
  `references/style.md`.
- **Claude Code** (`claude-opus-5-5`, three sessions, `npx skills add` and plugin): the skill was used each time. The
  documentation was thorough, the caveman voice was strong, and all 15 `Ug` uses addressed the developer.
- **OpenAI Codex** (CLI 0.166.0, two sessions, `npx skills add`): Codex read the skill each time and documented every
  function, but the voice was weak or missing. `disk_alert.sh` reads as plain English. **This fails the voice
  requirement.**
- **Gemini CLI:** could not start (`IneligibleTierError`). Still untested.

Overall acceptance for this candidate: **FAIL**.

## Codex and consistency retest of the `0.1.0-alpha.2` candidate

Run on 2026-12-10 under WSL2 against commit `610a5e4`, with project-scope `npx skills add` installs. The
sessions had only the skill's instructions; nothing else checked their output. Full results: [QA_HISTORY.md](QA_HISTORY.md#phase-14-codex-and-consistency-retest-of-the-010-alpha2-candidate).
Evidence: [docs/qa/alpha-2-retest/](qa/alpha-2-retest/README.md).

- **OpenAI Codex** (CLI 0.166.0, three code sessions and one no-code session): the caveman voice now holds in Python,
  JavaScript, HTML and CSS. Codex used no `Ug` and documented less deeply than Claude on the same task.
- **Claude Code** (2.1.339, `claude-opus-5-5`, two code sessions and one no-code session): thorough documentation,
  strong voice, correct `Ug`.
- **No-code chat:** both agents answered in normal English and wrote no files.

Overall acceptance for this candidate: **FAIL** (agents are not yet consistent in `Ug` use and documentation depth).

## Cycle 3 acceptance test of the `0.1.0-alpha.2` candidate

Run on 2026-12-10 under WSL2 against commit `f12159f`. Codex and Claude Code each ran with a project-scope
`npx skills add` install; Claude Code also ran with the plugin installed from the candidate branch, which adds reminder
text at session start and with each prompt. Full results: [QA_HISTORY.md](QA_HISTORY.md#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin).
Evidence: [docs/qa/alpha-2-cycle3/](qa/alpha-2-cycle3/README.md).

- **OpenAI Codex** (CLI 0.166.0, two code sessions and one no-code session): documents every function and states
  destructive steps, and now uses `Ug` correctly, but about a quarter as deeply as Claude, in mostly terse English.
- **Claude Code** (2.1.339, `claude-opus-5-5`, four code sessions and two no-code sessions): thorough, child-readable
  documentation and correct `Ug`, but in simplified English with little caveman character. The plugin delivered its
  reminder text in all three plugin sessions; output matched the skill-only sessions.
- **No-code chat:** all three setups answered in normal English and wrote no files.

Overall acceptance for this candidate: **FAIL** (voice not entertaining on either agent; Codex documentation depth).

## Cycle 4 acceptance test of the `0.1.0-alpha.2` candidate

Run on 2026-12-11 under WSL2 against commit `24c140d`, with the compact `SKILL.md` and the plugin now adding the whole
skill text at session start. Setups as in cycle 3. Full results: [QA_HISTORY.md](QA_HISTORY.md#phase-16-cycle-4-acceptance-test-compact-skill-and-full-skill-injection).
Evidence: [docs/qa/alpha-2-cycle4/](qa/alpha-2-cycle4/README.md).

- **OpenAI Codex** (CLI 0.166.0, two code sessions and one no-code session): working programs, every destructive
  step stated, correct `Ug`, but about a fifth as deeply documented as Claude, in mostly plain English.
- **Claude Code** (2.1.339, `claude-opus-5-5`, four code sessions and two no-code sessions): thorough documentation and
  correct `Ug`, in simplified English with little caveman character. The plugin delivered the full skill in all three
  plugin sessions; output matched the skill-only sessions. One plugin-session program loses a stray `.0` copy that its
  comment says is safe, and both `todo.js` files state a wrong minimum Node.js version.
- **No-code chat:** all three setups answered in normal English and wrote no files.

Overall acceptance for this candidate: **FAIL** (voice not entertaining on either agent; Codex documentation depth;
comment accuracy).

## Agents

| Agent (`--agent`) | Installs skill | Turned on by |
|---|---|---|
| `claude` | yes | rules file (live-tested, project scope) |
| `codex` (`chatgpt`) | yes | marked part of `AGENTS.md` |
| `antigravity` | yes | rules file |
| `copilot` | yes | instructions file |
| `cursor` | yes | rules file in project scope; text you paste in user scope |
| `windsurf` (`devin`) | yes | rules file |
| `gemini` | yes | marked part of `GEMINI.md` |
| `generic` (`ollama`) | yes, with system prompt files | you load the prompt |

Paths: [INSTALL.md](INSTALL.md). Gemini CLI's consumer service has ended ([HOSTS.md](HOSTS.md), section 7).

Some built-in subagents do not receive rules files, and for several hosts it is unconfirmed whether subagents do
([HOSTS.md](HOSTS.md)).

## Models

How well a given model follows the style is not measured. Small local models may do poorly or not at all.

One result of the **earlier engine**, not of this skill: in a live session on 2026-12-08, Ollama 0.40.10 with
`qwen2.5-coder:7b` ignored the system prompt that engine installed.

## Python and operating systems

The installer needs Python 3.9 or newer, standard library only. Development testing was on Linux. CI is set up to run
the tests on Linux, macOS and Windows, and on Linux with Python 3.9; see the repository's Actions page for current
results.

## Source and human languages

The skill is not tied to a programming language: it is about whatever comments your agent writes. No per-language
results are recorded. The rules are written for English.
