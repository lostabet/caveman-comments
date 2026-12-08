# Protect more tool markers

## What
Comments holding `nopep8` or `noreorder`, and HTML comments that are exactly `truncate`, `nextpage`, `toc` or `tocstop`, are now protected as tool directives and are no longer rewritten.

`nopep8` and `noreorder` count anywhere in a comment, in any language and any letter case. The four HTML words
count only when the comment holds that word and nothing else, apart from surrounding space and line breaks.

## Why
Tools read these markers, so rewording one changes what a build or a check does. Tests run before the change showed
that the lowercase forms were eligible for rewriting.

## Verification
`tests/test_protect_more_markers.py` goes through the real lexers, `protect.reason` and `edit.apply`:
- `nopep8` and `noreorder` are kept in every comment form tested for each language, with extra or no space, in upper
  case, next to other words, and on one line of a block. The comment on the next line stays eligible.
- The four HTML words are kept with surrounding spaces, tabs, `\n` and `\r\n` breaks.
- Prose that contains these words, or near ones such as `reorder`, stays eligible, and the four HTML words stay
  eligible in the other languages.
- `edit.apply` refuses to rewrite each marker, refuses a new body that would turn prose into one, and still rewrites
  prose that mentions the words.

## Limitations
- A comment that only talks about `nopep8` or `noreorder` is now kept too.
- The HTML words are matched exactly. A form with options or other text, such as a `toc` with settings after it, is
  not covered by this change.
