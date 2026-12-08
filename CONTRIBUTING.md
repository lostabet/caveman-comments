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
- `skill/caveman-comments/` stays independent of any agent or model vendor.
- Add tests. Do not delete or weaken existing ones.
- Add a change record as `changes/<id>.md`, in the format of [changes/README.md](changes/README.md). Do not edit
  `CHANGELOG.md`, `docs/FEATURES.md` or `docs/releases/`; the maintainer generates them from the change records.
- Claim nothing you have not tested. Say what you did not test.

Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Style rules: [docs/LANGUAGE.md](docs/LANGUAGE.md).

## Run the tests

    python3 -m unittest discover -s tests -p "test_*.py"

## Reporting

- Bugs: open an issue with a small made-up example. Never paste secrets or private code.
- Security problems: do not open an issue; see [SECURITY.md](SECURITY.md).

Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md). A contribution may be declined, and there is
no promise of review or of a timeline ([docs/GOVERNANCE.md](docs/GOVERNANCE.md)).

License data follows the [REUSE](https://reuse.software) spec (`REUSE.toml`); parts are listed in `sbom.spdx.json`.
