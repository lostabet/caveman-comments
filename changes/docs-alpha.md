# Documents match the minimal skill

## What
The README, documents and license data now describe `0.1.0-alpha.1` as a two-file skill and an installer: install once, code normally, get caveman comments. The bundled dictionary is gone from the software bill of materials.

## Why
The documents still described the earlier engine, with its checker, hooks and variants, none of which ship.

## Verification
New tests in `tests/test_docs_alpha.py` check that local links resolve, that documented `install.py` flags and commands are accepted, that the bill of materials parses with the alpha version and no dictionary entry, and that the README's before and after Python example has the same syntax tree. There was no `tests/test_docs.py` left to update.

## Limitations
No live agent session was run, and the README examples are written by hand. The website under `site/` still describes the earlier engine and is left for its own change.
