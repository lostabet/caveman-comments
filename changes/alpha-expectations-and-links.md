# Early-alpha expectations and feedback links on the README and website

## What
`README.md` gains two sections before "More": "Early alpha: what to expect" and "Feedback and security". `site/index.html` gains matching sections (`#alpha`, `#feedback`) with plain and caveman versions of every paragraph, and both are added to the page navigation.

The alpha section says that `0.1.0-alpha.1` is an early alpha, that community feedback shapes future versions, and lists four known limitations: inconsistent creative quality, occasional incorrect Ug usage (Ug used as the AI's name or as a narrator instead of for the reader), no claim of perfect accuracy, and no claim of universal compatibility (only Claude Code has a live test, at project scope).

The feedback section links GitHub Issues (the issue-form chooser), GitHub Discussions, private vulnerability reporting (the Security tab's advisory form) and `SECURITY.md`, and tells readers not to report vulnerabilities in public issues. These are the same URLs used by `.github/ISSUE_TEMPLATE/config.yml` and `CONTRIBUTING.md`.

`tests/test_website.py` only accepted website links to the repository home page or to files under `blob/main/`. It now also accepts exactly three repository pages: `issues/new/choose`, `discussions` and `security/advisories/new`. Every other link is checked as before.

## Why
Early users should know what this release can and cannot do before they install it, and should be able to find where to send feedback and where to send security reports privately.

## Verification
New `tests/test_alpha_expectations.py` checks that:
- the README and the website state the alpha status, the feedback statement and all four limitations;
- each limitation on the website has both a plain and a caveman version;
- the Issues, Discussions, advisory, `SECURITY.md` and `CONTRIBUTING.md` links are present in both voices on the website and in the README;
- these links match `config.yml` and `CONTRIBUTING.md`;
- neither page claims universal compatibility, guaranteed accuracy, a stable release or production readiness.

The same file runs every install and uninstall line shown in `README.md` and `docs/INSTALL.md` against a temporary home folder. A dry run writes nothing, install writes files, and uninstall leaves the home folder empty. The README must still name every agent and alias. The file also checks that `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md` and the skill's two files are still in place, and that `DEVELOPMENT_HISTORY.md` still has its 28 roles, its 14 numbered contributions and the token redaction note. The full verify run passed, including the existing `test_docs_alpha.py`, `test_website_alpha.py` and `test_website.py` checks.

## Limitations
The links were not opened. Discussions and private vulnerability reporting must be turned on in the repository settings for those links to work. The website was checked by parsing its HTML, not by viewing it in a browser. The transition specification sections named in the task were not available inside this worktree, so the wording follows the task description itself.
