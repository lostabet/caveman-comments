# Development history

**You do not need this page to use Caveman Comments.** Start with the [README](README.md). This page is for readers who
want to know why the project is so small, and what the larger version before it was.

It is reconstructed from the git history, documents and change records of this repository, in early December 2026.
Everything under "version 1" describes code that is **not** part of `0.1.0-alpha.1`.

## The goal

Install once, code as you normally do, and get caveman comments. Chat, code and everything else stay in normal English.

## Version 1: an engine

The first version is preserved on the `archive/engine-v1` branch. It treated the goal as a problem of safely rewriting
source files and proving that every word obeyed a rule. It contained:

- **Lexers** that located comments in JavaScript, TypeScript, CSS, Python, shell, YAML, TOML, PowerShell, Lua, SQL and
  HTML, and skipped a whole file when unsure.
- **A syllable checker** backed by a bundled copy of the CMU Pronouncing Dictionary and a list of technical terms.
- **Variants**, six in all: two word modes ("practical" and "strict") combined with three ways of treating existing comments
  (leave them, convert them, or convert them and preserve the originals).
- **Hooks** for several coding agents that handed the agent the rules and checked new or changed comments. Some hosts
  could only be given the rules.
- **A safe editing layer:** rules for comments that must never change, checks that code stayed the same, file boundary
  checks, and records for restoring original comments.
- A command line tool, an installer, a website and a large test suite.

The skill's scripts came to roughly 6,000 lines of Python, beside a dictionary of about 135,000 lines. The release that
replaced it is two short text files and an installer.

## Where the requirements were misunderstood

Version 1 was carefully built, but it answered a different question from the one the goal asks.

| The goal | What version 1 did |
|---|---|
| Install once and it works | A user-wide install stayed off until you asked for it or opted a project in |
| A funny caveman voice | A syllable count that a program could pass or fail, with a table of word swaps |
| Comments written while you work | A tool for scanning and rewriting comments that were already there |
| No decisions to make | Two word modes, three behaviours for old comments and a separate hook strictness setting |
| A skill for any agent | Per-host hook adapters, each with its own payload format and limits |

The central mistake was to turn a **style** into a **specification**. Counting syllables is easy to automate, so it
became the product. Whether a comment sounded like a caveman, or was even true, was never something the checker could
judge; version 1's own documents said so.

## What testing revealed

**The engine's hard part was far from the goal.** Rewriting comments safely requires knowing for certain what is a
comment. Shell was the clearest case: one round of fixes after another closed ways in which code or string text could be
read as a comment. One serious defect: in a script starting with a byte order mark, `bash` runs line 1 as a command, so
a rewritten first-line "comment" was executed and could, for example, empty a file. Scripts that read their own
comments were another hazard. The final answer was to refuse more files, and the documents still listed cases that were
not caught.

**The safety net did not cover the normal path.** The integrity checks applied to the engine's own apply and restore
commands. An agent writing a new comment with its own editor, which is what happens during ordinary development, was
outside them. Hooks could report words afterwards but did not undo an edit.

**Live trials were narrow, and models differ.** In short live sessions on Linux on 2026-12-08, with Claude Code, Codex CLI and
Antigravity CLI, the version 1 hooks fired and their messages reached the agent, and chat replies, docstrings, error
messages and existing comments stayed in normal English. Those were a few small tasks per agent; they show the wiring
worked, not that a model always follows the style. In the same round, a local `qwen2.5-coder:7b` model ignored the
system prompt altogether.

**Tests prove what they test.** The suite was large and found real bugs, including a crash on an unusual file path. It
could show that the machinery behaved as designed. It could not show that the design was the one wanted.

## What the reference comparison showed

A short experimental skill, a plain set of instructions with a few examples, served as the reference and became the
basis of the current one. Read side by side with version 1's instructions:

- It asks the agent to **grasp the whole point first** and not to swap words one by one.
- It asks for **mostly** one-syllable words, not only those, and for a spark of humor.
- It teaches by **examples** of whole comments instead of word tables and per-mode rule files.
- It needs no command to run, no configuration to read and no variant to choose.

Compare the voices. Version 1 offered ``set `retries` to 0, then loop.`` The reference opens a file header with
`Big words for boss:` and then says what the file is for. The first is a shortened sentence; the second is the thing
the project set out to make.

This was a comparison of instructions and examples. No measured comparison of model output between the two is recorded
in this repository.

## Why the minimal skill became the product

- It matches the goal directly: the model that writes the code also writes the comment.
- It is portable. Plain text with no vendor features works wherever an agent can read instructions.
- Anyone can read all of it in a few minutes and see what their agent is being told.
- There is far less to break, and no tool that rewrites your files.
- The installer kept the careful part worth keeping: plan before writing, never overwrite your hand edits, and
  uninstall cleanly.

## What was given up

This was a trade, not a free win. The current release has:

- no check that a comment follows the style, and no check that it is true;
- no proof that an edit left the code unchanged, so review your diffs;
- no tool to convert existing comments and restore them later;
- one short live test, with Claude Code at project scope, for `0.1.0-alpha.1` (see [compatibility](docs/COMPATIBILITY.md)).

## Lessons

1. Restate the goal as what the user does and sees, and test the design against that sentence first.
2. Automate a rule only if the rule is what the user wants, not merely because it can be checked.
3. Try the smallest thing that could work before building around it.
4. A safety claim should name the path it covers, and the path people use most matters most.
5. Keep the old work. The archive branch records what was learned, including the shell and file-safety details, for
   anyone who builds a rewriting tool later.

## Further reading

- The current design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Records of the change: [skill](changes/skill-minimal.md), [installer](changes/installer-simple.md),
  [documents](changes/docs-alpha.md)
- To browse version 1 in a clone that has the branch: `git log archive/engine-v1`
