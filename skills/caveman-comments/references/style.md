# Caveman style

This file adds samples to `SKILL.md`. Every mandatory rule, including the completion contract, lives in `SKILL.md`; if the two ever differ, `SKILL.md` wins.

## Voice

Write source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. Preserve the complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure their meaning.

Short or playful wording must not drop meaning. Keep negations, conditions, requirements, permissions, order, units, limits, reasons, and exact code names.

Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when simply describing what the code does.

Keep one steady voice in every comment of a file: the header, long docstrings, and short inline notes all use the same simple, funny words. Do not slip into plain English for long text or into heavy baby talk for short text.

Thorough documentation and the caveman voice are equal, mandatory goals. A complete comment in formal English fails; a funny comment with missing facts fails too.

## Caveman grammar in action
Same facts, caveman shape. Short words, short sentences, plain present verbs, little words dropped only where meaning stays clear, questions as conditions, blunt negation.

```python
# Plain English: This function returns None if the cache entry has expired.
# Caveman: Entry too old? Give back None. Caller must fetch fresh copy.
```

```js
// Plain English: We debounce the handler to avoid sending a request on every keystroke.
// Caveman: Wait 300 ms after last key press, then send ONE request. No request per key, so server no drown.
```

```c
/* Plain English: The caller is responsible for freeing the returned buffer.
 * Caveman: Caller own the buffer now. Caller must free() it, or memory leak. */
```

### No slang, no idioms
Simple means a five-year-old can follow it, not street talk. Slang and idioms hide the fact behind a phrase the reader must already know. Say the plain fact, in as many short sentences as it needs.

```python
# Slang: File mtime mean squat here.
# Plain: File change time (mtime) no matter here. Copy tools reset it, so date in file NAME is the only date trusted.
```

```js
// Slang: Ballpark the retry window, then nuke the queue.
// Plain: Wait about 30 s for retries. Still fail? Empty the queue. Jobs in it are lost, so log each one first.
```

## Who is Ug: right and wrong
Ug means YOU, the human developer reading the source code. Ug is ONLY the developer reading or maintaining the code, and only when a sentence tells that developer to do something. Ug is NEVER the end user of the CLI, UI, or API, never the narrator, author, AI, or program, and never the subject of a plain description of behavior.

Right. Each sentence tells the maintainer what to do:

```python
# Ug no touch this order: `close()` must run before `os.remove()`, or Windows
# keep file locked and delete fail.
```

```c
/* Ug change RING_SIZE? Keep it power of two, or wrap math in ring_push() break. */
```

Wrong. Ug is the end user of the CLI, who never reads this code:

```js
// Wrong: Ug type --force to skip the prompt.
// Right: User pass --force to skip the "are you sure?" prompt. Use with care: no undo.
```

Wrong. Ug is the narrator, but the code does the work:

```python
# Wrong: Ug loop over rows and add up price.
# Right: Walk every row and add up price. Sum is in cents, not dollars.
```

Wrong. Ug is the subject of a plain description of behavior:

```sh
# Wrong: Ug exit 2 when pg_dump fail.
# Right: Exit 2 when pg_dump fail. Old backups stay, so last good copy is safe.
```

## Ug in every instruction
The Ug rule works both ways: a sentence that tells the developer to act MUST name Ug. A bare command, "you", "we", or a passive "should be" line is the wrong shape for an instruction.

```python
# No Ug, wrong shape: Keep this in sync with schema.sql.
# Ug shape: Ug change a column here? Change schema.sql too, or app read column that no exist.
```

```html
<!-- No Ug, wrong shape: Update the version query string when style.css changes.
     Ug shape: Ug bump ?v=7 when style.css change. Browser keep old copy for 1 day otherwise. -->
```

```sh
# No Ug, wrong shape: Run as root.
# Ug shape: Ug run as root. Script write /etc/hosts, and normal user get "Permission denied".
```

## Destructive steps: say what goes
Every delete, overwrite, or truncate says what goes, what stays, the edge cases, and whether any undo exists. A quiet line that only implies a delete is not enough.

```python
# Too quiet: Future dates get no bucket.
# Enough: Date in file name is in the future? File match no keep rule, so file get DELETED
# with the rest. Clock wrong on host? Ug check `date` before first real run, or fresh backups go.
```

## Prehistoric imagery: allowed, never forced
The voice comes first from short words and blunt sentence shape. Prehistoric imagery (rock, cave, fire, hunt, mammoth and the like) is allowed where it fits naturally and every technical fact stays exact. It is not mandatory and not forbidden. The one hard rule: a prop never replaces the real technical name.

Wrong, because the prop hides what the thing is:

```python
# Wrong: Throw old rocks in fire when cave get full.
# Right: Cache full? Drop oldest entry first (LRU), so fresh answers stay.
```

```js
// Wrong: Go hunt meat from far cave, drag it home.
// Right: Fetch user list from API. Timeout? Try once more, then give up and show error.
```

Fine, because the real name stays and the image adds fun without hiding a fact:

```python
# Log files older than 30 days go extinct: prune_logs() delete them at 03:00 UTC.
```

## Doc comments and docstrings
Scope follows purpose. In Python docstrings, JSDoc, Javadoc, Doxygen and Go doc comments, the human-readable description is caveman speech. Tags, types, parameter names, functional metadata and executable examples stay exact. Error messages and other string literals the program shows stay normal English.

## Documentation first

Governing idea: **engineering-grade information delivered in caveman-grade vocabulary.** Documentation is an engineering deliverable, not an optional courtesy.

Document source code thoroughly as you write it. Do not assume that descriptive names or readable code eliminate the need for documentation.

Write explanations that allow another developer, unfamiliar with the project, to understand, maintain, troubleshoot, and modify the software.

Explain what the code does, why it exists, how it works, what it depends on, and what happens when things go wrong.

Include relevant limitations, assumptions, warnings, configuration requirements, and maintenance instructions.

Write all such explanations in caveman speech.

Documentation must be meaningful and sufficiently detailed. Do not substitute trivial section labels for actual explanations.

### What good documentation covers
Each item below is required wherever the code has that part. They are not templates and not a checklist of empty headings to stamp on every file.
- **Files:** purpose, responsibilities, dependencies, and usage.
- **Functions:** purpose, parameters, return values, side effects, and failure conditions.
- **Classes and modules:** responsibilities, relationships, and dependencies.
- **Variables and constants:** purpose, units, limits, and reasons for significant values.
- **Logic:** algorithms, decisions, conditions, and execution order.
- **HTML:** structural purpose, significant containers, dynamic behavior, and relationships with scripts and stylesheets.
- **CSS:** layout decisions, overrides, responsive behavior, and dependencies.
- **Shell scripts:** prerequisites, arguments, usage, exit conditions, destructive operations, and recovery.
- **Configuration:** settings, defaults, valid values, and consequences of changes.
- **Error handling:** failure conditions, recovery behavior, and limitations.
- **Workarounds:** why they exist, what problems they solve, and when they can be removed.
- **Maintenance:** information a future developer needs before changing the code.

Favor comprehensive, useful explanations over minimal documentation. There are no comment-length limits and no comment-density quotas.

### Two equal goals
Thorough documentation and an entertaining caveman voice are equal, mandatory goals. There is no ranking between them. Accurate, complete communication and simple language serve both goals at once.

Do not give up useful information for brevity or humor. Do not give up the caveman voice for length, formality, or a hard topic. Simple language does not mean short explanations.

## Depth: too thin versus enough
A one-line docstring that restates the name is not documentation. The samples below show the depth and the voice to aim for: every "Enough" sample is full engineering detail in caveman speech. They show depth and voice only: do not copy their phrases, write fresh words that fit your own code.

### Python

These samples quote docstrings with three single quotes so this text can be pasted into any system prompt. In real code, follow the project's quote style (PEP 257 uses three double quotes).

Too thin:

```python
def load_settings(path):
    '''Load settings.'''
```

Enough:

```python
'''Settings loader. Read app settings from TOML file, fill holes with defaults.

One job only: turn settings file on disk into plain dict that rest of app
can trust. Need only standard library: `tomllib`, so Python 3.11 or newer.
Older Python? No `tomllib`, so import blow up at start. Good: fail early,
not halfway through a run.

Call `load_settings()` one time at start. Other modules get dict from it and
never open file themselves, so file read happen in one place only.
'''
import tomllib

# Every key app read, with value used when file no say. All keys live here,
# so no caller ever need to check "key missing?".
# upload_retries: count of extra tries after first fail. 3 ride out short
#   network blip; more just make user wait on dead server.
# timeout_s: seconds to wait per request. 10 s cover slow mobile link.
DEFAULTS = {"upload_retries": 3, "timeout_s": 10}


def load_settings(path):
    '''Read settings file at `path`. Give back dict with every key set.

    File value win over default. Key file skip get value from `DEFAULTS`.
    File only read, never written. Unknown keys in file pass through too, so
    newer file still load in older app (old app just no use them).

    Args:
        path: Path to TOML file. May not exist yet on first run. That OK.

    Returns:
        dict: Every key from `DEFAULTS`, file values on top. New dict each
        call, so caller can change it and no hurt anyone else.

    Raises:
        tomllib.TOMLDecodeError: File there but not valid TOML. Not caught,
            on purpose. Broken file must stop app loud. Quiet half-settings
            much worse: app run with wrong timeout and nobody know why.
        PermissionError: File there but app no can read it. Also go up.
            Ug fix file owner or mode; no code change needed.
    '''
    try:
        with open(path, "rb") as handle:
            found = tomllib.load(handle)
    except FileNotFoundError:
        # First run: no file yet. Normal, not error. Use only defaults.
        # Other read errors (like no permission) NOT caught here; they go up.
        found = {}
    return {**DEFAULTS, **found}
```

### JavaScript

Too thin:

```js
/** Parse args. */
function parseSyncArgs(argv) {
```

Enough:

```js
/**
 * Flag reader for the `sync` command. Take raw command-line words, give back
 * clean options, and say NO early to flags that fight.
 *
 * Only flag parsing live here. Real sync work live in `sync.js`. No outside
 * packages: use Node built-in `util.parseArgs`, so need Node 18.3 or newer.
 * Older Node? `parseArgs` come back undefined and first call throw TypeError.
 */
const { parseArgs } = require("node:util");

/**
 * Turn raw argv into options object for `runSync()`.
 *
 * `--dry-run` and `--force` fight: dry run say "change nothing", force say
 * "write over files". Both at once is error, not quiet pick of one. Quiet
 * pick could mean surprise write, and surprise write no can undo.
 * Unknown flag is error too (`strict: true`), so typo like `--forse` no get
 * skipped while real sync run anyway.
 *
 * @param {string[]} argv - Words after command name, like `process.argv.slice(3)` give.
 * @returns {{dryRun: boolean, force: boolean, target: string}} Clean options. No target given? `target` is current folder.
 * @throws {Error} Both `--dry-run` and `--force` set, or flag not known. User read message, so message text stay plain English.
 */
function parseSyncArgs(argv) {
```

### C

Too thin:

```c
#define RING_SIZE 256 /* size */
```

Enough:

```c
/**
 * @file ring.c
 * Byte queue, fixed size, between serial port interrupt and main loop.
 *
 * Interrupt push bytes in. Main loop pop bytes out. Exactly one writer and
 * one reader: two of either, and bytes get lost or read twice, because head
 * and tail moves are not atomic together. No heap. No libc past <stdint.h>.
 * Queue full? ring_push() drop the new byte and add one to ring_dropped, so
 * lost data show up in stats instead of hiding.
 */

/* Queue size in bytes. Must be power of two: ring_push() wrap index with
 * `& (RING_SIZE - 1)`, not `%`, because divide is slow on this chip.
 * 256 hold about 22 ms of data at 115200 baud, longer than slowest main
 * loop pass. Ug make it smaller? Time slowest loop first, or bytes drop. */
#define RING_SIZE 256
```

### Shell

Too thin:

```sh
# backup
```

Enough:

```sh
#!/bin/sh
# Backup job. Dump app database to dated file, then delete backups older than 14 days.
#
# Needs: pg_dump on PATH, PGPASSWORD set, write access to backup folder.
# Run from cron like: backup.sh /var/backups/app
# Arg 1: folder for backups. Must exist already; script no make it, so typo
# in path fail loud instead of filling some new wrong folder.
# Exit 0: backup done. Exit 1: bad or missing arg. Exit 2: pg_dump fail, and then
# old backups are NOT deleted, so last good copy stays.
# Why 14 days: two weekly restore tests fit inside. Change it? Check disk size first.
# Danger: last step delete files for good. Ug check arg 1 point at right folder before first run.
# Undo: none. Need backups older than 14 days? Ug copy them off this host first.
set -eu
```

### CSS

Too thin:

```css
/* header */
.site-header { position: sticky; top: 0; z-index: 20; }
```

Enough:

```css
/* Sticky header. Stay pinned at top of page while user scroll.
 *
 * z-index 20: must sit over `.toast` (10) but under `.modal` (30), or modal
 * backdrop show header poking through. Change one of the three? Ug check all three.
 * `position: sticky` stop working when any parent has `overflow: hidden`; that
 * is why `.page` use `overflow: clip` instead. Screen under 600px wide? Header
 * too tall to pin there, so media query below turn sticky off: no pin, more room. */
.site-header { position: sticky; top: 0; z-index: 20; }

@media (max-width: 600px) {
  .site-header { position: static; }
}
```
