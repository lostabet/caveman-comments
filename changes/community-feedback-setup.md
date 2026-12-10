# Community feedback through GitHub issue forms

## What
Six issue forms join the existing bug form under `.github/ISSUE_TEMPLATE/`: feature requests (`enhancement`), documentation (`documentation`), caveman language quality (`language-quality`), compatibility and install problems (`compatibility`), QA findings (`qa`) and general feedback (`feedback`). `config.yml` turns off blank issues and links to GitHub Discussions for questions and to private vulnerability reporting for security problems. `CONTRIBUTING.md` lists every form and its label, and points to Discussions and `SECURITY.md`.

## Why
`0.1.0-alpha.1` is an early alpha. Feedback is the main input for the next version, and sorting it by label from the start keeps language reports, install reports and QA results apart.

## Verification
New `tests/test_community_feedback.py` checks that exactly seven forms and `config.yml` exist, that each form has its SPDX line, name, description, body and one label, that no form contains a tab, that `config.yml` has both links, and that `CONTRIBUTING.md` lists every label, links Discussions, the advisory form, `SECURITY.md` and the issue chooser, and keeps its license and testing sections. The full verify run passed.

## Limitations
The forms were not rendered on GitHub; the tests read them as text and do not parse YAML. The labels must exist in the repository for GitHub to apply them, and Discussions must be turned on for its link to work. Both are repository settings, done separately.
