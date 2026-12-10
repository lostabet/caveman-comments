# Contributing

## License of contributions

Inbound equals outbound: by submitting a contribution you license it under the project's [MIT License](LICENSE), the
same terms the project is offered under, and you confirm you have the right to do so. There is no separate
contributor agreement.

Do not add material from other projects unless its license allows it, and list it in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Rules for changes

- Python 3.9+ standard library only. No runtime dependencies, no network.
- The product is a two-file skill and `install.py`. Keep it that small.
- **Refuse, do not guess.** When the installer is unsure about a user's file, it raises `Refused` and writes nothing.
- Every source comment is short caveman: true, and mostly one-syllable words (code names in backticks are fine).
- Every source file starts with `# SPDX-License-Identifier: MIT` (after a `#!` line, if there is one).
- `skills/caveman-comments/` stays independent of any agent or model vendor.
- Add tests. Do not delete or weaken existing ones.
- Add a change record as `changes/<id>.md`, in the format of [changes/README.md](changes/README.md). Do not edit
  `CHANGELOG.md`, `docs/FEATURES.md` or `docs/releases/`; the maintainer generates them from the change records.
- Claim nothing you have not tested. Say what you did not test.

- Keep every install method working and documented: `npx skills add lostabet/caveman-comments` (recommended), the
  Claude Code plugin, manual copy, `install.py`, release archives and `git clone`. They all deliver the one folder
  `skills/caveman-comments/`; do not add a second copy of the skill for any of them.
- When a method or host changes, update `README.md`, `docs/INSTALL.md`, `docs/COMPATIBILITY.md` and `site/index.html`
  together. Mark a host or platform "verified" in the compatibility matrix only with a recorded live session.
- Do not change `site/CNAME` (`caveman-comments.lostabet.dev`). DNS and the GitHub Pages domain setting belong to
  the owner.
- Before proposing a website change, preview `site/` locally and go through the checklist in
  [docs/PREVIEW.md](docs/PREVIEW.md).

Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Style rules: [docs/LANGUAGE.md](docs/LANGUAGE.md). How to
install for testing: [docs/INSTALL.md](docs/INSTALL.md).

## Run the tests

    python3 -m unittest discover -s tests -p "test_*.py"

## Reporting and feedback

`0.1.0-alpha.1` is an early alpha, and feedback shapes what comes next. Open an issue from the
[issue chooser](https://github.com/lostabet/caveman-comments/issues/new/choose). Each form adds its label:

| Form | Label | Use it for |
|---|---|---|
| Bug or unsafe edit | `bug` | Something broke, or a change touched more than a comment |
| Feature request | `enhancement` | A new behavior or an improvement |
| Documentation problem | `documentation` | Wrong, unclear or missing text in the README, `docs/` or the website |
| Caveman language quality | `language-quality` | Lost meaning, wrong facts, hard reading, `Ug` misuse, voice or humor |
| Compatibility or install problem | `compatibility` | The installer failed, or an agent did not pick up the skill |
| QA finding | `qa` | A reproducible test case or result, passing or failing |
| General feedback | `feedback` | How the alpha worked for you |

- Questions and open-ended talk: [GitHub Discussions](https://github.com/lostabet/caveman-comments/discussions), not
  issues.
- Never paste secrets or private code. A small made-up example is enough.
- Security problems: do not open an issue. Use
  [private vulnerability reporting](https://github.com/lostabet/caveman-comments/security/advisories/new); see
  [SECURITY.md](SECURITY.md).

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md). A contribution may be declined, and there is
no promise of review or of a timeline ([docs/GOVERNANCE.md](docs/GOVERNANCE.md)).

License data follows the [REUSE](https://reuse.software) spec (`REUSE.toml`); parts are listed in `sbom.spdx.json`.
