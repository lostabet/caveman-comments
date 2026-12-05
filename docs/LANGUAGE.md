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
