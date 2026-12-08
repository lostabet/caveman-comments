# Changelog

<!-- unreleased:start -->
- **Installer turns the skill on by itself** (`installer-simple`): `install.py` copies the skill and adds one always-on rule for the chosen agent, at user scope by default. It sets up no hooks and runs no checker. Uninstall reverses it, and `{"enabled": false}` in a project's `.caveman.json` turns it off there.
- **Minimal two-file skill** (`skill-minimal`): The product is now two files, `SKILL.md` and `references/style.md`. The earlier engine (lexers, syllable checker, hooks, six variants and bundled dictionary) is removed from `main` and kept on `archive/engine-v1`.
<!-- unreleased:end -->
