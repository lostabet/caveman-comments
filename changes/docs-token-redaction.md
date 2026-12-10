# Redact token consumption statistics

## What
The token consumption section of `DEVELOPMENT_HISTORY.md` is replaced by an editorial correction: a humorous remark by the Product Owner was mistakenly taken as a documentation requirement, and the resulting statistics have been redacted. The change records `changes/qa-history.md`, `changes/token-history-update.md` and `changes/docs-history-complete.md` no longer carry consumption figures, counter readings or transcript counts. The rest of the history stays: the failed approaches, diagnostic findings, misunderstandings, lessons, all 28 owner roles and all 14 contributions credited to Nate.

## Why
The figures were never a real requirement. They came from a joke that was read as a formal request, and they did not belong in the project's documentation.

## Verification
New `tests/test_docs_token_redaction.py` checks that the editorial note is in `DEVELOPMENT_HISTORY.md` under its own heading, that the old cost section is gone, that the history keeps its roles, contributions and lessons, and that no consumption figure (million-sized numbers, counter readings, typed token counts, cache reads, step counts) appears in the root documents, `docs/`, `changes/`, `site/` or any `docs/releases/` notes. `tests/test_token_history_update.py`, `tests/test_qa_history.py` and `tests/test_docs_history_complete.py` now check for the note and the absence of figures instead of the figures themselves. The full verify run passed.

## Limitations
`CHANGELOG.md` and `docs/FEATURES.md` are generated and were not edited by hand. They still show the old figures until they are regenerated from the change records and the feature plan, so the new test leaves them out of its scan. The figures remain in the Git history, which was not rewritten.
