# Word checker

## What
Added `words.check`, which reports comment words that break the strict or practical rules, using the CMU Pronouncing Dictionary and a technical term list.

The dictionary is parsed on first use and cached; no generated list is shipped. Code-like tokens are skipped.
`words.load_terms` reads a project `.caveman-terms`. `data/terms.txt` holds the built-in technical terms.
English-specific data and rules are in `cave/english.py`, apart from the checking logic.

## Why
Every later check, scan and hook needs one answer to whether a comment follows the word rules.

## Verification
`tests/test_words.py` runs against the real dictionary and covers each row of the table in `docs/LANGUAGE.md`,
apostrophes, hyphens, code-like tokens, capitals, `.caveman-terms` loading and refusals, term list hygiene, two
long-input cases, and a strict check of the comments in the new source and test files. The verify script passed.

## Limitations
- English only.
- A short shouted word inside a mixed-case comment (`NEVER`) passes practical mode as an acronym.
- Proper nouns written in camel case (`GitHub`) are skipped as code in both modes.
- Prose joined without a space (`end.Next`, `value(this)`) is skipped as code.
- Terms do not cover plurals or possessives unless listed.
- That `data/terms.txt` holds no ordinary English is a human judgement; tests only check form and redundancy.
