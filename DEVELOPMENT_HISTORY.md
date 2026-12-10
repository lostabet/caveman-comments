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
replaced it, `0.1.0-alpha.1`, was two short text files and an installer. What was added after it is described under
[The `0.1.0-alpha.2` direction](#the-010-alpha2-direction).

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

## The docstring exclusion: an AI requirements interpretation failure

From the start, the goal was caveman comments: the text in source code that explains the code to a human. Version 1's
skill description said it would "never" touch docstrings, and the first minimal skill (commit `0dc45d5`, 2026-12-08)
listed "Python docstrings" among the things that "stay in normal English". The README, `docs/LANGUAGE.md`,
`docs/SAFETY.md`, the website and the tests all repeated that exclusion, and the live tests recorded "docstrings stayed
normal" as part of a pass.

**That exclusion was an AI requirements interpretation failure, not a newly requested feature.** The AI systems read
"comments" by syntax, as text after `#` or `//`, instead of by purpose. A Python docstring, or the description in a
JSDoc, Javadoc, Doxygen or Go doc comment, does the same job as a comment: it explains the code to the person who
maintains it. Nate identified that comments and docstrings are the same kind of thing, and that documentation has to be
classified by purpose rather than syntax (items 11 and 12 under
[What Nate contributed](#what-nate-contributed)). Including docstrings corrects a misreading of the original
requirement; it does not add a new one.

The correction came with the documentation-first direction. Commit `2c1b99c` changed the skill: scope now follows
purpose, so comments, docstrings and the prose of structured doc comments use caveman speech, while documentation tags,
type declarations, functional metadata, executable examples, code, chat, UI text, error messages and standalone docs stay
as they are. The governing idea is "Engineering-grade information delivered in caveman-grade vocabulary", with the
priority order: thorough documentation, accurate and complete communication, simple language, and an entertaining caveman
personality last. The README, `docs/LANGUAGE.md`, `docs/SAFETY.md` and the website were then brought into line with it.

The earlier live results that list "docstrings stayed normal" are kept as they were recorded. They show what the skill
asked for at the time; under the corrected requirement that part of those results is not a pass. No live test of the
corrected docstring behaviour is recorded in this repository yet.

## The distribution requirements failure

For most of the work toward `0.1.0-alpha.1`, the only documented way to get the skill was to clone this repository and
run `install.py`. The installer was careful, but it was a project-specific tool where users expect a standard one. The
skill sat in a `skill/` folder rather than the standard `skills/` layout, there was no plugin packaging, and the README
presented the custom installer as the way in. Nobody had asked how people normally install a skill.

**That was a distribution requirements failure.** Nate identified it, and required three things (see
[Distribution: what Nate contributed](#distribution-what-nate-contributed)):

- **Industry-standard installation.** The skill moved to `skills/caveman-comments/` with standard front matter, so
  `npx skills add lostabet/caveman-comments` can install it, and Claude Code plugin manifests were added beside it.
- **User choice.** `install.py` was kept as an optional alternative, not removed: it works offline, needs no Node.js,
  can add an always-on rule and writes prompt files for Ollama. Manual copies, release downloads and `git clone` are
  documented too.
- **A broader distribution strategy.** The README, the install guide, the website (now meant for
  `caveman-comments.lostabet.dev`) and a host and operating system compatibility matrix were brought into line, with
  every method in one place and each host marked verified, expected, host-limited or untested.

At the time of writing, `npx skills add` and the plugin install have not yet been tried in a recorded live session.

## The `0.1.0-alpha.2` direction

The `0.1.0-alpha.2` candidate tests ([QA history, Phases 13 and 14](docs/QA_HISTORY.md#phase-13-fresh-session-acceptance-test-of-the-010-alpha2-candidate))
failed. In Phase 13 Codex documented every function, but the caveman voice was weak or missing. After a fix, in
Phase 14, its voice held, but it avoided `Ug`, left a delete implicit and used slang. Nate's response set the direction that the project follows now
(see [Alpha 2: what Nate decided](#alpha-2-what-nate-decided)):

- **Documentation is mandatory.** Thorough source-code documentation is a requirement, not a suggestion and not a
  courtesy that an agent may skip when nobody asks for comments. The skill's "Completion contract (mandatory)" now
  states it, and the agent must reread its own new or changed code and fill any gaps before it reports the work done.
- **The caveman voice is mandatory too, and equal.** The earlier priority order, which put the caveman personality
  last, was read by agents as permission to drop the voice. It was replaced by two equal, mandatory goals with no
  ranking between them.
- **A five-year-old must be able to follow it.** Every sentence of a comment should be easy for a five-year-old to
  follow. Simple words do not mean short explanations, and opaque slang or idioms ("mean squat") fail the voice just as
  formal English does.
- **Option 1: context-injection hooks.** On 2026-12-10 Nate approved optional hooks at `SessionStart`,
  `SubagentStart` and `UserPromptSubmit` that repeat the skill's mandatory rules to the agent and never check or block
  anything ([decision record](docs/ENFORCEMENT_GATE.md#decision-record)). A `PostToolUse` or `Stop` hook that checks
  the agent's output was deferred as a possible future option.

So the product is no longer only two text files and an installer. It is the canonical skill in
`skills/caveman-comments/`, the optional context hooks in `hooks/`, the Claude Code plugin manifests in
`.claude-plugin/`, and the optional `install.py`. The skill is still the only place the rules are written; the other
parts deliver or repeat it. No live session has yet run against the revised skill text or with the hooks, so none of
this is claimed to work in practice yet.

## Lessons

1. Restate the goal as what the user does and sees, and test the design against that sentence first.
2. Automate a rule only if the rule is what the user wants, not merely because it can be checked.
3. Try the smallest thing that could work before building around it.
4. A safety claim should name the path it covers, and the path people use most matters most.
5. Keep the old work. The archive branch records what was learned, including the shell and file-safety details, for
   anyone who builds a rewriting tool later.
6. Read a requirement by what the thing is for, not by its syntax. A docstring is a comment in purpose, and excluding it
   was a misreading, not a design choice.
7. Ask how people already get software of this kind. Meet that standard first, and keep the alternatives as choices
   rather than replacing one custom path with another.
8. Check evidence for local paths and other private details before it is published. A later redaction commit cleans
   the current files, but it does not erase what earlier public commits already hold.

## The human in the loop: one owner, many hats

This project was built by AI systems working for one human owner, Nate. Over the course of development he picked up 37
titles: the 28 titles below, five more when the work turned to distribution, and four owner appointments while
`0.1.0-alpha.2` was being prepared. None was assigned; each appeared the first time its absence cost something.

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

Four more titles concern money, law and structure more than the product itself:

| Role | Why it became necessary |
|---|---|
| CFO & Sole Financier | Every tool, subscription and token was paid for by one person, so every "just try it again" had a price. |
| Angel Investor | Someone had to back an idea before it had users, a release or proof that it worked. |
| Legal Affairs Coordinator | A project that bundles a dictionary, names other companies' products and sets a license needs someone to ask what is allowed. |
| AI Systems Architect | Several AI systems with different strengths had to be given separate jobs, and kept apart where they could not be trusted to check each other. |

Three more came from testing the product the way a user meets it:

| Role | Why it became necessary |
|---|---|
| Director of User Acceptance Testing | Green tests were not acceptance. Someone had to decide whether the output was what a user would accept, and design tests that showed it. |
| Subject Matter Expert | The tests and the fault isolation drew on knowledge the AI systems did not bring: how real software is written and used, and how hardware faults are traced. |
| End-User Experience Director | "Install once and it works" had to be judged from the side of the person installing the skill and reading the comments. |

The last seven came when the question moved from how comments sound to what they communicate and what they are for:

| Role | Why it became necessary |
|---|---|
| Professor of English | A comment can be accurate and still say its message badly. Whether it communicates is a question of language, not of word length. |
| Professor of Philosophy | Questions such as "is an accurate comment a correct one?" and "what is a comment for?" needed reasoning about meaning and purpose. |
| Director of Semantic Analysis | Comments and docstrings turned out to say the same kind of thing in different syntax, so they had to be told apart by meaning, not by form. |
| Chief Requirements Interpretation Officer | The AI systems kept reading the requirements in ways that were plausible and wrong, such as turning a style into a specification. Someone had to say what a requirement meant. |
| Chief Translator | Turning plain English into caveman without losing meaning had to be judged by someone who read the original and the translation side by side. |
| Director of Engineering Documentation | The documentation AI systems write in source code by default was not good enough, and documentation became the direction of the product. |
| Technical Documentation Standards Officer | The revised skill needed an engineering documentation standard to stand on, one that sorts documentation by purpose rather than syntax. |

That makes 28 roles in all, every one held by Nate.

### Five more: evidence, community and distribution

When the release was being prepared, the question moved again: from what the comments say to whether the record of
the work could be trusted, and how people would actually get the skill. Five more titles followed, numbers 29 to 33:

| Role (29-33) | Why it became necessary |
|---|---|
| Director of Evidence Preservation | Results were at risk of surviving only as summaries. The exact prompts, complete generated files and failures had to be kept as they were, so that anyone could check a finding later. |
| Independent Verification and Accountability Officer | A claim of "done" or "passing" had to be checked by someone who had not done the work, and someone had to answer for what the project claimed in public. |
| Director of Community Relations | An alpha is only useful if people can say what went wrong. Issue forms, Discussions and private vulnerability reporting had to exist and be easy to find. |
| Director of Software Distribution | The skill reached users only through a custom installer. Someone had to require the standard ways people install skills, and keep the other ways as real choices. |
| Standards and Interoperability Officer | The skill had to follow the Agent Skills specification so that any compatible agent can read it, and the compatibility claims had to say which hosts follow the standard and which do not. |

That makes 33 roles in all, every one held by Nate: the 28 above and these five.

### Four more: owner appointments for `0.1.0-alpha.2`

Work toward `0.1.0-alpha.2` raised questions that only the owner could settle: whether a task had really passed,
whether a feature should be built at all, what the product is for, and what the public record may contain. Nate took
on four more titles, numbers 34 to 37. Each one is tied to a record in this repository:

| Role (34-37) | Why it became necessary |
|---|---|
| Acceptance Authority | Acceptance tasks were closed as passes while mandatory requirements had failed or were unverified. Someone had to rule that a task passes only when every mandatory requirement passes, and that only the owner decides acceptance ([QA history, Phase 12](docs/QA_HISTORY.md#phase-12-product-owner-qa-process-correction)). |
| Change Control Board Chair | Optional native enforcement hooks would bring host-specific code, trust prompts and possibly dependencies into a two-file product. Someone had to hold that change behind an explicit owner decision before anything was built ([enforcement gate](docs/ENFORCEMENT_GATE.md)). |
| Chief Product Purpose Officer | The `0.1.0-alpha.2` candidate test showed thorough plain-English documentation from Codex. Someone had to state the ultimate goal and that thorough documentation and the caveman voice are both mandatory, so that the alpha label could not excuse a failed requirement. |
| Data Protection Officer | Published test evidence still held local session paths. Someone had to require that they be redacted, that a check stop them from returning, and that the record say plainly that a later commit does not erase what was already public ([alpha-2 evidence](docs/qa/alpha-2/README.md#path-redaction-after-publication)). |

That makes 37 roles in all, every one held by Nate: the 33 above and these four.

### What Nate contributed

The following ideas and corrections came from Nate, not from the AI team. The AI systems carried several of them out, but
none of them originated these:

1. **Contaminated and repetitive acceptance testing.** He identified that acceptance tests were contaminated (generated
   comments echoed examples from the file under test) and repetitive.
2. **Component-by-component fault isolation.** He introduced testing one variable at a time, based on conventional PC
   hardware troubleshooting, where one part is changed and checked before the next.
3. **Accuracy is not communication.** He established that technical accuracy does not necessarily equal effective or
   correct communication.
4. **The missing Creative Director.** He identified that the Creative Director was absent from the evaluation of style,
   which the AI systems had been judging for themselves.
5. **Option F.** He set the preferred creative direction by selecting Option F.
6. **The `Ug` reader convention.** He invented the convention of addressing the reader as `Ug`.
7. **Prompted translation versus automatic behavior.** He corrected the distinction between translation that is
   explicitly asked for in a prompt and the persistent, automatic behavior of an installed skill.
8. **Three practical acceptance tests.** He designed the three practical acceptance tests, based on software he has
   personally written and used.
9. **AI source-code documentation falls short.** He identified that the documentation AI systems naturally generate in
   source code is inadequate.
10. **Meaningless HTML section comments.** He identified the meaningless HTML section comments in the earlier acceptance
    test.
11. **Comments and docstrings are the same kind of thing.** He identified the semantic equivalence of comments and
    docstrings.
12. **Purpose, not syntax.** He established the need to classify documentation by purpose rather than by syntax.
13. **Documentation first.** He established the documentation-first product direction.
14. **An engineering documentation standard.** He established the engineering documentation standard that underpins the
    revised skill.

Items 1, 2, 5, 6 and 7 can be followed in [docs/QA_HISTORY.md](docs/QA_HISTORY.md). Items 8 to 14 record who originated
the ideas; this page does not claim results for work that is not recorded in this repository.

### Distribution: what Nate contributed

The distribution direction also came from Nate, not from the AI team:

1. **The distribution requirements failure.** He identified that the project had failed a distribution requirement:
   the skill was delivered through a project-specific installer instead of the way skills are normally installed.
2. **Industry-standard installation.** He required standard packaging and installation: an Agent Skills folder that
   `npx skills add lostabet/caveman-comments` can install, and a Claude Code plugin.
3. **User choice.** He required that the other methods stay as real options: `install.py` for offline use, Python-only
   setups, an always-on rule and Ollama, as well as manual copies, release downloads and `git clone`.
4. **A broader software distribution strategy.** He set the wider plan: the website at `caveman-comments.lostabet.dev`
   as a central place to start, version-specific release downloads, an honest host and operating system compatibility
   matrix, and clear paths for feedback and security reports.

See [The distribution requirements failure](#the-distribution-requirements-failure) for what went wrong.

### Alpha 2: what Nate decided

The corrections behind [the `0.1.0-alpha.2` direction](#the-010-alpha2-direction) also came from Nate. They were made
in the roles he already held, so they add no new title: the count stays at 37.

1. **The mandatory documentation requirements correction.** He corrected the AI team's treatment of documentation as
   a suggestion. Thorough source-code documentation is a mandatory requirement, for every agent and every session,
   whether or not the user mentions comments.
2. **The five-year-old comprehension standard.** He set the bar for the voice: a five-year-old should be able to
   follow every sentence. That rules out jargon used without explanation, and slang or idioms a child would not know,
   while keeping the full technical content.
3. **Option 1 approval.** He approved context-injection hooks at `SessionStart`, `SubagentStart` and
   `UserPromptSubmit` that only repeat the rules, and deferred any `PostToolUse` or `Stop` hook that checks or blocks
   output.
4. **Creative voice clarifications.** He clarified that the entertaining caveman voice is as mandatory as the
   documentation and is not ranked below it; that prehistoric imagery is allowed but never forced, and never replaces
   the real technical name; and that `Ug` means only the developer reading the code, named in every sentence that
   tells that developer to do something and in no other sentence.

These are recorded in `SKILL.md`, in the change records for the skill and the hooks, and in
[docs/ENFORCEMENT_GATE.md](docs/ENFORCEMENT_GATE.md). Whether agents follow them is not yet shown by a live test.

### Three AIs and one human

Work was split between three AI systems and the human owner. Nate held all 28 roles above, and the five distribution
roles after them, 33 in all, then the four owner appointments for `0.1.0-alpha.2`, 37 in all, and made every
decision about
direction, release and what counted as done. Antigravity is the agent through which Gemini did its work, so the
Antigravity row and the Gemini row below describe the same party.

| Who | Job |
|---|---|
| Claude | Implementation. Production code, the skill text, the tests and the documents, plus development testing and release steps once the owner authorized them, in separate runs that each had a narrow task. |
| Antigravity | Research, architecture, prototyping, experimental testing, preparing the setup that ran Claude's runs, and independent QA and technical verification. |
| ChatGPT | Independent advisory review and verification of claims, apart from the other two: consultation, critical analysis and help formulating requirements. |

### Separation of responsibilities

| Party | Responsibilities |
|---|---|
| Nate | Ownership, creative direction, requirements, oversight, acceptance decisions and release authorization. |
| Gemini | Research, experimental testing, test setup preparation and independent technical verification. |
| Claude | Production implementation, development testing and authorized release execution. |
| ChatGPT | Consultation, critical analysis and requirements formulation. |

The lines matter. ChatGPT helped put requirements into words; Nate decided what the requirements were. Claude ran release
steps; only Nate authorized a release. Gemini verified work independently; only Nate accepted it.

The reason for three AI systems is the one in the next section: a writer and its checker tend to agree. Giving review to a
system that did not write the work was meant to break that habit. It helped, but it did not remove the need for the owner.

The two tables above record how the work was split up to and during the `0.1.0-alpha.2` candidate tests. ChatGPT's
part has since ended; see the next section.

### No longer working with ChatGPT

The project is no longer working with ChatGPT. Nate removed it from the project because:

- it repeatedly added requirements that nobody had asked for;
- it misunderstood instructions even after 13 attempts to communicate them;
- it failed to grasp that documentation is a mandatory requirement rather than a suggestion;
- it failed to communicate that requirement clearly to Gemini or Claude, which carried the misunderstanding into
  their work.

Its earlier advisory work stays in this history as it happened. As before, only Nate decides what the requirements
are, accepts work and authorizes releases.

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

### Token consumption

**Editorial correction:** A humorous remark by the Product Owner was mistakenly interpreted by the AI team as a formal documentation requirement. The resulting token consumption statistics have been redacted.

The titles are a joke. The corrections are not: each one is a commit, a test or a changed sentence that can be found in
the history.

## Further reading

- The QA and testing history: [docs/QA_HISTORY.md](docs/QA_HISTORY.md)
- The current design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md); the hook decision:
  [docs/ENFORCEMENT_GATE.md](docs/ENFORCEMENT_GATE.md)
- The historical `0.1.0-alpha.1` release notes: [docs/releases/0.1.0-alpha.1.md](docs/releases/0.1.0-alpha.1.md)
- Records of the change: [skill](changes/skill-minimal.md), [installer](changes/installer-simple.md),
  [documents](changes/docs-alpha.md)
- To browse version 1 in a clone that has the branch: `git log archive/engine-v1`
