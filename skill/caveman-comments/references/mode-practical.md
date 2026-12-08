# Mode: practical

The default. Use one-syllable words for ordinary talk. Longer words are allowed only when they are listed technical
terms.

- Terms come from `data/terms.txt` in this skill plus `.caveman-terms` at the project root (one word per line).
- Terms match whole words, ignoring case. List each form you need, including plurals.
- Acronyms of two to five capitals pass.
- Words whose pronunciations differ in syllable count (`fire`, `our`) pass if one of them is a single syllable.
- Proper nouns pass only if listed.
- Skipped, because they are code: backticked spans, `snake_case`, `camelCase`, `a.b`, `f()`, paths, URLs, flags,
  numbers, and words that are identifiers in the same file.

Ordinary English must not be added to the term file. Ask the user before adding a real technical term to it.

## Examples

| Long | Caveman |
|---|---|
| Deserialize the JSON payload and validate it before we touch the database. | deserialize JSON, check it first, then touch store. |
| This callback is invoked whenever the websocket connection closes unexpectedly. | websocket drops by shock? this callback runs. |
| The operation is idempotent, so retrying it is completely safe. | idempotent, so safe to run more than once. |

## When it will not fit

If a comment cannot be true and short, leave the existing one unchanged. For a new one, write a plain accurate
comment and say that it does not pass the check.
