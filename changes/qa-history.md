# Publish the QA and testing history

## What
New page `docs/QA_HISTORY.md` records the QA history from the repository: the v1 engine and its Windows and macOS CI fixes, the first live test of the minimal skill and why it was a premature pass, the clarity recalibration, and the final live re-check, with the real prompts, code, comments and weak spots. `DEVELOPMENT_HISTORY.md` links to it and gains a section on the owner's roles in catching mistakes, with the reported token figures (44.2 million, then 48.6 million three turns later).

## Why
The claims in the other docs are easier to weigh with the failures beside them. Failures stay failures on the page.

## Verification
`tests/test_qa_history.py` checks the phases and commits are named, the failure wording stays, the roles and token figures are present, the pages link to each other, and neither page leaks an email, a home path, a key or an internal tool name. The full verify run passed.

## Limitations
No CI logs or side-by-side transcripts are stored in the repository, so the page says what the commits show and does not reprint baseline comments. The token figures are owner-reported and not measured here.
