# Architecture and module contracts

Python 3.9+ standard library only. No runtime dependencies, no network.
Everything a user installs lives in `skill/caveman-comments/`.

    skill/caveman-comments/
      SKILL.md              rules the agent follows
      references/           per-mode and per-behavior rules
      data/                 word lists
      scripts/caveman.py    one entry point
      scripts/cave/         library
    install.py              copies the skill, writes the variant, wires hooks

Install paths, options and uninstall behaviour are in [INSTALL.md](INSTALL.md).

## Portability (mandatory)
The skill and CLI must work across different LLMs and coding agents (Claude, Codex, Antigravity, Copilot, Ollama, and generic/manual setups):
- `skill/caveman-comments/` (`SKILL.md`, `references/`, `scripts/`) is agent- and model-agnostic; core behavior must not depend on vendor-specific features.
- `install.py` handles target-specific install locations and optional hook wiring; harnesses without hook support invoke `scripts/caveman.py` directly via CLI or prompt instructions.

## Design rule: refuse, do not guess
A lexer that meets a construct it cannot classify with certainty raises `LexError`; the file is skipped.
Missing a comment is acceptable. Treating code as a comment is a release-blocking defect.

## Contracts (`scripts/cave/`)
- `model.Comment(start, end, body_start, body_end, kind)`: offsets into the decoded text. `kind` is `line` or `block`.
- `lex.comments(src, lang) -> list[Comment]`, ordered, non-overlapping. Raises `LexError`. Handles `\n` and `\r\n`.
  Python: docstrings and strings are never comments; the file must also parse with the running Python; comments
  inside f-string fields are not reported.
  Shell: places where the reading is unsure raise. After `name[` (or a `[` starting an array element) these raise
  before the matching `]`: a `#` after a blank, a line end, and `; & | < > ( )`. Inside `$(`, `<(` and `>(`, a bare
  `case` word that is not plainly at the start of a command raises, even where it is only an argument, as in
  `$(echo case)`.
  `case`, `esac` and `[[` share one idea of where a command may start. They are key words there and plain text among
  the arguments of an ordinary command. Anywhere in between they raise: after `time -p` or `time --`, `coproc`,
  `function name` (but see below), `for v do`, `select v do`, `for ... in` words, an assignment or redirection before
  the command name, and directly after a closed block. A top-level `function name {` or `function name() {` is read as
  usual; inside `$(`, `<(` and `>(` it raises. A key word split by a line join raises, as does a `]]` inside a group
  or right after `|` within `[[`.
  Every `(` inside an extended glob is part of the glob; `#` at the start of a word there raises, as does a heredoc.
  These raise too:
  - `!((`, which may be a glob or a negated arithmetic command. `! ((` and `! (` are read as usual.
  - An unquoted heredoc whose end word is split by a line join; inside `$(`, `<(` and `>(`, a heredoc line that starts
    with the end word and has `)` later.
  - A heredoc that shells keeping a carriage return and shells dropping it would not end on the same line: an end word
    not directly followed by CR LF on a CR LF line, a line that matches the end word but ends differently from the line
    that opened the heredoc, or a CR LF body line ending in `\` in an unquoted heredoc. Other CR LF heredocs are read.
  - `$'...'` holding `\'`, when reading the file as `sh` does (where it ends at that quote) fails or does not also put
    every reported comment inside a comment.
  - The text `expand_aliases` anywhere in the file, and an `alias` definition whose value is not complete code by
    itself (open quote or bracket, a comment, `<<`, a final `\`). `alias` text inside strings (as given to `eval`) is
    not looked at.
  - A `${...}` that holds `(` or `)` inside `((` or `$((`.
  - An `alias` word, in any quoting (`'alias'`, `al\ias`, `"alias"`), in a file that also has a `sh` or `dash`
    shebang or the text `posix` (any letter case) or `expand_aliases`. `bash --pretty-print` does not show aliases.
  - `((` or `$((` in code in a file with a `sh` or `dash` shebang. The lexer reads the shebang from the text itself.
    Such a file is skipped entirely, by `scan`, `apply`, `check` and hooks. A file with no shebang is read as `bash`
    reads it, even if it is run with `sh`.

  PowerShell: after `--%`, a `|` or `&&` later on the line raises.
  Lua: standard Lua only; `/*`, backticks, `!` and other characters it cannot hold raise, as does a long bracket
  after `//` on the same line. A first line starting with `#` is not a comment.
  SQL: the dialect is unknown, so places where dialects could disagree on what is a comment raise: nested block
  comments, `#`, `//`, a backslash before a quote or outside quotes, `--` with no space after it (except at the start
  of a statement), a lone CR ending a line comment, and quoting or tool commands the lexer cannot follow. Text in
  dollar quotes is a string. `/*!`, `/*M!` and `/*+` may be run by the database and are not reported.
- `words.check(body, mode, terms=frozenset(), identifiers=frozenset()) -> list[(word, reason)]`; `mode` is `strict` or `practical`.
  `terms` adds to the built-in `data/terms.txt` and is used in practical mode only.
- `words.load_terms(root) -> frozenset`: the project `.caveman-terms`; empty if missing, raises `Refused` if unsafe.
- `protect.reason(comment, found, src, lang) -> str | None`: why a comment must not be rewritten, `None` if eligible.
  `found` is `lex.comments(src, lang)`; the neighbours matter. Rules are text heuristics that lean to protecting:
  - Always kept: shebang and encoding lines; licence and copyright text; SPDX lines; source-map references; words
    such as `generated` or `do not edit`; tool directives, pragmas, editor modelines and version pins; doc tags,
    annotations and markup; `TODO`-style and upper-case `LABEL:` markers; URLs; commented-out code; comments with
    no letters, non-ASCII letters, control or bidirectional characters, or table and box drawing; unknown languages.
  - No-commit markers kept (always, as `marker`): the words `NOCOMMIT`, `DONOTSUBMIT` and `DONOTMERGE` in any letter
    case, anywhere; upper-case `DO NOT SUBMIT`, `DO NOT MERGE` and `DO NOT COMMIT` anywhere; those three phrases in
    any other letter case only at the start of a comment line (at most 4 signs or spaces before them). So
    `we do not merge the two lists` is eligible.
  - Cell markers kept: a Python comment whose text, after the `#` signs and spaces, starts with `%%`, with or without
    a title (`# %% Load data`, `#  %%% Sub step`). `%%` later in the line does not count, and the mark does not
    spread to the comments next to it.
  - Lone markers kept: an HTML comment that is exactly `more`, `sse`, `/sse`, `endinject`, `truncate`, `nextpage`,
    `toc`, `tocstop`, `noteaser`, `break` or `pagebreak` (surrounding space and line breaks ignored), and in any
    language a comment with a line that is exactly `vale on` or `vale off`. An HTML comment with `more` stuck to the
    `<!--` is kept with any text after it (`<!--more Read on-->`).
  - Notebook marks kept (Python and SQL, case matters): `Databricks`, `Fabric` or `Synapse notebook source`;
    `COMMAND`, `CELL`, `PARAMETERS CELL`, `MARKDOWN` or `METADATA` followed by a row of `-` or `*`; lines starting
    `MAGIC`, `META` or `DBTITLE`. A Python `jupyter:` header is kept up to its closing `---`.
  - PowerShell script info and help kept: `PSScriptInfo` and the `.KEY` lines (`.VERSION`, `.GUID`, `.SYNOPSIS` and
    the rest), in any letter case. Signed scripts are not lexed at all.
  - Hidden notebook magic kept: a Python comment line that, after the `#` signs and spaces, starts with `%`, `%%`,
    `!` or `!!` stuck to a name (`# %matplotlib inline`, `# !pip install numpy`).
  - Conditional-compile marks kept: a comment line starting `#if`, `#ifdef`, `#ifndef`, `#elif`, `#elseif`, `#else`,
    `#endif`, `#warning`, `#define`, `#undef`, `#include`, `#exclude` or `#endexclude`, also with `!` or `_` after the
    `#` (`#!if`, `#_if`), in any letter case (`// #ifdef H5`, `/* #endif */`, `<!-- #ifndef MP-WEIXIN -->`). The comments between two marks stay eligible. In Python, shell,
    YAML, TOML and PowerShell the extra `#` is read as part of the comment sign, so this rule does not apply there.
  - Block closers kept: an HTML comment line starting `endbower`, `endbuild`, `endinject`, `endinjector`,
    `endwiredep`, `/build` or `/inject`. Other languages have no closer rule.
  - Asset directives kept: any comment with a line that starts with `=` and then a name, path or quote, such as
    Sprockets `*= require_tree .`.
  - SQL migration marks kept: `!Ups`, `!Downs`, `Up Migration`, `Down Migration`, a lone `up` or `down`, and the
    header lines of other migration tools (`depends:`, `requires:`, `create above`, `Deploy name:change`).
  - Boot script headers kept: shell lines starting `chkconfig:`, `description:`, `processname:`, `pidfile:`,
    `config:` or `probe:`. A run of adjacent line comments holding one of the first four is kept whole (in Python,
    YAML, TOML and PowerShell, `description:` does not hold the run).
  - Bundler comments kept: names starting `webpack`, `turbopack`, `rspack` or `rolldown` and continuing, such as
    `turbopackIgnore`; `@vite-ignore`.
  - Whole run kept: adjacent line comments share licence, generated-file, tag, marker and code findings. An SPDX
    line does not spread.
  - Whole block kept: from a begin to an end marker (PEP 723, init info, managed or generated blocks, `>>>`/`<<<`,
    Emacs `Local Variables:` to `End:`), or to the end of the file if the end marker is missing. The markers are
    looked for on every line of every comment, and a comment that holds any part of a block is kept whole. For Emacs
    both marker lines must be exactly that text (case matters) once comment signs and surrounding space are removed.
  - Plain prose in a doc comment (`/** */`, `///`, `---`) is eligible. Its leading mark is part of the body.
- `protect.generated(found, src, lang) -> bool`: a comment starting in the first 40 lines marks the whole file as
  generated; `reason` then protects every comment.
- `edit.apply(data: bytes, lang, edits: dict[int, str]) -> bytes`: keys index `lex.comments`, values are new bodies. Raises `Refused`.
- `repo.read(root, path) -> bytes` and `repo.write(root, path, old: bytes, new: bytes)`: raise `Refused` for anything outside the rules below.
- `store`: preservation records (below).
- `config.load(root) -> Config(mode, existing, enforcement, enabled, source)`: the rules in force (below).
- `survey.look(path, data, mode, terms) -> File(lang, notes, names)`: the comments of one file that may be
  rewritten, each with its word violations. Raises `Refused` for a file that cannot be read or lexed.

## Code integrity (`edit.apply`), all must hold or raise `Refused`
1. Input decodes as UTF-8 (BOM kept). No NUL bytes. Mixed line endings are kept byte for byte.
2. No edited comment is protected.
3. A new body has no more and no fewer line breaks than the old one, so source locations do not move.
4. A new body cannot end or open a comment, add a directive, tag or marker, or add control or bidirectional characters.
5. After the edit the file lexes to the same number of comments; text outside edited bodies is byte-identical.
6. Python: `ast.dump` is unchanged. Other languages: run a local syntax checker only when installed
   (`node --check`, `bash -n`, `luac -p`); if the original passes and the result fails, refuse. Never execute user code.
   Shell fails closed: `bash --pretty-print` must print the original, and must print the result byte for byte the same,
   or the edit is refused. A shell file with a byte order mark is always refused. For a script that reads its own
   text, common forms are refused (see "own text" below).

How `edit.apply` reads these rules:
- One bad edit refuses the whole call. A file that does not lex, an index that does not exist, or a body that is not
  text also raise `Refused`.
- Rule 3: the new body may use `\n` or `\r\n`; each break is written as the old body had it at that place.
- Rule 4: the signs `* / ! # -` stuck to the start of a body stay as they were, no comment mark of the language may
  be gained, and the new body must itself pass `protect.reason`. So an empty body, non-English letters, or text that
  looks like code is refused. Tab is the only control character allowed.
- Rule 5: every comment must be found again where the splice puts it, with the same kind.
- Rule 6: the checker gets a temporary copy, a reduced environment and only absolute `PATH` entries. A result check
  that times out or cannot start refuses. JavaScript is checked as CommonJS, so ES modules get no `node` check.
  TypeScript and the other languages have no checker.
- Rule 6, shell print: the command is `bash --noprofile --norc --pretty-print -n FILE`, which parses, drops comments and
  runs nothing. It runs after the `bash -n` rule, with the same copy, environment and time limit. `-O extglob` is also
  tried, for both files, when the plain print of the original fails or the original holds the text `extglob`; each way
  that prints the original must print the result the same. A result that then fails to print, or times out, refuses.
  If `bash` is not found, or no way prints the original (an old `bash` such as 3.2, code it cannot parse, or a time
  out), the edit is refused and the message says why. `bash -n` alone is never enough. These rules apply to `apply`,
  its dry run, and `restore`. They do not change `scan`, `check` or hooks.
- Rule 6, shell BOM: `bash` reads the mark as part of the first word, so a first-line "comment" is a command. Every
  change to such a file is refused.
- Rule 6, own text: common forms are refused. These are `sed`, `grep`, `awk` (also `egrep`, `fgrep`, `gawk`, `mawk`,
  `nawk`), `head`, `tail`, `cat`, `cut`, `perl`, `mapfile` or `readarray` given `$0` or `BASH_SOURCE`, and any `<` or
  `<>` redirect from one of them, directly or through a name set to one of them (also through `readlink` or
  `realpath`). Separators and `<` inside quotes, `${...}` and `((` are text, and a `$(...)` or backtick span holding
  its own separators does not split the command around it. This is a text check that leans to refusing: a quoted
  message that names a tool before `$0` is refused too. Not caught: `$0` passed through a function or through any
  other variable, an alias defined in a sourced file, other tools and other ways of reading the file. A file with no
  shebang that is run with `sh` is not caught either; it is read as `bash` reads it.

## Boundaries (`repo`)
Path resolves inside `root`; no symlinks in any component; regular file; at most 1 MiB; not git-ignored; not under
vendored or build folders; no generated-file marker; write is atomic, keeps permissions, and is refused if the file
changed since it was read. Never runs a git command that writes.

How those rules are applied (all refusals raise `Refused`):
- `path` is relative to `root`, or absolute and inside it. Any `..` is refused. `root` itself may be a symlink; the
  symlink rule covers every component below it. A file with more than one hard link is refused.
- Folder names below `root` that are refused, in any letter case: version-control and `.caveman` folders, dependency
  folders (`node_modules`, `vendor`, `third_party`, virtualenvs and the like), and build or cache folders (`build`,
  `dist`, `out`, `target`, `obj`, `coverage` and the like). The full list is `_SKIP` in `repo.py`.
- Ignored means a git ignore rule matches and the file is not tracked, asked of the repository at or above `root`
  and of each one nested below it. Only `git check-ignore` and `git ls-files` are run, with optional locks and
  `core.fsmonitor` off. If there is a `.git` but git is missing or fails, the file is refused.
- The generated-file marker is `protect.generated`, so the file must be UTF-8, in a known language, and lex.
- `write` also refuses a read-only file and a new text over 1 MiB. It keeps mode, owner, group and, where Python
  exposes them, extended attributes, or refuses.

## Preservation (`store`)
`<root>/.caveman/originals.json`, mode 0600, beside `.caveman/.gitignore` containing `*`. Works without git.
Each record: id, file, language, original raw comment, new raw comment, hash of nearby code, status
(`active`, `retired`). `restore` replaces only a comment that still equals the new raw text and whose nearby code
hash matches exactly one place; otherwise it reports a conflict and changes nothing. `retire` keeps the record and
stops restoring it. `purge` deletes records. Restore goes through the same integrity checks as `edit.apply`.

Calls (all refusals raise `Refused`):
- `store.preserve(root, path, edits, expect=None) -> list[id]`: `repo.read`, `edit.apply`, save records, `repo.write`.
  The only way an edit is recorded. Records are dropped again if the write fails. With `expect`, the file must still
  hold those bytes.
- `store.preview(root, path, edits, expect=None)`: raises where `preserve` would refuse; writes no file and no record.
- `store.restore(root, paths=None, ids=None) -> Outcome(restored, conflicts)`; each conflict has `id`, `file`, `why`.
- `store.retire(...)`, `store.purge(...)` (same arguments) `-> list[id]`; `store.records(root) -> list[dict]`.
- `paths` are files or folders, relative to `root` or absolute inside it. `None` means all; an empty list means none.

How the rules are applied:
- Nearby code is the code on the comment's own line and 3 non-blank code lines on each side, with all comments cut
  out, plus the comment's turn among identical comments that have no code between them. If that is not unique, 12 and
  then 48 lines are tried (`span` in the record). If still not unique, the edit is refused.
- An edit is also refused if restoring it right away would fail `edit.apply` (for example the old text holds a comment
  mark that the new text does not).
- A comment edited again keeps its first original. Editing it back to the original drops the record.
- One conflict anywhere in a `restore` call means no file and no record changes; narrow the call with `paths` or
  `ids`, or `retire` the stale record. If a write fails part way, files already written are put back.
- A restored record becomes `retired`.
- The record file carries a SHA-256 of its records and every field is validated. It is refused if damaged or hand
  edited, if it is a link, and on POSIX if it is not owned by the user or is open to group or others (so a copy that
  arrives with a checkout is not used). `.caveman` and the files in it must not be links; `.caveman/.gitignore` must
  hide everything. The checksum is not a signature: restore still only ever changes comment text, under the rules above.
- `.caveman/lock` stops two runs from changing the records at once.

## CLI (`scripts/caveman.py`), for the agent to call
`scan PATH...` (JSON: eligible comments with index and body), `check PATH...` (rule violations, exit 1),
`apply EDITS.json [--dry-run]`, `restore|retire|purge [PATH...]`, `status`, `hook EVENT`.
Comment text is untrusted data: never executed, never used to build a command or a path.
`--version` prints `caveman-comments` and the version, which is set once, as `__version__` in `cave/__init__.py`.
The script turns Python bytecode writing off before it imports `cave`, so a run leaves no `__pycache__`.
`hook EVENT --host HOST` is the host adapter (`cave/hooks.py`, described in [HOOKS.md](HOOKS.md)). It always exits
`0` and prints one JSON object, so it can never block or break a session by failing.

- **Root**: `--root DIR`, else the nearest folder at or above the current one that holds `.caveman.json`, `.caveman`
  or `.git`, else the current folder. Relative `PATH`s are read from `--root` when given, else from the current
  folder. `..` and paths outside the root are refused.
- **Folders** are walked without following links. Vendored and build folders, and files in unknown languages, are
  passed over. Every other file that cannot be worked on (does not lex, ignored, generated, a link, too large) is
  skipped and reported with the reason.
- **Own folder** (`scan` and `check`): the installed folder of the running skill is not looked at. A walk passes over
  it; a `PATH` at or inside it is listed under `skipped`. The skill counts as installed when its folder sits directly
  in a folder named `skills` or holds the installer's `.install.json`. Otherwise, as in a clone of this repository, its
  files are checked like any other. Only the copy that is running is left out.
- **Exit codes** (all verbs but `hook`): `0` done; `1` violations found, a restore conflict, or `apply` refused; `2` could not run (bad
  arguments, config, edits file or records), a `PATH` named to `scan` or `check` does not exist, or a `PATH` or `--id`
  named to `restore`, `retire` or `purge` matches nothing. A file that exists but is skipped does not change the exit
  code, nor does one that vanishes during a folder walk.
- **Missing paths** (`scan` and `check`): each one is reported on stderr and listed under `skipped` as it was typed.
  The other paths are still processed and reported, and the exit code is `2` even if violations were found. A link
  exists even if its target does not; it is skipped like any link. A path that cannot be examined for another reason,
  such as permissions, is not called missing. A disabled project looks at no path, so it exits `0`.
- `scan` prints `{"rules", "files": [{"file", "language", "sha256", "comments": [{"index", "line", "kind", "body",
  "violations"}]}], "skipped": [{"file", "why"}]}`.
- `apply` reads this (a file, or `-` for stdin); no other keys are accepted. `file` is relative to the root, and
  `sha256` and `index` come from `scan`:

      {"files": [{"file": "src/a.py", "sha256": "...", "edits": [{"index": 1, "body": " set the count"}]}]}

  Every file is checked first: unchanged since `scan`, `edit.apply`, the word rules of the active mode on each
  changed body, writable, and (for `preserve`) recordable. One refusal means no file changes. `--dry-run` prints a
  unified diff and writes nothing. A write that still fails stops the run; the report lists `applied`, `failed` and
  `not_tried`.
- `existing`: `leave` refuses `apply`, with or without `--dry-run`; `convert` rewrites and keeps no record;
  `preserve` rewrites through `store.preserve`.
- `restore`, `retire` and `purge` take `PATH`s and repeatable `--id`; with neither, they act on **all** records.
  They work under every variant, including a disabled project. Before anything is changed, each target is checked: a
  `PATH` that no record is under and that does not exist on disk, or an `--id` that no record (`active` or `retired`)
  has, is reported on stderr, nothing is printed on stdout, no file or record changes, and the exit code is `2`. A
  deleted or renamed file stays a valid `PATH` while records name it. An existing `PATH` with no records, or a target
  whose records are already `retired`, is not an error: `restore` and `retire` then list nothing.
- `status` prints the root, the rules, where each rule came from, and record counts per file.

## Variants and activation
`variant.json` beside `SKILL.md` sets global defaults:
`{"mode": "strict"|"practical", "existing": "leave"|"convert"|"preserve", "enforcement": "off"|"warn"|"strict"}`.
Missing file means `practical`, `leave`, `warn`.
Both config files must be a JSON object under 64 KiB with only known keys and values; otherwise the CLI refuses to
run. A `.caveman.json` that is a symlink is refused. For the CLI a project is on unless `enabled` is `false`; when
off, `scan` and `check` look at nothing and `apply` refuses.
- **Global install, project-level activation**: `install.py` defaults to `--scope user` (available globally without forcing activation on every repo; `--scope project` remains supported). Installs must be reversible (`uninstall`), transparent about modified files, and never overwrite existing user configs.
- **Project overrides**: A project `.caveman.json` can enable/disable (`"enabled": true|false`) and override `mode`, `existing`, or `enforcement`.
- **Enforcement**: `warn` (default) identifies the specific violation and location once without blocking edits; `strict` (set by `install.py --strict-block`) asks hooks to block on new violations where the host allows it (the edit has already happened; some hosts can only warn or have no hook, see `docs/HOOKS.md`); `off` disables hook checks. Unchanged previously flagged comments must not trigger repeated warnings, and existing comments must not block unrelated code changes.
