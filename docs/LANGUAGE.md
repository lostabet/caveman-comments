# Caveman language rules

Fictional pop-culture caveman speech. Not an imitation of any real people or language.

## Style (judged by the agent and review, not by code)
Short direct statements, concrete words, drop articles and helper verbs, plain verb forms, blunt and playful.
Meaning and technical accuracy come first. If a comment cannot be made true and short, leave it as it is.

## Words (checked by code)
Both modes split comment prose into words and check each against a list built from the CMU Pronouncing Dictionary.
A syllable is one vowel sound in a pronunciation.

| Case | Strict | Practical |
|---|---|---|
| Dictionary word, every pronunciation one syllable | pass | pass |
| Pronunciations differ (`fire`, `our`) | fail | pass |
| Two or more syllables | fail | pass only if a listed technical term |
| Unknown word | fail | pass only if a listed technical term |
| Hyphenated word | each part checked | same |
| Contraction | checked as written | same |
| Code-like token (backticked, `snake_case`, `camelCase`, `a.b`, `f()`, path, URL, number) | skipped | skipped |
| Word that is an identifier in the same file | skipped only if code-like or backticked | skipped |
| Acronym or initialism | fail unless one syllable aloud and in the list | pass |
| Proper noun | no exception; rephrase or leave the comment | pass if a listed term |

Technical terms for practical mode: `data/terms.txt`, plus a project `.caveman-terms` file (one word per line).
Ordinary English must not be added to the term list.
Strict has no ordinary multisyllable exceptions. A comment that cannot be converted accurately stays unchanged.

## How the checker reads a comment
**Terms.** Matched whole, ignoring case. Plurals and possessives are not derived: list each form you need.
In `.caveman-terms`, `#` starts a note and a line that is not a single word (spaces, hyphens, digits) is ignored.
A `.caveman-terms` that is a symlink, not a regular file, over 64 KiB, or not UTF-8 is refused.

**Apostrophes.** Curly marks count as `'`. A mark at the edge of a word is kept when the dictionary lists the word
that way (`'tis`, `dogs'`), otherwise it is a quote mark.

**Code-like tokens.** Besides the shapes in the table: `--flag`, `$VAR`, `@name`, `%s`, `.name`, email addresses,
`a::b`, `a->b`, `a=b`, `a[0]`, backslashes, and any word containing a digit. A backtick span must close on its own
line. A call is a name directly followed by parentheses; if the first argument contains a space it is read as prose.
`word(s)` is read as `word`.

**Identifiers in the same file.** Python: name tokens, not keywords. JavaScript, TypeScript, CSS, Lua and SQL: words
in the code outside comments and quoted strings, minus common long keywords. Shell and PowerShell: variable and
function names. YAML and TOML: keys (and TOML table names). HTML: none.

**Slashes.** Two plain words around one slash (`and/or`, `input/output`) are prose. Any other slash token is a path.
Backtick a path such as `src/cave`.

**Acronyms.** Two to five capital letters, optionally followed by `s` or `'s`. Longer all-capital words are ordinary
words. In a comment with several words and no lowercase letter, capitals carry no meaning, so nothing is treated as
an acronym. Dotted forms such as `U.S.` are skipped as `a.b`.

**Reasons.** `two or more syllables`, `unknown word`, `pronunciations differ in syllable count`, and `no vowel sound`
(entries such as `shh`, which have no syllable and so are not one-syllable words).

## Other human languages
English is the only language today. Its dictionary, term list and acronym rule live in `scripts/cave/english.py`;
tokenizing and the table above live in `scripts/cave/words.py`.
