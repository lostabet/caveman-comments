# State the project's purpose, its two mandatory requirements and its alpha maturity

## What
README, website, `docs/COMPATIBILITY.md` and `docs/QA_HISTORY.md` now state the project's purpose and maturity. The
ultimate goal is consistently thorough, meaningful, technically accurate source-code documentation written in an
entertaining cartoon caveman voice. Thorough documentation and the caveman voice are both mandatory. The current alpha
releases establish the foundation. Behavior still varies between agents, and public claims reflect only demonstrated
capabilities. Each page also says that this lowers no acceptance criterion, waives no failure, does not authorize the
`0.1.0-alpha.2` release, and does not put off corrective work.

- `README.md`: new "Purpose and maturity" section, before "Documentation first", with a caveman and plain-English
  table. It explains that the priority order settles conflicts inside one comment and does not make either requirement
  optional. A short pointer was added to "Early alpha: what to expect".
- `site/index.html`: new "Goal and maturity" block in the "Early alpha" section, with four plain and caveman paragraph
  pairs.
- `docs/COMPATIBILITY.md`: new "Goal, requirements and maturity" part under "Read this first". It notes that a
  "Verified" cell means a live session ran and is recorded, not that the host's output passed acceptance.
- `docs/QA_HISTORY.md`: new section "Project purpose and maturity: how to read these results" after Phase 13, listed in
  the contents.
- `tests/test_docs_alpha2_purpose_and_maturity.py`: new tests.

## Why
The docs said "early alpha" and listed limitations, but they did not say what the product is ultimately for. They did
not say that the caveman voice is a requirement and not a bonus. Without that, a reader could take "Entertaining
caveman personality" as fourth in the priority order, meaning optional, and conclude that thorough plain-English
documentation (as Codex wrote in the `0.1.0-alpha.2` candidate test) is acceptable. A reader could also take the alpha
label as a reason to accept failed requirements. The new text closes both readings.

## Verification
- `tests/test_docs_alpha2_purpose_and_maturity.py` checks the following on all four pages:
  - Each page states the five facts: the goal, both requirements mandatory, the alpha foundation under active
    development, variance between agents, and claims that follow evidence.
  - Each page names Claude Code and Codex.
  - Each page states the four "does not" lines (no weaker criterion, no waived failure, no `0.1.0-alpha.2` release
    authorization, no deferred fixes).
  - The candidate's **FAIL** is still recorded, no new part claims a pass or a release, and the shown version is still
    `0.1.0-alpha.1`.
  - The README, QA_HISTORY and website say that the priority order does not make either requirement optional.
  - Each new part is where it belongs, and the website block keeps plain and caveman twins.
- The full suite passed in `verify.sh`, including the existing website and docs tests (forbidden words, plain and cave
  twins, anchors).

## Limitations
- This is a documentation change. It changes no skill text, installer behavior or test result, and adds no new live
  evidence. The variance statements summarize the recorded Phase 11 and Phase 13 sessions only.
- The tests check that the statements are present and placed correctly. They cannot check that a reader understands
  them.
- `CHANGELOG.md`, `docs/FEATURES.md` and `docs/releases/` are generated and were not edited. The release notes pick
  this up from this change record.
