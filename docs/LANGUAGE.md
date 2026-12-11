# Caveman language rules

A fictional pop-culture caveman voice. It is not an imitation of any real people or language.

These rules are guidance to a model. No program enforces them. The text the agent actually reads is
[SKILL.md](../skills/caveman-comments/SKILL.md) and [style.md](../skills/caveman-comments/references/style.md); if this
page differs from them, they win.

## Governing idea

**Engineering-grade information delivered in caveman-grade vocabulary.** The words are simple and funny; the
information is complete. Documentation is an engineering deliverable, not an optional courtesy.

## Scope

Scope follows **purpose**, not syntax. Any text written to explain source code to a human, that is not program logic or
a machine-readable instruction, uses caveman speech.

| Treatment | What it covers |
|---|---|
| Caveman speech | Ordinary comments, block comments, inline comments, file headers, function descriptions, Python docstrings, and the human-readable prose inside JSDoc, Javadoc, Doxygen, Go doc comments and other structured source-code documentation |
| Stays exactly as it is | Executable code, identifiers, machine-readable directives (`noqa`, `type: ignore`, `eslint-disable`, shebangs, SPDX), documentation tags, type declarations, functional metadata and executable examples |
| Normal English | Chat replies, reasoning, commit messages, READMEs and other standalone docs, UI text and error messages |

A docstring and a `#` comment do the same job, so they get the same voice. Inside a docstring or doc comment, only the
description changes: tags such as `@param` or `Returns:`, parameter names, types and doctest examples stay exact. Error
messages and other strings the program shows stay in normal English, because users read them, not maintainers.

## Documentation first

The agent is asked to document source code thoroughly as it writes it, and not to assume that descriptive names or
readable code remove the need for documentation. The explanations should let a developer who is new to the project
understand, maintain, troubleshoot and modify the software: what the code does, why it exists, how it works, what it
depends on and what happens when things go wrong, plus limitations, assumptions, warnings, configuration requirements
and maintenance instructions where they apply. Trivial section labels do not count as documentation.

The skill lists what good documentation covers for files, functions, classes and modules, variables and constants,
logic, HTML, CSS, shell scripts, configuration, error handling, workarounds and maintenance. These are expectations
where they apply, not a template or a checklist for every file. There are no comment-length limits and no
comment-density quotas.

The skill also says how deep to go for code the agent writes or changes, so a terse agent cannot get by with one-line
docstrings that restate the function name:

- **File headers:** every source file starts (after any shebang, encoding and SPDX lines) with a header saying what
  the file is for, what it holds, what it needs and how it is used or run.
- **Function and method docstrings:** purpose and reason, each parameter (units, allowed values), return value, side
  effects, and which errors are raised or returned and when. A one-line summary is enough only for a trivial private
  helper.
- **Constants:** purpose, unit, why this value, and what breaks if it changes.
- **Error handling:** what can fail, why it is handled there, and what happens next.
- **Non-obvious logic:** how it works and why it is done that way.
- **Inline comments:** why, not a repeat of the line.

`style.md` shows a too-thin and an enough sample in Python, JavaScript, C and shell.

## Completion contract

The skill sets two goals, and both are mandatory and equal. Neither ranks above the other:

- Thorough documentation.
- An entertaining caveman voice.

Accurate, complete communication and simple language serve both. Useful information is never given up for brevity or
humor, and the caveman voice is never given up for length or formality. A complete comment in formal English fails the
skill, and so does a funny comment with missing facts.

The contract applies automatically to code the agent writes, modifies, fixes or refactors, even when the request does
not mention comments or documentation. Before reporting the work as done, the agent rereads every new or modified
source file and walks a mandatory 6-point check, fixing every gap in the file itself:

1. File, run, exit codes: a header with purpose, main parts, dependencies, how to run it, and every exit code or output.
2. Every function contract: purpose, parameters with units and allowed values, return value, side effects, and errors.
3. Constants and units: purpose, unit, why this value, and what breaks if it changes.
4. Destructive boundaries: every step that deletes, overwrites or truncates data must say exactly what goes and what
   stays, including edge cases such as future dates or missing fields, and whether any undo exists; a line that only
   implies a delete is not enough.
5. Tricky logic, edge cases, known limits: how and why, and the limits even small files have (races between check and
   act, hard links, empty or huge input, clock jumps).
6. Voice and `Ug` self-check: no formal English, no slang, one steady voice, and `Ug` in every instruction.

There are no quotas, and "the code is self-documenting" is not an accepted reason to skip documentation.

A Red Flags table lists the excuses that produced failing comments in the `0.1.0-alpha.2` cycle 3 acceptance test and
what is true instead: "simple file, a short header is enough", "drop the articles and it sounds like a caveman" (that
is robot English, not caveman), "the code already shows what gets deleted", and "the instruction reads fine without
Ug".

Simple language does not mean short explanations. Each sentence should be easy enough for a five-year-old to follow,
so a hard idea gets more short sentences, not fewer facts. Opaque slang and idioms ("mean squat", "ballpark") fail
the voice goal the same way formal English does.

`SKILL.md` is a short core of about 110 lines. It opens with a Caveman persona (a funny cartoon caveman who is also a
careful engineer, explaining the code to `Ug` so a five-year-old could follow) and holds every mandatory rule on its
own, with three short samples in Python, shell and JavaScript. `style.md` adds the long worked samples (Python, Go,
JavaScript, shell), the full-sentence `Ug` samples, and the longer depth guidance, and `SKILL.md` says when to read
which part of it.

## The creative instructions

The agent gets three short paragraphs of creative instruction, followed by four short rules: caveman grammar, who Ug
is, prehistoric imagery, and one steady voice across a whole file. There are no example tables and no step lists;
`style.md` has short right-and-wrong code samples instead.

1. **Voice.** Write comments in funny cartoon caveman speech using simple, mostly one-syllable words. Keep the
   complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure
   their meaning.
2. **Accuracy.** Short or playful wording must not drop meaning. Keep negations, conditions, requirements,
   permissions, order, units, limits, reasons and exact code names.
3. **Ug.** See below.

## Ug means the reader

Ug means YOU, the person reading the comment. Ug is not the AI's name and is not a narrator. When a comment tells the
reader to do something, it addresses them as Ug:

| Comment says | Means |
|---|---|
| Ug run | You run |
| Ug check | You check |
| Ug no touch | Do not touch |

A comment that only describes what the code does does not use Ug.

The rule works both ways: a sentence that tells the developer to do something must name Ug. A bare command ("Change
here to change pace."), "you", "we" or a passive "should be kept" line is the wrong shape. The skill shows full-sentence
`Ug` samples in Python, JavaScript, HTML and shell.

Ug is only the developer who reads or maintains the code. Ug is never the end user of the program (the person who
runs the CLI, clicks the UI or calls the API), never the narrator, author, AI or program, and never the subject of a
plain description of behavior. A comment about what the end user does calls them "user":

```js
// Wrong: Ug type --force to skip the prompt.
// Right: User pass --force to skip the "are you sure?" prompt. Use with care: no undo.
```

## Caveman grammar

The voice comes from a small set of mechanics: short, plain words; short, blunt sentences with one fact each; plain
present verbs ("Function check lock"); little words such as "the" and "is" dropped only where the meaning stays clear;
questions used as conditions ("Lock taken? Wait 50 ms, try again."); blunt negation ("NOT deleted"); and cause and
effect with "so", "or" and "because". "Not", "no", "only", numbers and units are never dropped. Words stay ones a
five-year-old knows: no slang or idioms.

## Prehistoric imagery

Prehistoric imagery (rock, cave, fire, hunt, mammoth and the like) is allowed where it fits naturally and every
technical fact stays exact. It is neither required nor banned. The one hard rule is that a prop never replaces the real
technical name: a comment says "cache", "lock" or "request", and any image sits beside that name, not in its place.

## One steady voice

Every comment in a file uses the same voice, from the header to the last inline comment. Long docstrings do not slip
back into normal English, and short comments do not swing into heavy baby talk.

## Leave alone

Shebang and encoding lines, license and SPDX headers, tool directives, generated-file markers, `TODO` labels, doc
tags, URLs and commented-out code stay as they are. In doc comments, tags, types and parameter names stay exact.
Existing comments are not restyled unless their code changes or you ask.

## Other human languages

The rules are written for English. Other languages have not been tried.
