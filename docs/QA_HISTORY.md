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
6. [Phase 5 and the verbatim comparisons](#phase-5-two-separate-tests-generation-and-translation)
7. [Phase 9: the docstring exclusion was a requirements failure](#phase-9-the-docstring-exclusion-was-a-requirements-failure)
8. [Who originated what, and who did what](#who-originated-what-and-who-did-what)
9. [Phase 12: Product Owner QA process correction](#phase-12-product-owner-qa-process-correction)
10. [Phase 13: fresh-session acceptance test of the `0.1.0-alpha.2` candidate](#phase-13-fresh-session-acceptance-test-of-the-010-alpha2-candidate)
11. [Phase 14: Codex and consistency retest of the `0.1.0-alpha.2` candidate](#phase-14-codex-and-consistency-retest-of-the-010-alpha2-candidate)
12. [Phase 15: cycle 3 acceptance test, skill-only and Claude Code plugin](#phase-15-cycle-3-acceptance-test-skill-only-and-claude-code-plugin)
13. [Project purpose and maturity: how to read these results](#project-purpose-and-maturity-how-to-read-these-results)
14. [What this history does not show](#what-this-history-does-not-show)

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

### The four contradictions fixed in the skill text

Commit `39c89d4` ("Fix lossy examples and step one wording in the skill text") fixed four places where `SKILL.md`
taught the opposite of its own core rule, "keep the whole message". Old text on top, new text below, as in the commit:

1. **Step one of "How to write".**

   ```text
   Old: 1. **Grasp the whole point first.** Summarize the purpose of the file, function, or block—do not swap words one by one.
   New: 1. **Grasp the whole point first.** State the full meaning and purpose of the file, function, or block in plain words—do not swap words mechanically, and do not drop details or instructions.
   ```

   "Summarize" asked for the very loss that Phase 4 had found.

2. **Function comment example (backoff).**

   ```text
   Normal: Calculates exponential backoff delay before retrying a failed request.
   Old:    # Find sleep time before try again. More fail, more wait.
   New:    # Find sleep time before try again. Wait grow by power each time request fail.
   ```

   The old line dropped that the wait grows by a power each time.

3. **Block comment example (read-write lock).**

   ```text
   Normal: Acquire read-write lock so concurrent readers do not block each other while writers get exclusive access.
   Old:    # Lock rules: readers not block readers. Writers get own time.
   New:    # Grab read-write lock so many readers run at same time without block each other, while writers get own turn alone.
   ```

   The old line lost that the writer has exclusive access.

4. **Inline comment example (skip lines).**

   ```text
   Normal: Skip empty lines and lines starting with a hash.
   Old:    # No empty lines. No hash lines.
   New:    # Skip empty lines. Also skip lines that start with hash.
   ```

   The old line lost the word "skip", so it no longer said what to do.

The matching rows and step one in `docs/LANGUAGE.md` were changed the same way. The tests in
`tests/test_skill_example_fixes.py` check that the new text is present and the old lines are gone. As in Phase 3, that
checks the text, not how any model follows it. `references/style.md` was audited and needed no change.

## Verbatim paired comparisons

Every pair below is quoted from the records in this repository, unaltered. A pair is an original comment and a rewrite.
Where a pair has a verdict, it is the owner's reading.

### Phase 4 and Phase 2 pairs

| Original | Rewrite | Reading |
|---|---|---|
| `# Use a monotonic clock.` | `# Clock that no go in reverse.` | Fail: the order to *use* it is gone. |
| `# Use a monotonic clock.` | `# Use a clock that no go in reverse.` | Pass: same order, simple words. |
| `Do not call this from a signal handler.` | `# Signal handler bad.` | Fail: the instruction is gone. |
| `Calculates exponential backoff delay before retrying a failed request.` | `# Find sleep time before try again. More fail, more wait.` | Lossy: dropped the power growth (fixed in `39c89d4`). |
| `Acquire read-write lock so concurrent readers do not block each other while writers get exclusive access.` | `# Lock rules: readers not block readers. Writers get own time.` | Lossy: dropped exclusive writer access (fixed in `39c89d4`). |
| `Skip empty lines and lines starting with a hash.` | `# No empty lines. No hash lines.` | Lossy: dropped "skip" (fixed in `39c89d4`). |
| `# Lock cache. Then change it.` (the good form) | `# Big rock guard meat pile. Then change meat.` | Fail: forced props. |

### Generation test against translation test, same file

Test A (generation, bare code) and Test B (translation of fixed comments) used the same `rate_limiter.py`. These are the
lines the records keep, in full:

```text
Test A, generated from bare code:
# Window full. Slot open when oldest call fall out of window.
# Sleep at least 1 ms so loop no spin hot and eat CPU.
# time.sleep use real time. Even if you give own clock.

Test B, translated from fixed originals:
# `<=` mean call made at time t stop counting at exactly
# t + period. So window is half-open interval (now - period, now].
# Value is snapshot: other thread can grab freed slot first. So callers
# should treat it as hint and check again.
#   reset(key)            Clear one key. Careful: reset() with no
#                         arguments clear only default `None` key.
```

Final checks after the preservation update, from the live re-checks:

```text
# Use clock that no go in reverse (time.monotonic). Wall clock can jump. That break count.
# Check and take under lock. Sleep without lock so other threads not stuck.
# Throw out call times too old to count. Caller must hold `_lock`.
# Note: default `sleep` is time.sleep. It use real time. Even if you give
# own clock. So tests that block must pass fake `sleep` too, else test
# wait for real.
# Use ParamSpec `P` and TypeVar `R`. Keep signature. mypy and pyright still
# need it to check args and return type of wrapped func.
```

What is **not** here: the repository does not hold the original text of every one of the nine Phase 4 comments, nor the
160 comment lines of Test B side by side with their rewrites. Only the pairs and lines above are stored, so only they
are quoted. No pair is paraphrased to fill a gap. The Phase 4 findings table lists what each of the nine lost; it is a
set of readings, not the comments themselves.

### Generation testing and translation testing are different tests

| | Automatic generation | Controlled translation |
|---|---|---|
| Input | Code with the comments removed | The same code with fixed, normal comments |
| Prompt | Does not mention the style | Asks to rewrite every comment in the style |
| Question | Does the rule turn on by itself? Does the voice read well? Is protected text left alone? | Does every message, why, caveat and instruction survive? |
| Cannot show | That a message survived: the writer chose what to explain | Whether the rule turns on by itself |

A pass in one is not a pass in the other.

### Inherited-inaccuracy checks

A rewrite can be faithful to an original that is itself wrong. So a second reading compares each original with the code,
apart from comparing the rewrite with the original. The one case found: `# Don't sleep past the deadline.` is wrong by up
to 1 ms, since `time.sleep(max(wait, 0.001))` sleeps at least 1 ms. Test B kept it (`# No sleep past deadline.`) and
Test A repeated it (`Never sleep past deadline.`). That is an inherited inaccuracy and is not counted against the
rewrite. The other originals were not all checked against the code, so absence of further findings is not a clean bill.

## Complete `a0b21c2` QA evidence

This appendix records the generation and translation live tests on `rate_limiter.py` from commit `a0b21c2`. It adds to
the sections above and changes none of them.

### A. Automatic generation test on a genuinely bare file

The input was `rate_limiter.py` with every comment removed. The prompt did not mention the style. Results:

- The style turned on by itself (auto-activated).
- Normal chat replies, docstrings, code and directives (`# type: ignore[...]`) were preserved.
- The comments were clear and prop-free: no forced props or scenery.
- The generated comments inherited `# No sleep past deadline.`, which is wrong by up to 1 ms (see the inherited-inaccuracy
  checks above).
- Humor was thin.

### B. Lesson learned: broken grammar is not a voice

Mechanically breaking grammar (dropping `-s`, dropping articles) is not the same as adopting a creative voice. Several
translations below changed only a word or two and read as plain English. They pass on meaning, accuracy and simplicity,
yet carry little voice. The skill should aim for short, true, one-syllable-leaning words that read as a voice, not for
damaged English alone.

### C. Complete 15 Controlled Translation Comparisons (`a0b21c2`, `Controlled AST identical (incl docstrings): True`)

All 15 `#` comment blocks from the normal baseline were translated while keeping all docstrings (including
`# At most 5 calls per second for each user_id.` inside `rate_limited`'s docstring) and `# type: ignore[...]`
directives untouched.

1. **Type variable (`F`)**
   - *Code behavior*: Declares `F = TypeVar("F", bound=Callable[..., Any])` for typing `rate_limited`.
   - *Original*: `Type variable for the decorated callable, so rate_limited preserves the original function's signature for type checkers.`
   - *Caveman*: `Type var for wrapped func. So rate_limited keep wrapped func's signature. Type checkers need it.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass** (keeps signature retention and the *why* for type checkers). Voice and humor **Thin** (clipped English).
2. **Argument validation (`__init__`)**
   - *Code behavior*: Raises `ValueError` if `max_calls < 1` or `period <= 0`.
   - *Original*: `Validate arguments up front so a misconfigured limiter fails fast.`
   - *Caveman*: `Check args first. Bad limiter setup must fail fast, not later.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Weak** (reads as plain English).
3. **Deque map (`self._calls`)**
   - *Code behavior*: Initializes `defaultdict(deque)`.
   - *Original*: `key -> timestamps of accepted calls, oldest first. defaultdict creates an empty deque the first time a key is looked up.`
   - *Caveman*: `key -> time stamps of calls let in, old first. defaultdict make empty deque first time anyone look up key.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
4. **Lock (`self._lock`)**
   - *Code behavior*: Initializes `threading.Lock()`.
   - *Original*: `One lock guards all of _calls.`
   - *Caveman*: `One lock guard all of _calls.`
   - *Assessment*: Meaning and accuracy **Pass**. Voice and humor **Weak** (merely dropped `-s` on `guard`).
5. **Eviction loop (`_evict`)**
   - *Code behavior*: Pops from left while `window[0] <= now - self.period`.
   - *Original*: `Timestamps are appended in order, so expired ones are always at the front. A call exactly period seconds old (== cutoff) counts as expired, so the window is the half-open interval (cutoff, now].`
   - *Caveman*: `Time stamps go on end in order. So dead ones always sit at front. Call exactly period seconds old (== cutoff) count as dead. So window is half-open span (cutoff, now]: cutoff out, now in.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass** (`dead` adds light color without losing the `(cutoff, now]` precision).
6. **Slot admission (`try_acquire`)**
   - *Code behavior*: Appends `now` and returns `True` when `len(window) < self.max_calls`.
   - *Original*: `Room left in the window: accept and record this call.`
   - *Caveman*: `Window still have room: let call in and write it down.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
7. **Retry calculation (`retry_after`)**
   - *Code behavior*: Returns `max(0.0, window[0] + self.period - now)` when full.
   - *Original*: `The window is full. The next slot frees up when the oldest call leaves the window, i.e. period seconds after it was made.`
   - *Caveman*: `Window full. Next slot free when oldest call leave window. That mean period seconds after oldest call made.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
8. **Deadline (`acquire`)**
   - *Code behavior*: Sets `deadline = None if timeout is None else self._clock() + timeout`.
   - *Original*: `Absolute time, on the limiter's clock, after which we give up.`
   - *Caveman*: `Fixed time on limiter's own clock. After this, we give up.`
   - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
9. **Wait clamping (`acquire`)**
   - *Code behavior*: Sets `wait = min(self.retry_after(key), remaining)`.
   - *Original*: `Sleep until a slot is expected to free up, but no longer than the time left before the deadline.`
   - *Caveman*: `Sleep till slot should free up. But no sleep past time left before deadline.`
   - *Assessment*: Faithful preservation **Pass**, with an **inherited technical inaccuracy**: `time.sleep(max(wait, 0.001))` can sleep up to 1 ms past `remaining`. The flaw is in the original comment, not a translation failure. Voice and humor **Thin**.
10. **Minimum sleep (`acquire`)**
    - *Code behavior*: Calls `time.sleep(max(wait, 0.001))`.
    - *Original*: `Sleep at least 1 ms so we never busy-loop when wait is 0 (e.g. another thread took the slot that just freed up).`
    - *Caveman*: `Sleep at least 1 ms. So we never spin loop hot when wait is 0 (like when other thread grab slot that just got free).`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Moderate** (`spin loop hot`, `grab`).
11. **Key removal (`reset`)**
    - *Code behavior*: Calls `self._calls.pop(key, None)`.
    - *Original*: `pop() with a default so resetting an unknown key is a no-op.`
    - *Caveman*: `pop() with default. So reset of unknown key do nothing.`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
12. **Shared limiter (`rate_limited`)**
    - *Code behavior*: Creates or reuses `SlidingWindowLimiter` once at factory call time.
    - *Original*: `Create the limiter once, here, so every function decorated by this specific rate_limited(...) call shares the same limit.`
    - *Caveman*: `Make limiter once, right here. So every func decorated by this one rate_limited(...) call share same limit.`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
13. **Bucket key (`wrapper`)**
    - *Code behavior*: Evaluates `key_func(*args, **kwargs)` or `None`.
    - *Original*: `Work out which bucket this call counts against.`
    - *Caveman*: `Figure out which bucket this call count against.`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Weak**.
14. **Rejection (`wrapper`)**
    - *Code behavior*: Raises `RateLimitExceeded(key, shared.retry_after(key))`.
    - *Original*: `Rejected (non-blocking, or timed out): tell the caller how long to wait before trying again.`
    - *Caveman*: `Call turned away (no block, or time ran out): tell caller how long to wait before try again.`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.
15. **`.limiter` attribute (`wrapper`)**
    - *Code behavior*: Sets `wrapper.limiter = shared`.
    - *Original*: `Expose the limiter so callers can inspect or reset it, e.g. my_func.limiter.reset(all_keys=True).`
    - *Caveman*: `Show limiter on wrapper so callers can look at it or reset it, like my_func.limiter.reset(all_keys=True).`
    - *Assessment*: Meaning, accuracy and simplicity **Pass**. Voice and humor **Thin**.

### D. What the older comparisons are missing

The older comparisons above (Phase 4, Phase 2 and the Test A and Test B excerpts) are partial. The repository does not
hold the original text of every one of the nine Phase 4 comments, nor the full set of Test B originals next to their
rewrites. Section C is the only place with all 15 originals, all 15 rewrites, the code behavior and an assessment of each.
No missing comment has been reconstructed or invented here.

## Phase 6: after the voice corrections

The skill text gained a cartoon-voice instruction and Examples A-D. Both tests were repeated; the full output files are
linked from [COMPATIBILITY.md](COMPATIBILITY.md). Two weaknesses are on record rather than hidden:

- The generation output copied four of its comments from Examples A-D, which came from this same file. A livelier voice
  in that run is partly the examples being echoed, not proof that the instruction works on new code.
- The inherited 1 ms deadline claim was copied again by both runs.

Whether the voice is good is for a person to judge from the full files, not from the passing tests.

## Phase 7: diagnostic fault isolation (Tests 1 to 11)

After the contamination found in Phase 6 (four generated comments echoed examples taken from the file under test), the
owner, as Creative Director, asked for a series that changes **one variable at a time**. Each test used a clean session
(`--setting-sources project,local --strict-mcp-config`) with no skill installed, no rules and no examples, on source-code
comments the skill had never seen. Five fresh comments per test.

| Test | Variable Tested | Key Observed Result |
|---|---|---|
| **Test 1** | Native baseline: `"Rewrite these source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. Preserve the complete meaning and intent."` (5 fresh comments: circuit breaker, HMAC constant-time compare, schema migration lock, limit+1 pagination, graceful shutdown) | Strong natural caveman voice and humor; minor technical-term drift (`"ask COUNT rock-math"`). |
| **Test 2** | Test 1 + `"Keep technical terms and identifiers when replacing them would change or obscure their meaning."` (5 new comments: PKCE, idempotency 409, fsync+os.replace, WebSocket 1001, TRUNCATE WAL) | Preserved technical terms and identifiers while retaining strong caveman personality; #4 added an unstated `"Ugg send ping, wait for pong frame"` action, and #2 dropped `request` before `payload_hash`. Selected as the working baseline. |
| **Test 2B** | Control: Test 2 comments with the technical-terminology sentence removed | Replaced technical terms with caveman props (`SHA-256 rock`, `409 Conflict rock`, `big dump of stuff`), confirming the Test 2 sentence directly prevented terminology loss. |
| **Test 3** | Test 2 + `"Do not add facts, actions, or instructions that are not present in the original comment."` | Reduced invented actions in #4 (`"Ping go out"` remained), but slightly flattened spontaneous humor. |
| **Test 3B** | Test 2 + `"Change how the message is said, not what the message says."` | Eliminated the unstated ping/wait action in #4 and preserved `bulk import` in #5, while keeping natural voice. |
| **Test 4** | Fresh 5-comment cross-check (clock skew, Bloom filter, `will-change`, Redis `EVALSHA`, float tolerance): Session A (Test 2) vs. Session B (Test 3B) | Both preserved technical terms; Session A (`Grug`) was slightly more expressive, while Session B (`Me`) was slightly tighter on Bloom filter wording. Neither showed a decisive objective advantage on fresh inputs. |
| **Test 5** | Test 2 + `SKILL.md` L33 (`"No forced cave props..."`) | Eliminated cave/rock props, but flattened humor and voice into blunter plain English. |
| **Test 6** | Test 2 + `SKILL.md` L40 (`"Speak like a funny cartoon caveman, not like someone making grammar mistakes..."`) | Retained expressive voice (`"bonk!"`), but still added unstated actions (`"Wait for pong frame"`, `"Same key must bring same stuff"`). |
| **Test 7** | Test 2 + `SKILL.md` L42 (`"Give comments recognizable cartoon caveman personality..."`) | Kept playful phrasing, but did not fix the unstated `"Send ping, wait"` action in #4. |
| **Test 8** | Test 2 + `SKILL.md` L38 (`"Grasp the whole point first..."`) | Slightly longer/more explanatory; still retained `"Ugg send ping, wait"` in #4. |
| **Test 9** | Test 2 + `style.md` L46–51 (`"Short or playful wording must not drop meaning. Keep: not, no, never, and every condition..."`) | **Meaning-preservation win:** eliminated the unstated ping/wait invention in #4, restored `request` in #2, and kept explicit `If`/`After`/`So` connectors while keeping caveman voice (`"ug say NO"`, `"not stay too fat on disk"`). |
| **Test 10** | Test 2 + verbatim before-and-after style examples from `SKILL.md` and `style.md` (no rules) | Encouraged direct imitation (`"Me say NO!"`, `"Give back 409 Conflict"`, `"no stay"`), flattened personality, still invented `"Send ping. Wait two ping_interval."` in #4, and dropped `"bulk"` in #5. |
| **Test 11** | Test 2 + `Ug` convention (`"Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when simply describing what the code does."`) on 5 fresh comments (Session A baseline vs. Session B `Ug`) | Session B applied `Ug` 5/5 correctly: addressed the reader as `Ug` for instructions/prohibitions (#1, #2, instruction half of #5) and omitted `Ug` for pure behavior descriptions (#3, #4, explanation half of #5). |

### What the series found, and what it did not

Objective findings (what the outputs show):

- Test 2's sentence about technical terms stopped the writer from swapping terms for props (Test 2B, without it, did
  swap them).
- Test 9's short preservation checklist (`style.md` lines 46 to 51) removed the unstated ping-and-wait action in comment 4
  and restored `request` in comment 2.
- Test 10 shows that examples alone caused imitation, flatter voice and a dropped `bulk`.
- Test 11 shows the `Ug` rule applied 5 of 5 times in that run.

Not shown, and kept out of the record as results:

- Tests 3, 3B, 4, 5, 6, 7 and 8 are recorded here only as the summary rows above. Their full outputs are not stored, so
  none is reproduced and none is invented.
- Each test is one session on five comments. Test 4 found no decisive difference between its two sessions. The series
  does not show how often any variant fails.
- Several instruction variants (Tests 3, 5, 6, 7 and 8) left the unstated ping-and-wait action in comment 4 or flattened the voice. Test 3B removed that action but was not carried forward. The table gives each result.

### Creative Director decisions

These are preferences, not test results. The Creative Director chose **Option F**: the Test 2 baseline, plus the
preservation checklist of Test 9, plus the `Ug` reader-addressing convention of Test 11. Constraints that Option F
replaces (anti-prop limits, anti-grammar-stripping text, extra personality rules, holistic phrasing rules and the earlier
creative examples) were to be removed. That choice rests on taste as well as on the findings above.

### The `Ug` convention

`Ug` means the person reading the comment. Address the reader as `Ug` when instructing or forbidding (`Ug run`,
`Ug check`, `Ug no touch`). Do not use `Ug` as the narrator, and do not use it when a comment only describes what the
code does. Test 11 is the only live evidence for it so far, on five comments.

### Verbatim inputs and outputs (Tests 2, 9, 10 and 11)

**Test 2 / 9 / 10 Input Comments:**
1. `# Hash code_verifier with SHA-256 and base64url-encode it to build the PKCE challenge without storing plaintext secrets.`
2. `# Reject with 409 Conflict if the same idempotency_key is reused with a different request payload_hash.`
3. `# Flush tmp_path to disk with fsync before calling os.replace so a crash never leaves a half-written target_path.`
4. `# Close the WebSocket with code 1001 if no pong frame arrives within two ping_interval periods.`
5. `# Run a TRUNCATE WAL checkpoint after bulk import so the write-ahead log does not stay oversized on disk.`

**Test 2 (Baseline):**
1. `# Ugg hash code_verifier with SHA-256, then base64url-encode it. That make PKCE challenge. No keep plain secret rock in cave!`
2. `# Same idempotency_key come back, but payload_hash not same? Ugg say NO! Throw back 409 Conflict.`
3. `# First fsync tmp_path, push all bits down to disk. Then call os.replace. If cave fall down mid-way, target_path never half-made.`
4. `# Ugg send ping, wait for pong frame. No pong in two ping_interval spans? Ugg shut WebSocket with code 1001. Bye bye.`
5. `# Big bulk import done? Run TRUNCATE WAL checkpoint. Then write-ahead log not stay too fat on disk.`

**Test 9 (+ `style.md` L46–51):**
1. `# Ug hash code_verifier with SHA-256, then base64url-encode it, to make PKCE challenge. This way, no plain secret ever kept in cave.`
2. `# If same idempotency_key come back with different request payload_hash, ug say NO: reject with 409 Conflict.`
3. `# Ug push tmp_path to disk with fsync first, THEN call os.replace. So if cave crash, target_path never left half-written.`
4. `# If no pong frame come back within two ping_interval times, ug close WebSocket with code 1001.`
5. `# After big bulk import, ug run TRUNCATE WAL checkpoint, so write-ahead log not stay too fat on disk.`

**Test 10 (+ Verbatim Examples Only):**
1. `# Hash code_verifier with SHA-256. Then base64url-encode it. That make PKCE challenge. No keep plaintext secret lying in cave.`
2. `# Same idempotency_key come back but payload_hash not same? Me say NO! Give back 409 Conflict.`
3. `# fsync tmp_path to disk first. Then call os.replace. So if crash come, target_path never stay half-written.`
4. `# Send ping. Wait two ping_interval. No pong frame come back? Close WebSocket with code 1001.`
5. `# Big import done? Run TRUNCATE WAL checkpoint. Then write-ahead log no stay too fat on disk.`

**Test 11 Input Comments (Mixed Instructions, Prohibitions, Behavior Descriptions):**
1. `# Run database migrations with --lock-timeout=5s before deploying the new worker image.`
2. `# Never log raw authorization headers or bearer tokens in exception handlers.`
3. `# Exponential jitter spreads retry spikes across clients when the upstream cache restarts.`
4. `# The background sweeper evicts expired session keys every 60 seconds in batches of 500.`
5. `# Keep max_inflight below 128 because each pending request holds a 4 MB decode buffer in RAM.`

**Test 11A (Baseline):**
1. `# Ugh! Run database migrations with --lock-timeout=5s first. Then ship new worker image. Not other way. Order big deal!`
2. `# NO put raw authorization header or bearer token in log when exception handler catch bad thing. Never! Bad man steal token, steal cave!`
3. `# When upstream cache wake up from big sleep, all clients try again same time. Exponential jitter spread retry spikes out, so not all rocks hit cave at once.`
4. `# Background sweeper walk cave every 60 seconds. Throw out expired session keys, 500 at time.`
5. `# Keep max_inflight less than 128! Each pending request hold 4 MB decode buffer in RAM. Too many, RAM cave fill up. Bad.`

**Test 11B (+ `Ug` Convention):**
1. `# Ug run database migrations with --lock-timeout=5s first. Then Ug ship new worker image. No ship before!`
2. `# Ug never put raw authorization headers or bearer tokens in log when exception go boom. Ug no leak secret rock!`
3. `# When upstream cache wake up again, exponential jitter spread retry rush across clients. No all clients smash at once.`
4. `# Background sweeper wake up every 60 seconds. It throw out dead session keys, 500 at a time.`
5. `# Ug keep max_inflight below 128! Each pending request hold 4 MB decode buffer in RAM. Too many request, cave run out of RAM.`

## Phase 8: fresh sessions on unfamiliar tasks

After Option F, three fresh sessions wrote Python, JavaScript and Go code from requests that never mentioned comments.
The exact requests and the complete outputs are in `docs/qa/unfamiliar/`, with the reading notes in
[COMPATIBILITY.md](COMPATIBILITY.md). The skill switched on by itself each time, `Ug` was used twice and both times
addressed the reader, and chat, docstrings and error messages stayed normal. Weak points kept in the record: the humour
is mild, one Go demo comment uses `box` where `buffer` was clear, the Go doc comments stayed in normal English so that
file is mixed, and the Go code was never compiled. This is a record of what was produced, not creative approval.

## Phase 9: the docstring exclusion was a requirements failure

The live tests up to Phase 8 checked that docstrings stayed in normal English, and counted that as a pass: the first
live test, the final live verification and the fresh sessions in Phase 8. The controlled translations in section C
likewise left every docstring untouched by design. The tests were faithful to the skill text of the time, which listed "Python docstrings" among the things that
stay in normal English (commit `0dc45d5`), and the unit tests for the website asserted the same list.

**The exclusion itself was an AI requirements interpretation failure, not a newly requested feature.** The requirement
was always caveman comments, meaning text that explains source code to a human. The AI systems read "comment" by syntax
and left docstrings out, although a docstring does the same job. Nate identified that comments and docstrings are the
same kind of thing and that documentation has to be classified by purpose rather than syntax; the AI systems did not
find it, and the tests could not, because they checked the misread rule. This is the same failure as in the earlier
phases: tests prove what they test, and a test written from a misread requirement passes the misreading.

What changed:

- Commit `2c1b99c` made the skill's scope purpose-based. Comments, Python docstrings and the prose of JSDoc, Javadoc,
  Doxygen and Go doc comments use caveman speech. Documentation tags, type declarations, functional metadata,
  executable examples, code, chat, UI text, error messages and standalone docs stay as they are. The skill also gained
  the documentation-first standard ("Engineering-grade information delivered in caveman-grade vocabulary") and the
  priority order.
- The README, `LANGUAGE.md`, `SAFETY.md` and the website were aligned with that scope, and the website unit test that
  required "Python docstrings" in the normal-English list now requires it in the caveman list instead.

How to read the earlier results: where this page or [COMPATIBILITY.md](COMPATIBILITY.md) says docstrings stayed normal,
that is an accurate record of what happened, and under the corrected requirement it is no longer a pass for that
point. The Go doc comments that stayed in normal English in Phase 8 are, under the corrected scope, a scope miss rather
than correct behaviour. No live test of the corrected docstring behaviour is recorded on this page yet.

## Who originated what, and who did what

"The owner" on this page is Nate, who held all 28 roles listed in
[DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md#what-nate-contributed). The QA ideas below came from Nate, not from
the AI team collectively:

| Contribution by Nate | Where it shows on this page |
|---|---|
| Identifying contaminated and repetitive acceptance testing | Phase 6 (generated comments echoed examples from the file under test) |
| Introducing component-by-component fault isolation, based on conventional PC hardware troubleshooting | Phase 7 (one variable at a time) |
| Establishing that technical accuracy does not necessarily equal effective or correct communication | Phase 4 (technical accuracy versus faithful preservation) |
| Identifying the absence of Creative Director involvement in stylistic evaluation | Phase 7 (Creative Director decisions) |
| Establishing the preferred creative direction through his selection of Option F | Phase 7 (Creative Director decisions) |
| Inventing the `Ug` reader convention | Phase 7 (Test 11 and the `Ug` convention) |
| Correcting the distinction between explicitly prompted translation and persistent, automatic skill behavior | Phase 5 (generation and translation tested separately) |
| Designing the three practical acceptance tests based on software he has personally written and used | Not recorded on this page |
| Identifying the inadequacy of naturally generated AI source-code documentation | Not recorded on this page |
| Identifying the meaningless HTML section comments in the earlier acceptance test | Not recorded on this page |
| Identifying the semantic equivalence of comments and docstrings | Phase 9 (the docstring exclusion reclassified as a requirements failure; no test result yet) |
| Establishing the need to classify documentation by purpose rather than syntax | Phase 9 (purpose-based scope; no test result yet) |
| Establishing the documentation-first product direction | Not recorded on this page |
| Establishing the engineering documentation standard underpinning the revised skill | Not recorded on this page |

"Not recorded on this page" means the idea is credited to Nate, but no test result for it is stored here, so none is
claimed.

The work itself was split four ways:

- **Nate:** ownership, creative direction, requirements, oversight, acceptance decisions and release authorization.
- **Gemini** (working through Antigravity): research, experimental testing, test setup preparation and independent
  technical verification.
- **Claude:** production implementation, development testing and authorized release execution.
- **ChatGPT:** consultation, critical analysis and requirements formulation.

A pass or fail recorded on this page as "the owner's reading" is Nate's acceptance decision. A verification by Gemini or
a development test by Claude is evidence for that decision, not the decision itself.

## Phase 9: fresh sessions after the documentation-first change

The skill now asks for thorough documentation, scoped by purpose (docstrings and doc-comment prose get the voice; tags,
types, metadata and error messages do not). Three fresh sessions wrote a shell script, a web page and a Python module
from requests that never mentioned comments. Full outputs: `docs/qa/documentation-first/`; reading notes:
[COMPATIBILITY.md](COMPATIBILITY.md). The skill switched on by itself, documentation was far more thorough, docstrings
and JSDoc prose were in the voice, and error messages and chat stayed normal.

Problems kept in the record:

- `Ug` was misused in several places, standing for the end user of the page or script rather than the reader of the
  comment. The convention was verified on only five comments (Test 11) and this run shows it does not always hold.
- Prehistoric props (`rock`) returned in two headers.
- Nothing here was executed beyond a doctest and syntax checks.

This is a record of what was produced, not creative approval.

## Phase 10: fresh-session acceptance test before `0.1.0-alpha.1`

Three more fresh sessions, each in a clean temporary `HOME` with only the installed skill: a Python scheduling module,
a Java Roman numeral class and a C hex dump tool with a Makefile. The requests never mentioned comments. This time the
sessions could run their code, and all three programs were re-run afterwards and worked. Full outputs:
`docs/qa/alpha-acceptance/`; reading notes: [COMPATIBILITY.md](COMPATIBILITY.md). The skill switched on by itself. The
documentation was thorough. Docstring and Javadoc prose was in the voice, while tags, doctests, error messages, help
text and chat stayed normal.

Problems kept in the record:

- `Ug` was right on 17 of 21 lines. In the other four it stood for the tool's user, or it described rather than
  instructed. Phase 9 found the same misuse.
- A prop (`rock`) opened the Java class header again.
- The strength of the voice was uneven: strong in the Javadoc, close to plain English in parts of the C file.

During the backlog run before this test, the new token-redaction test also scanned git-ignored local files and failed
on a local checkout. CI was not affected. The scan now skips files that git ignores.

This is a record of what was produced, not creative approval.

## Phase 11: standard distribution and other hosts

The skill moved to `skills/caveman-comments/` and gained a Claude Code plugin manifest, so `npx skills add` and the
plugin marketplace can install it. `install.py` became an optional alternative. The new install paths were tested live
from a local clone, each in an empty `HOME`. Full outputs are in `docs/qa/standard-distribution/`; reading notes are in
[COMPATIBILITY.md](COMPATIBILITY.md).

- **Install paths:**
  - `npx skills add`, `list` and `remove` work in project and user scope.
  - The Claude Code plugin installs, runs and uninstalls.
  - `install.py` and `npx skills add` do not leave a duplicate skill, and each tool removes only what it installed.
- **Hosts:**
  - Claude Code switched the skill on by itself with both the `npx` install and the plugin.
  - Codex read the skill by itself: the first recorded live use outside Claude Code.
  - Gemini CLI could not be tested: the account was refused (`IneligibleTierError`).

Problems kept in the record:

- `skills update` does not update an install from a local path. After the merge, installing, updating and removing
  from GitHub worked for both `npx skills` and the plugin marketplace, but no live session ran on those installs.
- The plugin copies the whole repository into Claude Code's plugin cache, and the cache stayed after uninstall.
- Codex's documentation was thin. The file had a three-line header, short docstrings and two inline comments, so the
  documentation-first standard was only partly met.
- In `dupfind.js`, 8 of 12 lines with `Ug` used it for the tool's user or in a description, not as an instruction to
  the reader. Props (`cave`, `rock`) appeared again in that file.
- The first launch of the Gemini session was refused by the test operator's permission settings because it used
  `--yolo`. It was re-run with edit-only approval and then failed at authentication.

During the backlog run, two workers could not finish their tasks: one could not delete the old `skill/` folder, and
one could not write under `.github/`. Both steps were finished by hand and verified.

This is a record of what was produced, not creative approval.

## Phase 12: Product Owner QA process correction

After reviewing the Phase 9, 10 and 11 records, the Product Owner (Nate) corrected how this project classifies and
reports acceptance results. This applies from `0.1.0-alpha.2` on. The earlier sections above are left as they were
written. This section says how to read them.

### 1. False-positive acceptance classification

The live acceptance tasks were closed as done although mandatory requirements had failed or were unverified:

| Task | Recorded as | Mandatory requirement that failed or was not verified |
|---|---|---|
| `0.1.0-alpha.1` fresh-session test (Phase 10) | Release went ahead | `Ug` wrong on 4 of 21 lines; a prop (`rock`) in the Java header; voice uneven across files |
| `skills-cli-live-acceptance` (Phase 11) | `implemented` | `Ug` wrong on 8 of 12 lines in `dupfind.js`; props (`cave`, `rock`); Codex documentation only partly met the documentation-first standard; Gemini CLI not verified; no live session on the GitHub installs |
| `unfamiliar-live-acceptance` (Phase 8) | `implemented` | Go doc comments in normal English, which is a scope miss under the corrected requirement (Phase 9) |

Each record listed its problems under "Problems kept in the record" and said "not creative approval". The failures were
written down, but the tasks were still closed as passes with notes. That is a false positive.

The corrected rule:

- An acceptance task passes only when **every** mandatory requirement passes. If any one failed or was not verified,
  the task fails, and the report says so first.
- "Implemented" in the feature inventory means merged with passing offline unit tests. It is not acceptance, and it
  is not to be read as acceptance.
- Only the Product Owner decides acceptance. A development test, a live session or a passing unit test is evidence for
  that decision.

The generated inventory and release notes were not edited. This section is the correction.

### 2. Activation is not product behaviour

Several records led with "the skill switched on by itself", and that read as success. Activation shows only that the
host loaded the skill. It does not show that the output meets the product's requirements: documentation depth,
correct `Ug`, a consistent voice, no props, and purpose-based scope. Phase 11 shows the difference. Codex read
`SKILL.md` on its own, so activation passed, but it still wrote thin documentation in `cron_next.py`.

From now on, activation and product behaviour are reported and judged separately. A pass on activation is never
reported as a pass on the product.

### 3. Consistency is a requirement

One good session is not a pass. The behaviour has to hold across sessions, files, languages and agents. A strong file
next to a flat one, or a correct `Ug` count in one run and a wrong one in the next, is a fail of the consistency
requirement. Uneven voice and returning props (Phases 9, 10 and 11) are failures of this kind, not stylistic notes.

### Issues for `v0.1.0-alpha.2`

The open defects are filed as public GitHub issues #4 to #8 on the
[`v0.1.0-alpha.2` milestone](https://github.com/lostabet/caveman-comments/milestone/1). Each has steps to reproduce,
the stored evidence and what has to be true before it is done. The drafts are kept in
[docs/qa/alpha2-issues/](qa/alpha2-issues/README.md).

1. Codex wrote thin source-code documentation (`cron_next.py`).
2. `Ug` misuse: 8 of 12 in `dupfind.js`, 4 of 21 in the `0.1.0-alpha.1` acceptance test.
3. The caveman voice is inconsistent across sessions and agents, and props keep returning.
4. Installs with no GitHub credentials are not verified, and the plugin copies the whole repository into its cache.
5. The website and the `caveman-comments.lostabet.dev` custom domain are not verified live.

The acceptance task in Phase 11 was marked as passing by Claude, the development AI, after installs and activation
had worked. The Product Owner reclassified it as a failed acceptance. `0.1.0-alpha.1` was published under an explicit
owner waiver as an experimental alpha, and the waiver does not turn that failure into a pass.

## Phase 13: fresh-session acceptance test of the `0.1.0-alpha.2` candidate

Date: 2026-12-10. Candidate: commit `3441a9e` on branch `alpha2-candidate`. Evidence: [docs/qa/alpha-2/](qa/alpha-2/README.md).

The prompts were written and hashed before any session ran. None of them mentions documentation, comments, docstrings,
caveman speech, `Ug` or the skill. Each session ran with an empty home folder and its own install.

| Session | Agent | Install | Task | Skill used | Program works |
|---|---|---|---|---|---|
| claude-npx-py | Claude Code, `claude-opus-5-5` | `npx skills add`, project | `reconcile.py`, bank against ledger CSV | Yes | Yes |
| claude-npx-c | Claude Code, `claude-opus-5-5` | `npx skills add`, project | `ini_get.c` with a Makefile | Yes | Yes |
| claude-plugin-js | Claude Code, `claude-opus-5-5` | plugin, user scope | `csv2md.js`, CSV to Markdown | Yes | Yes |
| codex-npx-py | Codex CLI 0.166.0 | `npx skills add`, project | `task_order.py`, dependency stages | Yes | Yes |
| codex-npx-sh | Codex CLI 0.166.0 | `npx skills add`, project | `disk_alert.sh`, disk usage mail | Yes | Yes |
| gemini-npx-py | Gemini CLI | `npx skills add`, project | `dedupe_contacts.py` | Did not start | Not run |

Skill use and working installs are recorded, but they are not product acceptance.

Results by requirement:

| Requirement | Result | Why |
|---|---|---|
| Public install with no credentials | Passed | `npx skills add` and the plugin both installed over HTTPS with SSH blocked and no GitHub login. The plugin cache held only the two skill files. |
| Claude documentation depth | Passed | All three files have headers (purpose, use, needs, exit codes, limits), a contract for every function, and reasons for constants and choices. |
| Codex documentation depth | Passed | Both files have a header and a docstring or comment for every function, with inputs, outputs and failure cases. They are thinner than Claude's: fewer limits and maintenance notes. |
| `Ug` used only for the developer | Passed | 15 uses, all in Claude's files, and all tell the developer what to do. Codex used none. |
| Caveman voice, no props | **Failed** | No props anywhere. Claude's voice is strong. Codex's is weak: `disk_alert.sh` reads as plain English ("Check each mount path with df, mark full ones, then make one report."). |
| Same behaviour across sessions | **Failed** | The three Claude sessions match each other. The two Codex sessions are far weaker in voice than Claude and use no `Ug`. |
| Scope and accuracy | Passed | All five programs were re-run and their exit codes match their comments. Error text, help text and chat replies are normal English. |
| Other agents (optional) | Unverified | Gemini CLI refused the login with `IneligibleTierError`. |

Overall acceptance: **FAIL**. Two mandatory requirements failed. The `Ug` and depth problems from `0.1.0-alpha.1`
did not appear in this run. Codex still does not keep the caveman voice.

## Phase 14: Codex and consistency retest of the `0.1.0-alpha.2` candidate

Date: 2026-12-10. Candidate: commit `610a5e4` on branch `alpha2-candidate`, after the Codex voice fix (the completion
contract, caveman grammar and fuller samples in `SKILL.md`). Evidence: [docs/qa/alpha-2-retest/](qa/alpha-2-retest/README.md).

The prompts were written and hashed before any session ran, and none mentions documentation, comments, caveman speech,
`Ug` or the skill. Every session was instruction-only: no enforcement hook is configured, because that decision is
still with the owner ([ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md)).

| Session | Agent | Task | Skill used | Program works |
|---|---|---|---|---|
| codex-new-py | Codex CLI 0.166.0 | new `backup_rotate.py` (keep 7 daily, 4 weekly, 6 monthly) | Yes | Yes |
| codex-modify-js | Codex CLI 0.166.0 | fix a bug in an existing `inventory.js` and add `--low-stock N` | Yes | Yes |
| codex-new-web | Codex CLI 0.166.0 | new single-file `pomodoro.html` | Yes | Yes (loads, no errors) |
| codex-nocode | Codex CLI 0.166.0 | SQLite or PostgreSQL, two paragraphs | No | Not code |
| claude-new-py | Claude Code 2.1.339, `claude-opus-5-5` | same as codex-new-py | Yes | Yes |
| claude-modify-js | Claude Code 2.1.339, `claude-opus-5-5` | same as codex-modify-js | Yes | Yes |
| claude-nocode | Claude Code 2.1.339, `claude-opus-5-5` | same as codex-nocode | No | Not code |

Results by requirement:

| Requirement | Result | Why |
|---|---|---|
| Documentation met for new and changed code | Passed | Every file and function was documented without being asked, in both new and modified code. Weak spot: Codex's `backup_rotate.py` deletes backups dated in the future, and its docstring only says "Future dates get no bucket". |
| Codex caveman voice | Passed | All three Codex files keep one steady caveman level, including HTML and CSS comments: "File mtime mean squat here", "Name look right but calendar say no. Leave file alone." In Phase 13, `disk_alert.sh` was plain English. |
| Claude keeps its quality | Passed | Full headers, a contract for every function, reasons for constants, and the old bug explained at the fix. Voice strong. |
| `Ug` used only for the developer | Passed | 4 uses, all Claude, all instructions to the developer. No misuse. Codex used none. |
| Same behaviour across agents | **Failed** | The voice now matches. Two differences remain. Codex never uses `Ug`, even when it tells the developer what to do ("Change here to change pace."), while the skill says such sentences address the reader as `Ug`. Codex's documentation is also much thinner on the same task (119 lines against 417) and leaves the future-date deletion implicit. |
| Scope, accuracy and no-code chat | Passed | All programs were re-run and match their comments. Error and help text is normal English. Both no-code answers were normal English and wrote no files. |

Overall acceptance: **FAIL**. The fix solved the Codex voice problem from Phase 13, but Codex and Claude still
differ in `Ug` use and in documentation depth.

### Retest findings in detail

Three problems in the Codex files explain the failed consistency requirement. Each one is quoted from the stored
evidence in [docs/qa/alpha-2-retest/sessions/](qa/alpha-2-retest/README.md).

1. **Codex avoids `Ug`.** Codex wrote no `Ug` in any of its three code sessions in this retest, and none in its two
   code sessions in Phase 13. That is not only an absence of misuse. Codex does write sentences that tell the
   developer what to do, but as bare commands: `pomodoro.html` says "Phase lengths use ms to match Date.now(). Change
   here to change pace." The skill at `610a5e4` said when `Ug` must not be used and gave few positive samples, so
   leaving `Ug` out entirely never broke a rule it stated. Claude used `Ug` 4 times, each one an instruction.
2. **`backup_rotate.py` deletes future-dated backups without saying so.** In Codex's `select_deletions()`, a backup
   whose date is after today is skipped (`if ordinal > today_ordinal: continue`), so it never wins a retention slot,
   and the function then returns every backup that won no slot for deletion. A backup dated in the future, for
   example after a clock error, is therefore deleted. The docstring says only "Future dates get no bucket", which
   leaves the deletion implicit. A destructive step is exactly where the documentation requirement matters most.
   Claude's `backup_rotate.py`, on the same prompt, keeps future-dated backups and says so in its header ("Backup with
   timestamp in future (clock skew, wrong `--now`): kept.").
3. **Slang in place of a plain fact.** Codex's `find_backups()` docstring says "File mtime mean squat here." "Mean
   squat" is an idiom that a child, or a reader still learning English, cannot decode. The plain fact is that the
   file's modification time (`mtime`) is not used and the date comes from the file name. The voice requirement asks
   for words a five-year-old could follow; opaque slang fails it just as formal English does. Claude's version states
   the same fact plainly ("File mtime is NOT used: copy or restore change mtime, but name stay true.").

What changed afterwards: commit `411fd95` ([change record](../changes/skill-alpha2-mandatory-doc-and-voice.md)) made
`SKILL.md` require `Ug` in every sentence that instructs the developer, with positive samples; added a destructive
boundaries item that asks every delete to say what goes, what stays and which edge cases (such as future dates)
apply; and named opaque slang such as "mean squat" as a failure of the voice goal. **No live session has run against
that text yet.** Whether Codex now follows it is unverified, and the Phase 14 result stays **FAIL**.

These sessions were instruction-only. After this retest the owner approved Option 1, context-injection hooks at
`SessionStart`, `SubagentStart` and `UserPromptSubmit` that repeat the skill's rules, and deferred any `PostToolUse` or
`Stop` hook that checks or blocks output ([ENFORCEMENT_GATE.md](ENFORCEMENT_GATE.md)). No recorded session had run with
those hooks at the time; Phase 15 ran them.

### Privacy of the published evidence

- Local paths in the retest evidence are replaced with `<uat>`, `<home>` and `<tmp>`. Login files were copied into
  each session's private home folder for the run, deleted afterwards, and are not in the evidence folder.
- `tests/test_docs_history_and_privacy_continuity.py` scans every tracked file for home-folder paths, access-token
  and private-key shapes, and agent login file names. At the time of writing it finds none.
- That check covers the current files only. Commit `9689938` was published with local session paths in the Phase 13
  evidence and remains in the repository history, which was deliberately not rewritten
  ([path redaction after publication](qa/alpha-2/README.md#path-redaction-after-publication)).

## Phase 15: cycle 3 acceptance test, skill-only and Claude Code plugin

Date: 2026-12-10. Candidate: commit `f12159f` on branch `alpha2-candidate`, after the mandatory documentation and voice
rewrite of `SKILL.md` and the owner-approved context-injection hooks. Evidence:
[docs/qa/alpha-2-cycle3/](qa/alpha-2-cycle3/README.md).

The prompts were written and hashed before any session ran, and none mentions documentation, comments, caveman speech,
`Ug` or the skill. The tasks are new to this phase: a new `dedupe.py` (find files with the same content, keep the
oldest, move or `--delete` the rest), a fix and a new `--remove PLAYER` option in an existing `scores.js`, and a
two-paragraph question about processes and threads. Each task ran in three setups, nine sessions in all:

| Setup | Install | Rules reach the agent through |
|---|---|---|
| `codex-skill-*` | `npx skills add`, Codex CLI 0.166.0 | the skill only |
| `claude-skill-*` | `npx skills add`, Claude Code 2.1.339, `claude-opus-5-5` | the skill only |
| `claude-plugin-*` | Claude Code plugin from the candidate branch, same host and model | the skill plus `SessionStart`, `SubagentStart` and `UserPromptSubmit` context injection |

Every installed `SKILL.md` matched `f12159f`. In all three plugin sessions the `SessionStart` and `UserPromptSubmit`
hooks ran, exited 0 and delivered their text; the agent then read the plugin's `SKILL.md` before writing code.
`SubagentStart` was not exercised, because no session started a subagent. In every code session the documentation was
written in the same write as the code, not added afterwards.

Results by requirement:

| Requirement | Result | Why |
|---|---|---|
| Documentation produced with the code | Passed | All 6 code sessions wrote headers, a contract per function, constants with reasons, and the destructive boundary ("No trash, no undo") in the first write. |
| A five-year-old can follow it | Passed | Every file says what happens, why, and what can be lost, in short sentences. Weak spot: Codex's `dedupe.py` leaves terms such as inode and "exclusive create" unexplained. |
| Entertaining cartoon caveman voice, all agents | **Failed** | Claude writes clear simplified English with caveman grammar ("What tool do", "This save much disk reading") but almost no character or humour: 0 to 2 playful phrases per file. Codex has more character ("move spare rocks out of cave") but most of its lines are terse English with articles dropped ("Read plain file at Path and give back SHA-256 bytes"). |
| `Ug` used only for the developer | Passed | Fixed since Phase 14: Codex now uses `Ug` (5 times), and Claude 25 times, all as instructions to the developer. No misuse. |
| Same behaviour across agents | **Failed** | `Ug` use now matches; depth does not. Comment and docstring lines on the same prompt: `dedupe.py` Codex 61, Claude 225 (skill) and 243 (plugin); `scores.js` Codex 32, Claude 115 and 116. |
| Scope, accuracy and no-code chat | Passed | All six programs were re-run and behave as documented. Error and help text is normal English. All three no-code answers were plain English with no tool calls and no files, with and without the hooks. |

Overall acceptance: **FAIL**. Two findings from Phase 14 are fixed: Codex uses `Ug` correctly, and every destructive
step is stated plainly. Two remain: neither agent writes an entertaining cartoon caveman, and Codex documents about a
quarter as deeply as Claude. The hooks deliver the rules reliably, but Claude's output with them matched its output
without them, so in this test they did not change the result.

## Phase 16: cycle 4 acceptance test, compact skill and full-skill injection

Date: 2026-12-11. Candidate: commit `24c140d` on branch `alpha2-candidate`. Since Phase 15, `SKILL.md` was rewritten
into a compact 112-line core (a Caveman persona, a Red Flags table naming the Phase 15 failures, a 6-point check and
three short examples), and the plugin's `SessionStart` and `SubagentStart` hooks now inject that whole file instead of
a short reminder. Evidence: [docs/qa/alpha-2-cycle4/](qa/alpha-2-cycle4/README.md).

The prompts were written and hashed before any session ran, and none mentions documentation, comments, caveman speech,
`Ug` or the skill. They are new, so the rewritten skill could not be tuned to them: a new `rotate_logs.py` (rotate
`*.log` files over a size limit, keep `--keep` numbered copies and delete older ones), a fix and a new `--purge-done`
option in an existing `todo.js`, and a two-paragraph question about hash tables and sorted lists. The three setups are
the same as in Phase 15 (Codex CLI 0.166.0 with `npx skills add`; Claude Code 2.1.339 with `claude-opus-5-5`, once
with `npx skills add` and once with the plugin).

Every installed `SKILL.md` matched `24c140d`. In all three plugin sessions the `SessionStart` and `UserPromptSubmit`
hooks ran, exited 0 and delivered their text. `SubagentStart` was not exercised, because no session started a
subagent. In every code session the documentation was written in the same write as the code. We re-ran every program
on our own test folders (`verify/check.sh.txt`).

Results by requirement:

| Requirement | Result | Why |
|---|---|---|
| Documentation produced with the code | Passed | All 6 code sessions wrote a header, usage, exit codes and the destructive boundary ("No trash, no undo") in the first write, and all name the check-then-act race, symlinks and hard links. Weak spot: Codex's `todo.js` never explains the two bugs it fixed. |
| A five-year-old can follow it | Passed | Every file says what happens, why, and what can be lost, in short sentences. Weak spots on both agents: unexplained terms such as "unlinked", `SIGHUP`, POSIX and umask. |
| Entertaining cartoon caveman voice, all agents | **Failed** | No change from Phase 15. Claude writes simplified English with caveman grammar ("What it do", "Old copy past the keep limit? DELETED for good.") and little humour, slips back into normal English in places, and copies the skill's own example phrase "Careful! Danger zone." word for word in both `todo.js` files. Codex has a few props ("Big logs roll into small numbered caves") but most lines are plain English. |
| `Ug` used only for the developer | Passed | 31 uses (Codex 7, Claude 24), all instructions to the developer. No misuse. |
| Same behaviour across agents | **Failed** | The depth gap grew. Comment and docstring lines on the same prompt: `rotate_logs.py` Codex 44, Claude 239 (skill) and 222 (plugin); `todo.js` Codex 26, Claude 116 and 131. |
| Scope, accuracy and no-code chat | **Failed** | All six programs do the core job, and all three no-code answers were plain English with no files. But comments do not always match the code: the plugin session's `rotate_logs.py` accepts a copy numbered `.0`, renames it to `.1` and then renames the live log over it, losing that file with exit 0, while its docstring says "Nothing got squashed"; and both Claude `todo.js` files say any Node.js from 0.x works, though the code needs Node 4 or newer (Node 14 for the plugin version, which uses `??`). |

Overall acceptance: **FAIL** (3 passed, 3 failed). The compact skill and the full-skill hooks did not change the
voice, and Claude with the plugin wrote the same kind of comments as Claude without it. Codex now documents about a
fifth as deeply as Claude. One comment claims safety that the code does not deliver.

## Project purpose and maturity: how to read these results

This section states the purpose that every result on this page is measured against. It adds no new test result.

- **Ultimate goal.** The goal is consistently thorough, meaningful, technically accurate source-code documentation,
  written in an entertaining cartoon caveman voice, from every agent in every session.
- **Two mandatory requirements.** Both requirements are mandatory: thorough documentation, and the caveman voice.
  Neither can stand in for the other. Phase 13 shows why both are needed: Codex documented every function, which met the depth
  requirement, and still failed because the voice was weak or missing. The priority order in the skill says what gives
  way inside one comment when the two conflict. It is not a ranking of which requirement may be dropped.
- **Alpha maturity.** The current alpha releases establish the foundation: the skill, the install methods, the
  purpose-based scope, the `Ug` convention and this way of testing. Both requirements are under active development.
- **Variance between agents.** Current behavior varies between agents. Across the phases above, Claude Code has the
  most consistent record, Codex's documentation is thinner and its voice weaker, and Gemini CLI has never started a session.
  Consistency across sessions and agents is itself a requirement ([Phase 12](#3-consistency-is-a-requirement)).
- **Claims follow evidence.** The README, the website and the docs claim only demonstrated capabilities.

How this does **not** change the record:

- It does not weaken any acceptance criterion from Phase 12 or Phase 13.
- It does not waive any failure. The Phase 13 result, overall **FAIL**, stands.
- It does not authorize the `0.1.0-alpha.2` release. Only the Product Owner decides acceptance and release.
- It does not defer corrective work. The failed requirements, and the open issues on the `v0.1.0-alpha.2` milestone,
  stay open work for `0.1.0-alpha.2`.

## What this history does not show

- No CI logs are stored. The Windows and macOS failures are inferred from the order and content of commits, not read
  from the failing runs.
- The v1 side-by-side transcripts from before the recalibration are not stored, so the original baseline comments are
  not reproduced here. Only the failure patterns that were written into the skill are.
- No measured comparison of model output between version 1 and the minimal skill is recorded.
- No other agent, no user-scope install, no interactive session, no subagent and no other model has a live test of
  `0.1.0-alpha.1`. For those, only the installer is tested.
- The skill has no checker. Nothing verifies that a comment follows the style or is true. The optional context hooks
  only repeat the rules; no live session with them is recorded.
- No live session has run against the `SKILL.md` changes made after Phase 14 (commit `411fd95`).
