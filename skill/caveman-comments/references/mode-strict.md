# Mode: strict

Every word of prose in a comment must be one syllable (one vowel sound) in every listed pronunciation.

- No exceptions for ordinary long words, technical terms or proper nouns. The project term file is not used.
- Unknown words fail. So do words said more than one way with differing counts (`fire`, `our`).
- Acronyms fail unless they are one syllable aloud and in the dictionary.
- Hyphenated words are checked part by part. Contractions are checked as written.
- Skipped, because they are code: backticked spans, `snake_case`, `camelCase`, `a.b`, `f()`, paths, URLs, flags and
  anything with a digit. A bare identifier that looks like a plain word is not skipped: backtick it.

## Swaps

Use one only when it keeps the meaning.

| Long | Short |
|---|---|
| return | give back |
| initialize | set up |
| before | till, first |
| after | once, then |
| only | just |
| error | fault |
| empty | blank |
| create | make |
| delete | drop |
| remove | cut |
| update | change |
| ignore | skip |
| because | since |
| every | each |
| always | each time |
| never | not once |
| number | count |

Rephrase instead of swapping when no short word fits: name the thing in backticks (`user_id`), or say what happens.

## When it will not fit

If a comment cannot be true in one-syllable words, leave the existing one unchanged. For a new one, write a plain
accurate comment and tell the user it does not pass strict mode. A wrong short comment is worse than a long one.
