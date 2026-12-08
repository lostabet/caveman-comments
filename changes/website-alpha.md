# Landing page for the minimal skill

## What
The landing page under `site/` now describes the `0.1.0-alpha.1` skill: install once with an always-on rule, before and after examples for `Styles.html` and `retry_cache.py`, install and uninstall commands for each agent, the Plain English / Caveman voice switch, and which text stays out of the caveman voice.

## Why
The page still described the earlier engine, with its checker, hooks and variants, none of which are in this release.

## Verification
The verify script passed. `tests/test_website.py` (written anew) checks that the HTML nests correctly, in-page and repository links resolve to targets, the content security policy is in place, the page loads nothing but its own style sheet, every plain paragraph has a caveman twin, and the text colors have a contrast of at least 4.5 to 1. `tests/test_website_alpha.py` checks that the examples match the README, that the shown paths match the installer, that each shown install and uninstall command runs in a temporary home folder (and leaves it empty afterwards), and that the scope lists match terms in `SKILL.md`.

## Limitations
The page was not viewed in a browser, so layout and the voice switch are checked only as markup and style rules. The switch needs CSS `:has()`; browsers without it show both voices. The examples are written by hand, and no live agent session is recorded. The links to files on the `main` branch were checked against this working copy, not fetched.
