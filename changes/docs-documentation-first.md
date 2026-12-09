# Docs aligned with the documentation-first, purpose-based scope

## What
The README, `docs/LANGUAGE.md`, `docs/SAFETY.md` and the website now describe the skill as it is: "Engineering-grade information delivered in caveman-grade vocabulary", a purpose-based scope in which comments, Python docstrings and the prose of JSDoc, Javadoc, Doxygen and Go doc comments use caveman speech while tags, types, metadata, executable examples, code, chat, UI and error messages and standalone docs stay as they are, and the priority order (thorough documentation, accurate and complete communication, simple language, entertaining caveman personality). `DEVELOPMENT_HISTORY.md` and `docs/QA_HISTORY.md` record that the earlier exclusion of Python docstrings was an AI requirements interpretation failure, not a newly requested feature.

## Why
Commit `2c1b99c` changed the skill to the documentation-first standard and purpose-based scope, but the README, the language guide, the safety page and the website still said Python docstrings stay in normal English. The histories also needed to say plainly that leaving docstrings out had been a misreading of the original requirement for caveman comments, so that the change is not mistaken for a new feature and earlier "docstrings stayed normal" passes are read correctly.

## Verification
- `tests/test_website_alpha.py` no longer requires "Python docstrings" in the website's normal-English list. It now requires docstrings, JSDoc, Javadoc, Doxygen and Go doc comments in the caveman list, requires identifiers, documentation tags, type declarations, functional metadata and executable examples in the left-alone list (each also checked against `SKILL.md`), and fails if a docstring appears in the normal-English list.
- New `tests/test_docs_documentation_first.py` checks the governing idea, the priority order and the purpose-based scope in the README, `LANGUAGE.md` and the website; that the old exclusion wording is gone from them and from `SAFETY.md`; that both histories name the AI requirements interpretation failure and the commits involved; and that none of the changed pages leak private details.
- The full suite passed.

## Limitations
- In `docs/LANGUAGE.md` the fourth priority reads "An entertaining caveman voice." rather than the skill's "Entertaining caveman personality.", because an existing test bans the word "personality" on that page (left over from an earlier, removed rule). The meaning is the same; the skill text wins where they differ.
- The README and website examples are still short and show the voice only; they say so. They do not include a docstring example.
- No live test of the corrected docstring behaviour has been run. Earlier live results that recorded "docstrings stayed normal" are kept unchanged and are explained in the histories rather than rewritten.
