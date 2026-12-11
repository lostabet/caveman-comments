# Owner roles 34 to 37, and home-folder paths redacted from the alpha-2 evidence

## What
`DEVELOPMENT_HISTORY.md` now lists four more owner appointments, roles 34 to 37, for 37 roles in all. The new roles are Acceptance Authority, Change Control Board Chair, Chief Product Purpose Officer and Data Protection Officer. All earlier history is kept. Five session home-folder paths in three Claude transcripts under `docs/qa/alpha-2/sessions/` now read `<home>`. A new check stops such paths from returning to `docs/qa/`. The evidence README says plainly that the earlier public commit `9689938` still holds them.

- `DEVELOPMENT_HISTORY.md`: new part "Four more: owner appointments for `0.1.0-alpha.2`", which has a `Role (34-37)` table
  with a reason for each role and a link to the record behind it. The role counts in the introduction and in "Three AIs
  and one human" now say 37. A new lesson 8 says that a redaction commit does not erase what was already published.
  Every earlier sentence that existing tests depend on is unchanged, including the 28 and 33 role counts.
- `docs/qa/alpha-2/sessions/claude-npx-c`, `claude-npx-py` and `claude-plugin-js`, `SESSION_TRANSCRIPT.jsonl`: the
  prefix `<uat>/alpha-2/sessions/<name>/home` was replaced with `<home>` in five places (one, one and three). Nothing
  else changed.
- `docs/qa/alpha-2/README.md`: new section "Path redaction after publication". It says what was replaced and that
  commit `9689938` on `origin/alpha2-candidate`, and every clone or fork of it, still holds the original paths. It also
  says why git history was not rewritten.
- `tests/test_docs_token_redaction.py`: new `HomePathCase`, which fails if any file of any type under `docs/qa/` contains
  a path through a Linux home folder.
- `tests/test_docs_history_roles_34_to_37.py`: new tests.

## Why
The history page stopped at 33 roles, but the owner took on more decisions while `0.1.0-alpha.2` was being prepared.
He reclassified false-positive acceptance results, held native hooks behind an owner decision gate, stated the
product's purpose and its two mandatory requirements, and required that private details be kept out of the published
evidence. The alpha-2 README already said that local paths were replaced with `<uat>` and `<home>`, but the Claude
transcripts still spelled out each session's home folder. Public history was not rewritten because a force push
breaks existing clones and still cannot recall copies already fetched. The honest fix is a forward commit that states
its limits.

## Verification
- `tests/test_docs_history_roles_34_to_37.py` checks that the four roles appear in order, once each, with a reason of
  more than 15 words. It checks that the total reads 37 in the introduction, after the new table and in "Three AIs and
  one human", that the new part sits between the distribution roles and "What Nate contributed", and that its links
  point at files and headings that exist. It also checks that every earlier section heading and key sentence is still
  there, including the 28 and 33 role counts, and that the lessons now run from 1 to 8.
- The same file checks that the three Claude transcripts contain no home-folder path and no session home-folder prefix, that
  together they hold exactly five `<home>/.claude/` paths, that every transcript line still parses as JSON, and that the
  README section names `9689938`, `origin/alpha2-candidate` and the fact that public history is not erased.
- `HomePathCase` in `tests/test_docs_token_redaction.py` scans every file under `docs/qa/`.
- The existing role, attribution, distribution and token-redaction tests still pass unchanged.
- The full suite passed in the project verify script.

## Limitations
- This change does not remove the paths from public history. Commit `9689938` on `origin/alpha2-candidate`, and any
  clone, fork or cache of it, still holds the five original paths. They show only the temporary test folder layout
  under the already-redacted `<uat>` prefix, not a real user's home folder.
- The four role names and the records they are tied to were chosen from what this repository records about the work
  toward `0.1.0-alpha.2`. No other source was used.
- The new check looks only for Linux-style home-folder paths. macOS, Windows and tilde forms under `docs/qa/` are
  covered only where the existing per-page leak tests already reach.
- `CHANGELOG.md`, `docs/FEATURES.md` and `docs/releases/` are generated and were not edited.
