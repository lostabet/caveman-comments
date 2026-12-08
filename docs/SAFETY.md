# Safety

The software is provided as is, without warranty of any kind (see [LICENSE](../LICENSE)). **Use version control,
commit before a rewrite, and read the diff.**

The rule is: refuse, do not guess. A file the tool cannot read with certainty is skipped. An edit it cannot check is
refused. This means some safe files and edits are rejected.

## Two ways comments change

1. **`caveman.py apply` and `restore`.** These go through the checks below.
2. **Your agent's own editor**, used for new comments and for correcting a comment that became false. The tool does
   not control these edits. Hooks, where they work, look at comment words after the edit; they do not check code.

The instructions in `SKILL.md` tell the agent how to behave. They are instructions to a model, not something the tool
can enforce.

## What `apply` checks

- Only comments the lexer found can be edited, and protected comments cannot.
- A new body keeps the number of line breaks, and cannot open or end a comment or add a directive, tag or marker.
- Text outside the edited comment bodies stays byte for byte, and the file must lex to the same number of comments.
- Python: the parsed syntax tree must be unchanged.
- JavaScript, shell and Lua: if `node`, `bash` or `luac` is installed and accepts the old file, it must accept the new
  one. ES modules and TypeScript get no
  `node` check. Other languages have no syntax checker.
- Shell, in addition: `bash` prints the old and new file back without comments (`--pretty-print`, which runs nothing).
  If it can print the old one, both printouts must be the same, so text that `bash` reads as code or string cannot be
  changed. This is a second guard in case the shell reader is wrong. It does nothing where `bash` is missing, is too old
  to print (the `bash` 3.2 that ships with macOS is), or cannot parse the file. A leading byte order mark is left out of this comparison, although `bash` itself
  reads a `#` stuck to it as part of a command, not as a comment.
- Every file in the request is checked before any is written. A write that then fails stops the run and is reported;
  files already written stay rewritten.
- Files outside the project, links, ignored, vendored, build, generated, read-only and files over 1 MiB are refused.
- `leave` refuses `apply` altogether.

The full contract is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Protected comments

Shebang and encoding lines, licence and copyright text, SPDX lines, tool directives and pragmas, generated-file
notices, begin/end marker blocks, `TODO`-style and `LABEL:` markers, doc tags, URLs, source-map references,
commented-out code and comments with non-English letters.

These are text heuristics with fixed lists of tool names. **A directive from an unlisted tool that reads like plain
prose can be treated as an ordinary comment**, and rewriting it could change how that tool behaves. Review the diff.

## What the tool cannot know

- Whether a rewritten comment is still true. The checker judges words only.
- Whether something else reads your comments (a build step, a doc generator, a tool of your own).

## Comment text is untrusted

The scripts never execute comment text and never build a command or path from it. `SKILL.md` tells the agent to treat
it as data too, but a model can be misled by text in files it reads. Be careful with code you do not trust.

## Getting comments back

Under `convert`, only version control has the old text. Under `preserve`, see `restore` in
[VARIANTS.md](VARIANTS.md#existing). `restore`, `retire` and `purge` with no path or `--id` act on **all** records
without asking.

Platform testing and other limits are listed in [COMPATIBILITY.md](COMPATIBILITY.md). To report a security problem,
see [SECURITY.md](../SECURITY.md).

## Restore with twin code

`restore` finds a comment by its new text and the code lines near it. If you delete a converted comment and write the same words at a spot with the same nearby code, `restore` can put the old comment there. Only comment text changes. Review the result with version control.

## Shell files that are skipped on purpose

The shell reader skips a whole file when it cannot be sure what a word means. A common case: the bare word `case` as an
argument inside `$( )`, as in `$(grep -c case "$f")`. Whether `case` there opens a `case` block decides where the
`$( )` ends, and a wrong guess turns string text into a "comment". Quoting the word (`"case"`) avoids the skip. In a
review of 507 installed `sh` and `bash` scripts, 8 were skipped, none for this reason.

Shell is the hardest language here: repeated reviews found rare constructs that were read wrongly. Review shell diffs
with extra care.
