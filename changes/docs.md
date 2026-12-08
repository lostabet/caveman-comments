# Project documentation

## What
Add the README (Caveman voice with Plain English beside it), guides for variants, safety, privacy, compatibility and governance, and CONTRIBUTING, SECURITY and CODE_OF_CONDUCT.

`docs/VARIANTS.md`, `docs/SAFETY.md`, `docs/PRIVACY.md`, `docs/COMPATIBILITY.md` and `docs/GOVERNANCE.md` are new.
Install and uninstall detail stays in `docs/INSTALL.md`, which the README links. `THIRD_PARTY_NOTICES.md` now says how
the CMU Pronouncing Dictionary is used and shipped.

## Why
Users need to know what the skill does, what it changes and stores, and what has not been tested.

## Verification
`tests/test_docs.py` checks that relative links and anchors resolve; the README before-and-after example gives exactly
the shown checker output; the Caveman column and example comments pass the word rules they claim; shown install
commands run as dry runs in a project folder; shown `.caveman.json` files load; the listed agents, variants, defaults
and file extensions match the code; and the dictionary license text is in the notices. The full suite passes.

## Limitations
- Statements about behaviour that the tests above do not cover were checked by reading the code and existing docs.
- Nothing was run inside a live agent, and the docs say so.
- GitHub private vulnerability reporting has to be switched on in the repository settings before `SECURITY.md` works as
  written; this was not and could not be checked offline.
- The name "Caveman" has an open trademark question (`docs/HOSTS.md`, section 10). The owner has to decide it before
  publication. The README only states that there is no affiliation, which does not settle it.
- The README gives no repository address, so it assumes the reader already has a clone.
