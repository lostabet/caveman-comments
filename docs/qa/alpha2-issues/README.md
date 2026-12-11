# `v0.1.0-alpha.2` issue drafts

These are the bodies of the public GitHub issues planned for the `v0.1.0-alpha.2` milestone. Each issue cites the
stored evidence in `docs/qa/` and has steps to reproduce, the expected result and acceptance criteria.

**Status: filed on 2026-12-10.** The milestone is
[`v0.1.0-alpha.2`](https://github.com/lostabet/caveman-comments/milestone/1), and the issues are #4 to #8, as listed
below. The filed bodies were written separately from these drafts, so their wording and titles differ, but they cite
the same evidence.

| # | File | Title | Labels | GitHub issue |
|---|---|---|---|---|
| 1 | [01-codex-thin-documentation.md](01-codex-thin-documentation.md) | Codex session wrote thin source-code documentation (`cron_next.py`) | `language-quality`, `qa` | #4 |
| 2 | [02-ug-misuse.md](02-ug-misuse.md) | `Ug` used for the tool's user or in descriptions (8 of 12 in `dupfind.js`, 4 of 21 in the alpha acceptance test) | `language-quality`, `qa` | #5 |
| 3 | [03-inconsistent-voice-and-props.md](03-inconsistent-voice-and-props.md) | Caveman voice is inconsistent across sessions and agents, and props keep returning | `language-quality`, `qa` | #6 |
| 4 | [04-public-install-and-plugin-cache.md](04-public-install-and-plugin-cache.md) | Verify installs with no GitHub credentials, and stop copying the whole repository into the plugin cache | `compatibility`, `bug` | #7 |
| 5 | [05-website-custom-domain.md](05-website-custom-domain.md) | Website and the `caveman-comments.lostabet.dev` custom domain are not verified live | `documentation`, `enhancement` | #8 |

The labels are the ones the issue forms use (see `CONTRIBUTING.md`).

## How to file them

Kept for the record. The issues are already filed, so do not run these again.

From a clone of the repository, with the GitHub CLI logged in as a maintainer. First check that the labels exist:

```sh
gh label list -R lostabet/caveman-comments
```

Create the milestone:

```sh
gh api repos/lostabet/caveman-comments/milestones -f title=v0.1.0-alpha.2 -f state=open -f description="Fixes for defects found in the 0.1.0-alpha.1 live tests, public install checks and the website."
```

Create the issues. Each body is the matching file in this folder:

```sh
gh issue create -R lostabet/caveman-comments --milestone v0.1.0-alpha.2 --label language-quality --label qa --title "Codex session wrote thin source-code documentation (cron_next.py)" --body-file docs/qa/alpha2-issues/01-codex-thin-documentation.md
gh issue create -R lostabet/caveman-comments --milestone v0.1.0-alpha.2 --label language-quality --label qa --title "Ug used for the tool's user or in descriptions (8 of 12 in dupfind.js, 4 of 21 in the alpha acceptance test)" --body-file docs/qa/alpha2-issues/02-ug-misuse.md
gh issue create -R lostabet/caveman-comments --milestone v0.1.0-alpha.2 --label language-quality --label qa --title "Caveman voice is inconsistent across sessions and agents, and props keep returning" --body-file docs/qa/alpha2-issues/03-inconsistent-voice-and-props.md
gh issue create -R lostabet/caveman-comments --milestone v0.1.0-alpha.2 --label compatibility --label bug --title "Verify installs with no GitHub credentials, and stop copying the whole repository into the plugin cache" --body-file docs/qa/alpha2-issues/04-public-install-and-plugin-cache.md
gh issue create -R lostabet/caveman-comments --milestone v0.1.0-alpha.2 --label documentation --label enhancement --title "Website and the caveman-comments.lostabet.dev custom domain are not verified live" --body-file docs/qa/alpha2-issues/05-website-custom-domain.md
```

The links in the bodies point at the evidence files on the `main` branch, so they also work inside an issue.

## Process correction

The Product Owner's QA process correction that goes with these issues is recorded in
[QA_HISTORY.md](../../QA_HISTORY.md#phase-12-product-owner-qa-process-correction).
