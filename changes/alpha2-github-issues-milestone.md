# Draft the v0.1.0-alpha.2 issues and record the QA process correction

## What
Drafted five public GitHub issues for the `v0.1.0-alpha.2` milestone in `docs/qa/alpha2-issues/`. Each one cites the stored test output. The issues cover thin Codex documentation, `Ug` misuse, inconsistent voice and props, installs with no credentials and the plugin cache, and the website domain. Also recorded the Product Owner's QA process correction in `docs/QA_HISTORY.md`. The milestone and the issues are not yet filed on GitHub.

- `docs/qa/alpha2-issues/01` to `05`: one issue body each. Every body has a summary, the environment, steps to
  reproduce, evidence with links to the files on `main`, the expected result, acceptance criteria and the limits of
  the report.
- `docs/qa/alpha2-issues/README.md`: a table of the five issues with title, labels and filing status (`not filed`),
  and the exact `gh` commands to create the milestone and file each issue with its body file and labels.
- `docs/QA_HISTORY.md`, new "Phase 12: Product Owner QA process correction":
  1. A false-positive acceptance classification is named and corrected. Phase 8, 10 and 11 tasks were closed while
     mandatory requirements had failed or were unverified. From now on, any failed or unverified mandatory
     requirement fails the task. "Implemented" means merged with passing unit tests. It is not acceptance.
  2. Activation (the host loaded the skill) is reported apart from product behaviour (depth, `Ug`, voice, scope).
  3. Consistency across sessions, files and agents is a requirement. One good session is not a pass.
- `tests/test_alpha2_github_issues_milestone.py`: offline checks for these files.

## Why
The defects were recorded in `docs/COMPATIBILITY.md` and `docs/QA_HISTORY.md`, but no tracked work item existed for
them. Some acceptance tasks were closed although their mandatory requirements had failed. The Product Owner asked
for a public, reproducible issue for each defect, grouped under a milestone, and for the correction to the QA
process to be recorded.

## Verification
`verify.sh` passed, including the 17 new tests. The tests check that:

- the folder holds exactly the five drafts and the README;
- each draft has the needed sections and names its flaw;
- every quoted output line is in the stored file it cites;
- every GitHub link in a draft points at a file or folder that exists in the repository, and no draft uses a
  relative link;
- the README has one `gh issue create` line per draft, with the milestone, the matching body file and known labels,
  creates the milestone first, and says "not yet filed" while any row is unfiled;
- the QA page section has the three corrections, the failed tasks, the counts, and the five issues with the
  not-filed note;
- no new file leaks a mail address, a home path or a key.

The `Ug` counts (4 of 21 and 8 of 12) are the counts already recorded in `docs/COMPATIBILITY.md`. The line-by-line
split in issue 2 was checked against the stored files.

## Limitations
- **The milestone and the issues were not created on GitHub.** This environment could not run the GitHub CLI, so
  that step is blocked and must be done by a maintainer with the commands in `docs/qa/alpha2-issues/README.md`. After
  filing, replace `not filed` in its table with the issue numbers, and update the note in `docs/QA_HISTORY.md`.
- The labels were taken from `CONTRIBUTING.md`. That they exist on GitHub was not checked.
- No new live test was run. Every issue rests on outputs already stored in `docs/qa/`.
- The generated feature inventory and release notes were not edited. The correction is recorded only in
  `docs/QA_HISTORY.md`.
