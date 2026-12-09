# QA and testing history

**You do not need this page to use Caveman Comments.** It records how the project was tested, what went wrong, and what
was fixed, so that the claims in the other docs can be weighed. For the story of the design, see
[DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md). For the current live-test results, see
[COMPATIBILITY.md](COMPATIBILITY.md).

Everything below comes from this repository: commit messages, diffs, change records and docs, all dated 2026-12-08.
Where the repository holds no record, this page says so and does not fill the gap. Failures are listed as failures.
Commit ids can be checked with `git show ID` in a clone that has the history; the v1 engine is on the
`archive/engine-v1` branch.

## Contents

1. [Phase 1: the v1 engine and the CI failures](#phase-1-the-v1-engine-and-the-ci-failures)
2. [Phase 2: the first live test of the minimal skill](#phase-2-the-first-live-test-of-the-minimal-skill)
3. [Phase 3: refinement and the clarity recalibration](#phase-3-refinement-and-the-clarity-recalibration)
4. [Phase 4: paired QA of the rate limiter](#phase-4-paired-qa-of-the-rate-limiter)
5. [Final live verification](#final-live-verification)
6. [What this history does not show](#what-this-history-does-not-show)

## Phase 1: the v1 engine and the CI failures

The v1 engine (preserved on `archive/engine-v1`, not part of `0.1.0-alpha.1`) rewrote comments in files and had a large
test suite. Development testing was on Linux. The suite ran green there while the same tests failed on other systems,
which is why a run on one operating system proved little.

### Windows and macOS CI

CI was set up to run on Linux, macOS and Windows. The commits that fixed it, in order:

| Commit | Message | What the diff shows |
|---|---|---|
| `00c3668` | Make tests pass on Windows, refuse rooted paths there, run 3.9 on ubuntu-24.04 | A new guard in the engine's path code: on Windows a path such as `/a` is no longer treated as a full path (since Python 3.13), so it is now refused as "outside the root". The Python 3.9 job moved to `ubuntu-24.04` because newer Ubuntu images do not offer 3.9. |
| `d30b65f` | Fix last Windows tests and document platform limits | More test fixes and a note in the docs about platform limits. |
| `68b7511` | Skip CRLF shell expectations where Windows bash accepts CRLF | Two tests were **skipped** on Windows, not fixed. |
| `872ca6e` | Run macOS tests on the macos-15 image | The CI matrix changed from `macos-latest` to `macos-15`. |

Reading the sequence plainly:

- `00c3668` said it made the tests pass on Windows. `d30b65f` came next and was titled "last Windows tests", and then
  `68b7511` still had more to do. The first commit's title was therefore not the end of the matter. The repository
  keeps no CI log, so this page does not claim which tests failed in which run; the evidence is the order of the commits
  and what they changed.
- `68b7511` is the clearest case of a result that was **narrowed, not achieved**. The shell tests expected `bash` to
  refuse a file with Windows line endings (`then\r` is read as a word by Linux `bash`). The `bash` that ships for
  Windows accepted it, so the expectation was removed on Windows:

  ```python
  # `bash` takes `then\r` as a word, so it can not read this. the one on `Windows` lets it by.
  crlf = ("if true; then\r\n  # old one\r\n  echo a\r\nfi\r\n", "cannot print the old file|cannot be checked")
  for src, why in (() if os.name == "nt" else (crlf,)) + (
  ```

  and, in another test file:

  ```python
  @unittest.skipIf(os.name == "nt", "the `bash` on `Windows` can read it")
  def test_crlf_that_bash_can_not_read(self):
  ```

  On Windows those cases are no longer tested at all. That is a smaller claim than the one the tests used to make.
- `872ca6e` moved macOS from the floating `macos-latest` label to the pinned `macos-15` image. The commit message does
  not say why, and this page does not record what, if anything, failed on macOS.

### The shell defects

Shell scripts were the engine's hardest case. The commit history shows rounds of fixes, each closing a way for code or
string text to be read as a comment:

- `612d2fe`: refuse `[[`, `case` and `esac` where the command position is unsure.
- `3736f81`: refuse shell, glob, heredoc and alias text that could be read as a comment.
- `fba1899`: refuse a shell edit unless `bash` prints the old and new files as the same code.
- `50186c2`: refuse a shell edit unless `bash` confirms the code is unchanged.
- `8c25a53`: refuse more shell scripts that read their own comments.

One serious defect found along the way (recorded in [DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md)): in a script that
starts with a byte order mark, `bash` runs line 1 as a command, so a rewritten first-line "comment" would be executed.

The lesson recorded at the time was to refuse more files. Rounds of "one more case closed" did not prove the engine
safe, and the docs of that version still listed cases that were not caught. No later test of the engine is claimed here:
it was replaced by the minimal skill in `0dc45d5`.

### Live trials of the engine

In short live sessions on Linux, with Claude Code, Codex CLI and Antigravity CLI, the engine's hooks fired and their
messages reached the agent. A local `qwen2.5-coder:7b` model run through Ollama ignored the system prompt. These were a
few small tasks per agent. They showed the wiring worked, not that a model follows the style.

## Phase 2: the first live test of the minimal skill

After the switch to a two-file skill (`0dc45d5`), commit `16014e4` recorded the first live test, in
[COMPATIBILITY.md](COMPATIBILITY.md): Claude Code 2.1.339, model `claude-opus-5-5`, Linux. Each session ran headless in
a new project after the installer put the skill in place. The prompt never mentioned caveman speech. Settings and
plugins from the user level were left out, so the only source of the style was the installed skill:

```
claude -p PROMPT --setting-sources project,local --strict-mcp-config
```

One session per row:

| Prompt asked for | Recorded result |
|---|---|
| a Python TTL cache and retry helper, with comments | caveman header, function, block and inline comments; docstrings, error messages, code and chat in normal English; `# type: ignore` untouched |
| a JavaScript rate limiter (comments not mentioned) | caveman comments, including JSDoc descriptions; JSDoc tags, error messages and chat normal |
| a Python slug function in a project with `.caveman.json` `{"enabled": false}` | normal comments |

One recorded comment from the first session:

```python
# Find sleep time before try number `attempt` (starts at 1). More fail, more wait.
```

The same commit added a clean-copy install test (`tests/test_acceptance.py`) and a note that sessions started inside the
temporary folder Claude Code uses for its own work loaded no instruction files at all, so the test projects had to live
elsewhere. That was a test-setup failure found while testing, and it is kept in the docs.

### A premature "it works"

The recorded result above reads as a pass: "caveman comments". It was a pass for **presence of the voice**, which was all
that the three rows checked. Two problems that these rows had not tested for were found afterwards. The recalibration
record (`changes/skill-clarity-recalibration.md`) states them:

1. Short comments **dropped the instruction part**. For a source comment such as `# Use a monotonic clock.` the skill
   could produce `# Clock that no go in reverse.`, in which the order to *use* it is gone. A maintainer reading that line
   would not know what to do.
2. **Forced cave props** made comments harder to read, not easier. Words such as rock, cave, fire, meat and cave people
   were added where the plain word (cache, thread, clock, lock) was clearer.

Examples of the bad forms, as written into the skill so the model can avoid them:

```text
Bad:  # Big rock guard meat pile. Then change meat.
Bad:  # Fire guy wait in cave. Cave brain free.
Bad:  # Signal handler bad.            (the original said: Do not call this from a signal handler.)
```

The first-round tests had passed throughout. They checked for caveman speech, not for whether the comment still said
what the original said. Side-by-side transcripts of the skill before and after the change are not stored in this
repository, so this page does not reprint the full baseline comments from them. The failure patterns above are what the
change record and the skill text kept.

## Phase 3: refinement and the clarity recalibration

Commit `0ffef4d` ("Recalibrate skill text: simplify the language without changing the message") changed both skill
files. The core rule it added to `SKILL.md`:

```text
**Simplify the language. Do not change the message.** Keep the full meaning, the intent, and every imperative
(`Use...`, `Do not...`, `Must...`). Cut word difficulty, not content.
- Original: `# Use a monotonic clock.`
- Good: `# Use a clock that no go in reverse.` (same order, same meaning, simple words)
- Bad: `# Clock that no go in reverse.` (the order to *use* it is gone)
```

and the ban on props:

```text
No forced cave props. Do not add rock, cave, fire, meat, or cave people when the plain word is clearer.
Keep words like cache, thread, CPU, clock, and lock.
- Good: `# Lock cache. Then change it.`
- Bad: `# Big rock guard meat pile. Then change meat.`
```

`references/style.md` got a matching table (original, good, bad) and a second "No forced props" table.

The tests for it, in `tests/test_skill_clarity_recalibration.py`, check that both files contain the core rule, the
meaning-preservation requirement, the exact monotonic-clock contrast, the simple-words-over-brevity rule and the
anti-prop rule. The change record's own limitation applies: **those tests check that the text is present, not how any
model follows it.** They passed in the same run in which nothing had yet been observed live.

## Phase 4: paired QA of the rate limiter

Two runs produced comments for the same, identical `rate_limiter.py` code. The owner, acting as AI Training and
Development Manager (see [DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md)), compared each comment with its original,
line by line. The QA standard here is **faithful preservation**, and it is stricter than **technical accuracy**:

- **Technical accuracy:** the comment matches the code.
- **Faithful preservation:** the comment keeps the full message of the original: the *why* explanations, the operational
  caveats and the imperatives.

A comment that is accurate but has lost part of the message does not pass. Findings, by comment:

| Comment | Grade | What was lost |
|---|---|---|
| Module header | Fail | Omitted the `deque`, the burst behaviour, the O(max_calls) cost and the example. |
| `TypeVar` | Partial | Omitted the *why*: it is there for type checkers. |
| `RateLimitExceeded` | Partial | Omitted the difference between non-blocking and timeout, and that `None` means global. |
| `SlidingWindowLimiter` | Partial | Omitted the note that reading a `defaultdict` allocates, so a read is not read-only. |
| `acquire` | Fail | Omitted the caveat that it sleeps in real time with `time.sleep`, which does not follow a custom clock. |
| `_evict` | Pass | |
| `try_acquire` | Pass | |
| `reset` | Pass | |
| `rate_limited` | Mostly Pass | Kept the message, but one line reads awkwardly: `Slot no get`. |

Two of nine comments failed outright, three were partial, and the rest passed in whole or in the main.

### The lesson

**Agreement is not evidence of correctness.** Two runs that gave the same kind of comment, or a checker and a writer that
agreed, showed nothing about whether the message survived. A summary of the original fails review. So does calling an
omission "optional": the *why*, the caveat and the imperative are the message, and cutting them is a loss, however true
the remaining words are. This is why a person, and not a second model, had to make the call.

This is a record of one pair of runs on one file. It does not show how often a model drops a caveat, and the skill still
has no checker.

## Final live verification

Commit `69c2916` recorded a live re-check after the update, in [COMPATIBILITY.md](COMPATIBILITY.md). Setup: the same host
(Claude Code 2.1.339) and model, a clean project under the home folder, a project-scope install, one headless session
with the same flags as above. The prompt asked for a sliding-window rate limiter named `SlidingWindowLimiter`, a
`rate_limited` decorator, and file, function, block and inline comments. It said "Use a monotonic clock." and did not
mention caveman speech. Uninstall afterwards removed every installed file and left only the generated `rate_limiter.py`.

Result as recorded:

- Comments in caveman speech; chat, docstrings, error messages and code in normal English; `# type: ignore` left alone.
- No `rock`, `cave`, `fire` or `meat` appeared, and `thread`, `lock` and `clock` stayed as they are.

Lines from the output:

```python
# Use clock that no go in reverse (time.monotonic). Wall clock can jump. That break count.
# Check and take under lock. Sleep without lock so other threads not stuck.
# Throw out call times too old to count. Caller must hold `_lock`.
```

The first of these keeps the imperative ("Use") and the name of the function it points at, which is the case the
recalibration was written for.

Weak spots kept in the record on purpose, because they are not passes:

- The header's first line still read `Sliding-window rate limiter.` That is jargon in normal words, not simple words.
- `Safe for many threads.` drops its verb.

That was one session, one host, one model, project scope. It is a spot check and not proof that a model always follows
the rule.

## A failed run after the preservation update

Commit `33e44ee` (run 48240890826) failed CI. The cause was mine: `verify.sh` had already printed `VERIFY FAILED`
(`test_docs_alpha` rejects the word "checker" in `docs/COMPATIBILITY.md`, and my new live-check text said "type
checkers"), and I pushed anyway because the commands ran in one chain that did not stop on the failure. Commit
`5ff8073` reworded the text and CI passed (run 48240998452). Nothing was published from the failed commit; the
repository was private.

A second live check after the preservation update is in [COMPATIBILITY.md](COMPATIBILITY.md). It is one session and
quotes two comments that kept a caveat and a purpose. It does not show that every comment in the file did.

## Phase 5: two separate tests (generation and translation)

The paired QA in Phase 4 mixed two questions, and the owner asked for them to be split:

1. **Automatic generation test.** Bare code, no mention of the style. Asks: does the rule switch on by itself, does the
   voice read well, is protected text left alone. Independent runs naturally differ in what they choose to explain, so
   this test cannot show that a message survived.
2. **Controlled translation test.** Fixed normal comments, converted on request. Asks: does every message, why,
   caveat and imperative survive.

Results are in [COMPATIBILITY.md](COMPATIBILITY.md). In short: generation worked and left code and docstrings alone;
translation kept every caveat that was read, with thin humour. One session each, one file, one host, one model.

Two things in this record are not clean passes:

- **My stripper left a comment in the "bare" file.** The test input was not fully bare. The agent said so. It did not
  change the result, but the test was not as specified.
- **The original comment `Don't sleep past the deadline` is wrong by up to 1 ms** (`time.sleep(max(wait, 0.001))`).
  Both runs copied it. That is an inherited error and is not counted against the translation.

The two sessions also said they could not run a check on the code because the command needed approval. The parse-tree
comparison in the record was done afterwards, by me.

## What this history does not show

- No CI logs are stored. The Windows and macOS failures are inferred from the order and content of commits, not read
  from the failing runs.
- The v1 side-by-side transcripts from before the recalibration are not stored, so the original baseline comments are
  not reproduced here. Only the failure patterns that were written into the skill are.
- No measured comparison of model output between version 1 and the minimal skill is recorded.
- No other agent, no user-scope install, no interactive session, no subagent and no other model has a live test of
  `0.1.0-alpha.1`. For those, only the installer is tested.
- The skill has no checker. Nothing verifies that a comment follows the style or is true.
