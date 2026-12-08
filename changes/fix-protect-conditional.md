# Protect build marks, hidden notebook magic and block closers

## What
Conditional-compile comments, commented-out notebook magic and the closing comments of build blocks are now protected from rewriting.

- Python: `# %matplotlib inline`, `# %load_ext autoreload`, `# %autoreload 2` and other `%` or `!` lines.
- JavaScript, TypeScript, CSS and HTML: `#ifdef`, `#ifndef`, `#if`, `#elif`, `#else`, `#endif` and related marks.
- HTML closers: `endbower`, `endbuild`, `endinject`, `endinjector`, `endwiredep`, `/build` and `/inject`.

## Why
Tools act on these comments. Rewriting one would change what gets built, or break a paired notebook.

## Verification
`tests/test_fix_protect_conditional.py` covers each form, shows that nearby ordinary prose stays eligible, and shows
that `edit.apply` refuses both to change a mark and to turn prose into one. The full verify run passes.

## Limitations
- The rules are text heuristics that lean to protecting: a comment line that starts with `#include` or `#else`, or a
  Python line that starts with `%s` or `!name`, is kept even when it is only talk.
- A mark is seen only at the start of a comment line, with the `#` touching the word.
- The conditional-compile rule does not apply to languages whose comment sign is `#`.
- The closer rule is for HTML only. A `// endinject` or `/* endbower */` line in a script or style sheet can still be
  rewritten, as an existing rule keeps `endinject` eligible there.
- The tools named were not run; the forms come from the task and from knowledge of their syntax.
