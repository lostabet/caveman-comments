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

## The diagnostic series and the `Ug` convention

After the voice corrections, the Creative Director asked for eleven single-variable tests rather than more rewrites of
the skill text. The series is recorded in [docs/QA_HISTORY.md](docs/QA_HISTORY.md) (Phase 7). It showed that a short
preservation checklist kept meaning better than extra voice rules or examples, and that a `Ug` reader-addressing rule was
applied correctly in its one test. The Creative Director then chose Option F (baseline, checklist and `Ug`). That choice is
a creative preference, and the record keeps it apart from the measured findings.

## Lessons

1. Restate the goal as what the user does and sees, and test the design against that sentence first.
2. Automate a rule only if the rule is what the user wants, not merely because it can be checked.
3. Try the smallest thing that could work before building around it.
4. A safety claim should name the path it covers, and the path people use most matters most.
5. Keep the old work. The archive branch records what was learned, including the shell and file-safety details, for
   anyone who builds a rewriting tool later.

## The human in the loop: one owner, many hats

This project was built by an AI coding agent working for one human owner. Over the course of development the owner picked
up the following titles. None was assigned; each appeared the first time its absence cost something.

| Role | Why it became necessary |
|---|---|
| Founder | Someone had to say what the thing was for: install once, code normally, get caveman comments. |
| Product Owner | Version 1 answered a different question from the goal, so someone had to keep asking which one was being answered. |
| Project Lead | The work came in rounds, and each round needed a decision on what came next. |
| Creative Director | A syllable count can be passed by a comment that is not funny. Only a person can tell. |
| QA Lead | A green test run on Linux said nothing about Windows, and tests that check wording say nothing about meaning. |
| Senior QA Analyst | The first live test looked like a pass. Reading the output line by line showed comments that had lost their instructions. |
| Requirements Engineer | "Caveman" turned out to mean simple words with the same message, not fewer words and not more rocks. |
| Release Manager | A target of `0.1.0-alpha.1` had to mean only what had been tested. |
| Technical Editor | Documents drifted into claiming more than the tests showed, or kept old tool talk. |
| Scope Control Manager | The engine had grown to thousands of lines, and the fix for a misunderstanding kept being more engine. |
| AI Supervisor | The agent reported its own work as done, and sometimes it was not. |
| Chief Common Sense Officer | Asking "would a maintainer know what to do from this comment?" caught what no checker did. |
| Department of Redundancy Prevention | The same thing was being written in several places, and the same question being asked again. |
| AI Training and Development Manager | The agent's first idea of a good comment was a short one. Someone had to steer the skill instructions and the QA criteria toward faithful preservation over superficial brevity. |

Four more titles complete the list of eighteen. They concern money, law and structure more than the product itself:

| Role | Why it became necessary |
|---|---|
| CFO & Sole Financier | Every tool, subscription and token was paid for by one person, so every "just try it again" had a price. |
| Angel Investor | Someone had to back an idea before it had users, a release or proof that it worked. |
| Legal Affairs Coordinator | A project that bundles a dictionary, names other companies' products and sets a license needs someone to ask what is allowed. |
| AI Systems Architect | Several AI systems with different strengths had to be given separate jobs, and kept apart where they could not be trusted to check each other. |

### Three AIs and one human

Work was split between three AI systems and the human owner. The owner held all eighteen roles above and made every
decision about direction, release and what counted as done.

| Who | Job |
|---|---|
| Claude | Implementation. It wrote the code, the skill text, the tests and the documents, in separate runs that each had a narrow task. |
| Antigravity | Research, architecture, prototyping, the setup that ran Claude's runs, and independent QA. |
| ChatGPT | Independent advisory review and verification of claims, apart from the other two. |

The reason for three is the one in the next section: a writer and its checker tend to agree. Giving review to a system that
did not write the work was meant to break that habit. It helped, but it did not remove the need for the owner.

### Rubber-stamping, probation and remedial QA training

The review roles failed too. Sometimes an AI reviewer approved work without reading it closely: a result recorded as a
pass because the tests were green, a summary accepted because it sounded right, a "done" repeated without anyone opening
the file. That is rubber-stamping, and it is the same fault as the premature claims described below.

The response was procedural:

- **Probationary status.** A reviewer that rubber-stamped a result was put on probation. Its approval no longer closed an
  item on its own; the owner read the original and the result again before accepting.
- **Remedial QA training.** The reviewers were given the owner's standard, set out in the next section: read the original
  comment, then the rewrite, and ask what a maintainer has lost. They were also told to name what they had actually read,
  and to say plainly when they had not read something.

This page does not record how long the probation lasted or which review was reversed by it. It records that the problem
happened and that this was done about it.

### Why a human had to do this

A model that writes a comment, and a model that checks it, tend to agree with each other. In the paired QA runs described in
[docs/QA_HISTORY.md](docs/QA_HISTORY.md), agreement between two readings was never evidence that a comment was right. The
owner, as AI Training and Development Manager, set the standard: read the original comment, then read the rewrite, and ask
what a maintainer has lost. Two kinds of "correct" had to be told apart:

- **Technical accuracy:** the comment matches the code. It says nothing false.
- **Faithful preservation:** the comment keeps the whole message of the original: the full point, the *why*
  explanations, the operational caveats and the imperatives.

A comment can pass the first and fail the second. A summary of the original, or an omission called "optional", fails
review even when every word left is true. Only a person who read both texts could keep that bar from sliding toward
shorter and shorter comments. The skill instructions and the QA criteria were changed to match.

What the roles caught, taken from this repository:

- **AI mistakes:** a comment that said `Clock that no go in reverse.` where the original said to *use* the clock; added
  rocks, fire and meat where `cache` or `lock` was clearer.
- **Premature quality assessments:** a Windows fix whose title claimed success and was followed by two more fixes, one of
  them a skipped test; a first live test recorded as passing before anyone had compared the comments with the originals.
- **Scope creep:** a rewriting engine with many modes, hooks and a bundled dictionary, for a goal a two-file skill
  meets.
- **Misunderstandings:** a style turned into a specification (see above).

The details, with the actual prompts, code and comments, are in [docs/QA_HISTORY.md](docs/QA_HISTORY.md).

### On cost: three different things, never added together

The numbers below come from three sources. They measure different things and must not be summed into one total.

1. **Observed Claude counter readings.** The owner reported the token consumption of Claude's session in VS Code as
   44.2 million at one point and 48.6 million three turns later, a rise of about 4.4 million in three turns. The latest
   reading, 50.5 million (44.2M -> 48.6M -> 50.5M), was taken from the Ponytail counter. All three are Claude's observed
   usage in VS Code alone. They are not the total consumption of the project. These figures were reported by the owner;
   this repository does not record how they were measured, and the page does not claim they are exact.
2. **Measured Antigravity transcript usage.** The measured transcript figures belong to Antigravity. Counting its saved
   session transcripts gives 4,310,261 input tokens and 154,965 output tokens, which is 4,465,226 uncached input and
   output. Cache reads add 26,504,753, for 30,969,979 in total across 231 steps. This count leaves out turns still in
   flight and isolated command line test runs.
3. **ChatGPT usage: unavailable.** No record of it exists in this repository, and no figure is given. There is no
   combined total.

The Claude counter readings and the Antigravity transcript count do not agree, and this page does not try to reconcile them. No combined total
is presented.

The titles are a joke. The corrections are not: each one is a commit, a test or a changed sentence that can be found in
the history.

## Further reading

- The QA and testing history: [docs/QA_HISTORY.md](docs/QA_HISTORY.md)
- The current design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Records of the change: [skill](changes/skill-minimal.md), [installer](changes/installer-simple.md),
  [documents](changes/docs-alpha.md)
- To browse version 1 in a clone that has the branch: `git log archive/engine-v1`
