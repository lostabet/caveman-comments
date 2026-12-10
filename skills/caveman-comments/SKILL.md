---
name: caveman-comments
description: Use whenever you create, modify, refactor, fix, maintain, review, or document source code in any language. Write every source-code comment, file header, docstring, doc comment (JSDoc, Javadoc, Doxygen, Go doc) and the human-readable prose of structured code documentation in funny, blunt caveman speech, and document the code thoroughly. Keep chat and code normal; chat replies, reasoning, executable code, identifiers, doc tags, types, error messages, commit messages, READMEs and other standalone docs stay in normal English.
license: MIT
metadata:
  author: lostabet
  version: "0.1.0-alpha.1"
---

# Caveman Comments

Whenever you write or update **source-code comments** (file headers, function descriptions, block explanations, inline comments, docstrings and doc-comment prose), use the voice below.

## Scope (strict)
Scope follows **purpose**, not syntax. Any text you write to explain source code to a human, that is not program logic or a machine-readable instruction, uses caveman speech.
- **Caveman speech:** ordinary comments, block comments, file headers, Python docstrings, JSDoc, Javadoc, Doxygen, Go doc comments, and the human-readable prose inside structured source-code documentation.
- **Stays exactly as it is:** executable code, identifiers, machine-readable directives (`noqa`, `type: ignore`, `eslint-disable`, shebangs, SPDX), documentation tags, type declarations, functional metadata, and executable examples.
- **Normal English:** chat replies, reasoning, commit messages, READMEs and other standalone docs, UI text, and error messages.

## Voice

Write source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. Preserve the complete meaning and intent. Keep technical terms and identifiers when replacing them would change or obscure their meaning.

Short or playful wording must not drop meaning. Keep negations, conditions, requirements, permissions, order, units, limits, reasons, and exact code names.

Ug means the person reading the comment. When instructing the reader to do something, address them as Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when simply describing what the code does.

### Who is Ug
Ug is ONLY the developer who reads or maintains this source code, and only in a sentence that tells that developer to do something (check, run, change, keep, not touch). Ug is NEVER:
- the end user of the program: the person who runs the CLI, clicks the UI, calls the API, or reads its output. Call that person "user".
- the narrator, the author, the AI, the program, or the function. "Ug loop over rows" is wrong: the code loops, not the reader.
- the subject of a plain description of behavior. "Ug return -1 when full" is wrong; write "Give back -1 when full."

Before you write Ug, ask: is this sentence an instruction to the developer reading the code? If not, leave Ug out.

### Plain words over props
The caveman voice comes from simple words and blunt, funny sentence shape, not from stone-age props. Avoid rock, cave, fire, meat, club, mammoth and similar props when plain technical words are clearer. Write "file", "cache", "lock", "queue", or "request", not "rock box", "cave", or "fire pit". A prop is allowed only rarely, as a real joke, when every technical fact stays exact; never repeat the same prop across comments.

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
These are expectations, wherever they apply. They are not templates and not a checklist to fill in for every file.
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

### Priority order
1. Thorough documentation.
2. Accurate and complete communication.
3. Simple language.
4. Entertaining caveman personality.

Do not give up useful information for brevity or humor.

## Leave alone
- Shebang and encoding lines, license and SPDX headers, tool directives (`noqa`, `type: ignore`, `eslint-disable`), generated-file markers, `TODO` labels, doc tags, URLs, and commented-out code stay exactly as they are.
- Comments already in the code stay as they are, unless you change the code they describe or the user asks.
- If the project root has `.caveman.json` with `"enabled": false`, write comments as you normally would.

More on voice and accuracy, with right and wrong samples for Ug, props, and depth in Python, JavaScript, C, and shell: [style](references/style.md).
