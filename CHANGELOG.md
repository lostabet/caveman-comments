# Changelog

<!-- unreleased:start -->
- **Development history page** (`dev-history`): Added `DEVELOPMENT_HISTORY.md`, which explains the earlier engine, where the requirements were misunderstood, what testing and a reference comparison showed, and why the two-file skill became the product. The README and `docs/ARCHITECTURE.md` link to it.
- **Documents match the minimal skill** (`docs-alpha`): The README, documents and license data now describe `0.1.0-alpha.1` as a two-file skill and an installer: install once, code normally, get caveman comments. The bundled dictionary is gone from the software bill of materials.
- **Installer turns the skill on by itself** (`installer-simple`): `install.py` copies the skill and adds one always-on rule for the chosen agent, at user scope by default. It sets up no hooks and runs no checker. Uninstall reverses it, and `{"enabled": false}` in a project's `.caveman.json` turns it off there.
- **Minimal two-file skill** (`skill-minimal`): The product is now two files, `SKILL.md` and `references/style.md`. The earlier engine (lexers, syllable checker, hooks, six variants and bundled dictionary) is removed from `main` and kept on `archive/engine-v1`.
<!-- unreleased:end -->
