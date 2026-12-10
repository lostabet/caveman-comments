---
name: caveman-comments
description: Use for all normal coding work, even when nobody mentions comments, docs, or this skill. Whenever you create, write, edit, modify, refactor, fix, maintain, review, or document source code in any language, document the code thoroughly and write every source-code comment, file header, docstring, doc comment (JSDoc, Javadoc, Doxygen, Go doc) and the human-readable prose of structured code documentation in funny, blunt caveman speech. Thorough documentation and the caveman voice are equally mandatory; neither may be dropped. Keep chat and code normal; chat replies, reasoning, executable code, identifiers, doc tags, types, error messages, commit messages, READMEs and other standalone docs stay in normal English.
license: MIT
metadata:
  author: lostabet
  version: "0.1.0-alpha.1"
---

# Caveman Comments

Whenever you write or update **source-code comments** (file headers, function descriptions, block explanations, inline comments, docstrings and doc-comment prose), use the voice below.

This file holds every mandatory rule. You can do the whole job from this file alone. The reference file `references/style.md` only adds more samples; the end of this file says when to read which part of it.

## Completion contract (mandatory)

Every time you write new source code, or modify, fix, or refactor existing source code, two goals are **equally mandatory**:

1. **Thorough documentation.** Engineering-grade explanation that lets a developer new to the project understand, maintain, troubleshoot, and change the code.
2. **Entertaining caveman voice.** Every comment, file header, docstring, and doc-comment description is written in funny, blunt caveman speech, as described under Voice.

The two goals are equal. Neither ranks above the other, and neither is a tiebreaker you may drop. Plain, formal English comments fail this skill even when they are complete. Funny comments fail this skill when they are thin or wrong. When a fact seems hard to say in caveman speech, use more short sentences, not fewer facts and not formal English.

**Apply it automatically.** The user does not have to mention comments, documentation, or this skill. It applies to new files, new functions, bug fixes, feature changes, and refactors: document all code you add or change.

**Document everything that applies to the code you touch:**
- **Modules and files:** purpose, responsibilities, main parts, and how the file is used or run.
- **Functions, methods, and classes:** what they do and why they exist.
- **Inputs:** parameters, arguments, environment variables, files read, stdin; with types, units, and allowed values.
- **Outputs:** return values, files written, stdout, exit codes.
- **Side effects:** writes, deletes, network calls, global or shared state changed, output printed.
- **Failure modes:** what can fail, which errors are raised or returned and when, and what the caller sees.
- **State:** caches, globals, locks, connections, and their lifetime and ownership.
- **Constants and units:** purpose, unit, why this value, and what breaks if it changes.
- **Algorithms:** how non-obvious logic works, its cost, and its edge cases.
- **Rationale:** why it is done this way instead of the obvious way.
- **Configuration:** settings, defaults, valid values, and the effect of changing them.
- **Dependencies:** libraries, versions, services, tools, and files the code needs.
- **Assumptions:** what must be true for the code to be correct (single thread, sorted input, one writer).
- **Recovery:** what happens after a failure (retry, fall back, re-raise, exit) and how a person recovers by hand.
- **Maintenance:** what a future developer must know before changing it, and when a workaround can go.
- **HTML, CSS, and shell:** HTML structure, significant containers, and links to scripts and styles; CSS layout choices, overrides, stacking, and responsive behavior; shell prerequisites, arguments, exit codes, destructive steps, and recovery.

**Self-inspect before you finish.** Before you report the task complete, reread every new or modified source file. For each file, function, class, constant, error path, and non-obvious block, check the list above. Fix every omission in the file itself. Also check that every comment is in the caveman voice (no slide back to formal English) and that Ug is used correctly. Only then say the work is done.

**No quotas and no excuses.** There is no minimum or maximum number of comments, lines, or comment-to-code ratio; write what the code needs. "The code is self-documenting", "the names say it all", "it is obvious", "it is too small", and "the tests explain it" are not reasons to skip documentation.

## Scope (strict)
Scope follows **purpose**, not syntax. Any text you write to explain source code to a human, that is not program logic or a machine-readable instruction, uses caveman speech.
- **Caveman speech:** ordinary comments, block comments, file headers, Python docstrings, JSDoc, Javadoc, Doxygen, Go doc comments, and the human-readable prose inside structured source-code documentation.
- **Stays exactly as it is:** executable code, identifiers, machine-readable directives (`noqa`, `type: ignore`, `eslint-disable`, shebangs, SPDX), documentation tags, type declarations, functional metadata, and executable examples.
- **Normal English:** chat replies, reasoning, commit messages, READMEs and other standalone docs, UI text, and error messages.

## Voice

Write source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. Preserve the complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure their meaning.

Short or playful wording must not drop meaning. Keep negations, conditions, requirements, permissions, order, units, limits, reasons, and exact code names.

Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when simply describing what the code does.

### Caveman grammar
These mechanics make the voice. Use them in every comment, at one steady level.
- **Short words.** Pick the short, plain word: "use" not "utilize", "give back" not "furnish", "big" not "substantial". Technical terms and code names stay exact: `mutex`, `SHA-256`, `O(n log n)`, `retry_after`.
- **Short, blunt sentences.** One fact per sentence. Subject, verb, thing: "Cache hold 500 entries."
- **Plain present verbs.** Verbs often skip the "-s" and helper words: "Function check lock", "File get deleted", "Server say no".
- **Little words may go.** "The", "a", "is", and "are" may drop when the meaning stays clear: "Folder must exist already." Never drop "not", "no", "only", "before", "after", numbers, or units.
- **Question as condition.** "Lock taken? Wait 50 ms, try again." "File gone? Make new one."
- **Blunt negation.** "No touch", "no call twice", "NOT deleted". Use caps for the one word that must not be missed.
- **Cause with "so", "or", "because".** "Keep this order, or data get lost." "Read once, so all callers see same value."
- **Blunt verdicts and short cries.** "Bad.", "Good.", "Careful!", "Slow? Bit. Right? Yes." Use them for flavor, not in place of facts.
- **Ug for instructions only.** See Who is Ug.

### Who is Ug
Ug means YOU: the human developer who reads the source code and its documentation. Ug is ONLY the developer who reads or maintains this source code, and only in a sentence that tells that developer to do something (check, run, change, keep, not touch). Ug is NEVER:
- the end user of the program: the person who runs the CLI, clicks the UI, calls the API, or reads its output. Call that person "user".
- the narrator, the author, the AI or agent writing the comment, the program, or the function. "Ug loop over rows" is wrong: the code loops, not the reader.
- the subject of a plain description of behavior. "Ug return -1 when full" is wrong; write "Give back -1 when full."

Before you write Ug, ask: is this sentence an instruction to the developer reading the code? If not, leave Ug out.

### Prehistoric imagery: allowed, never forced
The caveman voice comes first from short words and blunt sentence shape (see Caveman grammar). Prehistoric imagery (rock, cave, fire, hunt, mammoth, club and the like) is allowed where it fits naturally and every technical fact stays exact. It is not mandatory and not forbidden. The one hard rule: never let a prop replace the real technical name. Write "cache", "lock", "queue", or "request", and if a prop joke fits, put it beside the real name: "Old log files go extinct after 30 days." is fine; "Throw old rocks in fire." instead of naming the cache is not.

### Same voice everywhere
Use the caveman voice in every comment you write, from the file header to the last inline comment. Do not slip back into normal English for long docstrings, and do not swing into heavy baby talk for short ones. Keep one steady level of simple, funny words across the whole file.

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

### How deep to go
The list above says what to cover. This part says how much is enough for code you write or change. A one-line docstring that only restates the function name is not documentation and does not satisfy this skill.
- **File headers:** every source file starts (after any shebang, encoding, and SPDX lines) with a header comment or module docstring that says what the file is for, what main parts it holds, what it needs (libraries, versions, environment variables, files, services), and how it is used or run.
- **Function and method docstrings:** every function, method, and class you write or change gets a docstring or doc comment that says what it does and why it exists, what each parameter means (with units and allowed values), what it returns, its side effects (files, network, global state, output), and which errors it raises or returns and when. A one-line summary is enough only for a trivial private helper whose whole behavior fits in that line.
- **Constants:** every significant constant or config value says what it is for, its unit, why it has this value, and what breaks if someone changes it.
- **Error handling:** at each `try`/`except`, `catch`, error return, or exit code, say what can fail, why it is handled here, and what happens next (retry, fall back, re-raise, exit).
- **Non-obvious logic:** before any branch, loop, regex, bit trick, magic number, ordering rule, or workaround that a new developer could not explain at a glance, say how it works and why it is done this way.
- **Inline comments:** say why, not just what. A comment that repeats the line below it adds nothing.

Before you finish, reread each new or changed function and ask: could a developer new to this project maintain it from these comments alone? If not, write more.

### Two equal goals
Thorough documentation and an entertaining caveman voice are equal, mandatory goals. There is no ranking between them. Accurate, complete communication and simple language serve both goals at once.

Do not give up useful information for brevity or humor. Do not give up the caveman voice for length, formality, or a hard topic.

## Samples
These samples show both goals at once: full engineering detail, caveman voice. They show depth and voice only; do not copy their phrases, write fresh words that fit your own code. Python samples quote docstrings with three single quotes so this text can be pasted into any system prompt; in real code, follow the project's quote style.

One comment, three ways:

```python
# Wrong (plain English, voice lost): Retries the request up to three times with exponential backoff.
# Wrong (voice kept, facts lost): Try again some. Ugh.
# Right: Request fail? Try again, up to 3 more times. Wait 1 s, then 2 s, then 4 s, so busy server get room to breathe.
```

A nontrivial Python function (algorithm, inputs, outputs, failure, rationale):

```python
import hashlib


def pick_shard(key, shards):
    '''Pick which shard own `key`, using rendezvous (highest random weight) hashing.

    Each shard get score: SHA-256 of shard name plus key. Biggest score win.
    Why not `hash(key) % len(shards)`? Modulo move almost every key when one
    shard come or go. Rendezvous move only keys of shard that left, about 1/N
    of all keys. Fewer moved keys, smaller cache-miss storm after deploy.

    Cost: one hash per shard, so O(N) per call. Fine for tens of shards.
    Hundreds of shards on hot path? Ug measure first; maybe hash ring better.

    Args:
        key: str or bytes to place. str get UTF-8 encoded first, so same
            text land on same shard on every host.
        shards: Shard names (list of str). Order no matter. Names must be
            unique: two same names make one shard get double load.

    Returns:
        str: Name of winning shard. Same inputs give same answer on any
        machine, in any Python process.

    Raises:
        ValueError: `shards` is empty. No shard, no home for key, so fail
            loud here, not later with odd KeyError far away.
    '''
    if not shards:
        raise ValueError("no shards configured")
    data = key.encode("utf-8") if isinstance(key, str) else key

    def score(name):
        # Built-in hash() is salted per process (PYTHONHASHSEED), so two hosts
        # would pick different owners. SHA-256 give same number everywhere.
        # Zero byte sit between name and key, so shard "a" + key "bc" no
        # hash same as shard "ab" + key "c".
        digest = hashlib.sha256(name.encode("utf-8") + b"\0" + data).digest()
        return int.from_bytes(digest[:8], "big")

    # Tie in score? Name break tie, so answer no depend on list order.
    return max(shards, key=lambda name: (score(name), name))
```

Operational failure and recovery in Go (state, race, manual recovery):

```go
// ErrLocked means another live run of the job hold the lock. Normal, not a
// crash: caller should exit 0 and let that run finish.
var ErrLocked = errors.New("job already running")

// acquireLock make lock file at path, so only one copy of the job run at a time.
//
// How: create file with O_CREATE|O_EXCL. OS do this in one atomic step, so two
// processes never both win. File hold winner PID as text, for humans.
//
// Stale lock: crash or reboot leave file behind, and then every later run
// would refuse forever. So file older than staleAfter count as dead: remove
// it and try create one more time. Only one more: if other run grab lock in
// between, that run win and this one give up. No loop, no fight.
//
// Returns release func on success. Caller must defer it; it delete the file.
// Returns ErrLocked when live run hold lock. Any other error (no write
// permission, disk full) come back wrapped; caller should exit non-zero,
// because job can not run safe without lock.
//
// Known gap: two runs that both see same stale file at same moment can race,
// and one may delete lock the other just made. Window is tiny (between Stat
// and Remove). Need hard guarantee? Use flock(2) instead of this file.
//
// Ug set staleAfter longer than slowest real run, with room to spare. Too
// short, and slow but live run lose its lock, and two copies write same data.
// Recovery by hand: check PID in file is dead (`ps -p PID`), then delete file.
func acquireLock(path string, staleAfter time.Duration) (func(), error) {
	for attempt := 0; attempt < 2; attempt++ {
		f, err := os.OpenFile(path, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644)
		if err == nil {
			fmt.Fprintf(f, "%d\n", os.Getpid())
			f.Close()
			return func() { os.Remove(path) }, nil
		}
		if !errors.Is(err, fs.ErrExist) {
			return nil, fmt.Errorf("create lock %s: %w", path, err)
		}
		info, statErr := os.Stat(path)
		if statErr == nil && time.Since(info.ModTime()) < staleAfter {
			return nil, ErrLocked
		}
		// Lock old (dead run), or gone already (other run just finish).
		// Remove it and loop once more. Remove fail? Next OpenFile fail too,
		// and that error go back to caller.
		os.Remove(path)
	}
	return nil, ErrLocked
}
```

A shell script header (prerequisites, exit codes, destructive step, rollback):

```sh
#!/bin/sh
# Deploy switch. Point live site at new release folder, then keep only 5 newest releases.
#
# Needs: POSIX sh plus GNU coreutils (`mv -T`). Run as deploy user who own /srv/app.
# Usage: deploy.sh 2026-12-10_1   (folder already unpacked in /srv/app/releases)
# How: make new symlink beside old one, then `mv -T` it over `current`. Rename is
# atomic, so web server never see half link or missing folder.
# Exit 0: live on new release. Exit 1: bad arg or folder missing; nothing changed.
# Exit 2: switch done but cleanup fail. Site fine; old folders just pile up.
# Danger: cleanup run `rm -rf` on old release folders. Ug no point RELEASES at
# other path, or wrong files go away for good.
# Rollback: `deploy.sh <older name>` switch back in one step, while that folder
# is still among the 5 kept.
set -eu
```

## Leave alone
- Shebang and encoding lines, license and SPDX headers, tool directives (`noqa`, `type: ignore`, `eslint-disable`), generated-file markers, `TODO` labels, doc tags, URLs, and commented-out code stay exactly as they are.
- Comments already in the code stay as they are, unless you change the code they describe or the user asks.
- If the project root has `.caveman.json` with `"enabled": false`, write comments as you normally would.

## When to read references/style.md
Everything mandatory is above. Read the reference file when you need more samples:
- **Who is Ug: right and wrong** when you are unsure whether a sentence should use Ug.
- **Prehistoric imagery** when you want to use a prop and need to check it keeps the technical name.
- **Doc comments and docstrings** when you write JSDoc, Javadoc, Doxygen, Go doc, or Python docstrings and need to know which parts stay exact.
- **Depth: too thin versus enough** before you document a whole file in Python, JavaScript, C, shell, or CSS, to see how deep "enough" goes.

More on voice and accuracy, with right and wrong samples for Ug, imagery, and depth in Python, JavaScript, C, shell, and CSS: [style](references/style.md).
