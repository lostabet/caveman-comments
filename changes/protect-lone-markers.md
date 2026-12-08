# Keep short marker comments that tools read

## What
Comments such as `<!-- more -->`, `<!--sse-->`, `<!--/sse-->`, `<!-- endinject -->` and `vale off`/`vale on` are now protected, so a rewrite cannot change them.

- The HTML markers `more`, `sse`, `/sse` and `endinject` are kept only when one is the whole HTML comment
  (surrounding space and line breaks ignored).
- `vale on` and `vale off` are kept in every supported language when one is a whole line of a comment.
- Both are reported as `tool directive`. A rewrite that would turn ordinary prose into one of them is refused too.

## Why
Other tools read these comments to cut excerpts, mark server-side exclude ranges, inject assets and switch lint
checks. They looked like ordinary prose to `protect.reason`, so a rewrite could have broken them.

## Verification
The new tests in `tests/test_protect_lone_markers.py` run each marker through the real lexer and `protect.reason`.
Before the rules were added they showed every listed marker as eligible, including `vale on|off` in each supported
comment syntax. With the rules, each is protected and `edit.apply` refuses to rewrite it, while prose such as
`<!-- show more items below -->` and `# turn the pump off` stays eligible and can still be edited.

## Limitations
- Matching is exact and case-sensitive. Longer forms, for example `<!--more Read on-->` or a `vale` comment that
  sets one rule, are not covered by these rules.
- `more`, `sse`, `/sse` and `endinject` are only matched in HTML files.
- Only the marker comments are protected, not the other comments between a start and an end marker.
