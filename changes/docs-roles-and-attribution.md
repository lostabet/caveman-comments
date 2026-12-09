# Owner roles, Nate's contributions and the separation of responsibilities

## What
DEVELOPMENT_HISTORY.md now lists all 28 owner roles (the 21 earlier roles plus Professor of English, Professor of Philosophy, Director of Semantic Analysis, Chief Requirements Interpretation Officer, Chief Translator, Director of Engineering Documentation and Technical Documentation Standards Officer), credits Nate by name for 14 contributions, and sets out a four-party separation of responsibilities between Nate, Gemini, Claude and ChatGPT. docs/QA_HISTORY.md gains a matching attribution section.

- `DEVELOPMENT_HISTORY.md`: names the owner, adds three role tables for the roles that were missing (Director of User
  Acceptance Testing, Subject Matter Expert, End-User Experience Director) and the seven new ones, replaces the old
  count of eighteen with 28, adds "What Nate contributed" (14 numbered items) and "Separation of responsibilities". The
  existing "Three AIs and one human" table keeps its wording and gains the duties from the new split. It states that
  Antigravity is the agent through which Gemini worked, so the two names refer to the same party.
- `docs/QA_HISTORY.md`: new section "Who originated what, and who did what", listing all 14 contributions with the
  phase where each one appears on the page, or "Not recorded on this page", plus the four-party split.
- `tests/test_docs_roles_and_attribution.py`: new tests.

## Why
The history credited the owner's work to "the owner" and sometimes to the AI team in general, listed only 18 of the
owner's roles, and described the AI systems' jobs in terms that did not match how responsibility was actually divided.
Acceptance and release decisions were Nate's; the AI systems produced evidence and carried out the work.

## Verification
`tests/test_docs_roles_and_attribution.py` checks that the role tables in DEVELOPMENT_HISTORY.md contain exactly the 28
roles, each once with a reason; that the old count is gone; that "What Nate contributed" has items 1 to 14 in order and
credits Nate rather than the AI team; that the QA_HISTORY table lists all 14 contributions word for word; that both
pages give each of the four parties its listed responsibilities; and that neither page nor this record leaks emails,
home paths, keys or internal tooling names. All earlier tests still pass, including the 18-role checks, whose roles
are all still in the tables.

## Limitations
- Contributions 8 to 14 (the three practical acceptance tests and the documentation work) are credited, but this
  repository holds no test records for them, so the pages say so and claim no results.
- Older change records (for example `changes/docs-history-complete.md`) still describe 18 roles. They record what those
  changes did at the time and were left unchanged.
- The tests check that the text is present and consistent; they cannot check that the attribution is historically
  right. That rests on the owner's account.
