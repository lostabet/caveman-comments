# Installer turns the skill on by itself

## What
`install.py` copies the skill and adds one always-on rule for the chosen agent, at user scope by default. It sets up no hooks and runs no checker. Uninstall reverses it, and `{"enabled": false}` in a project's `.caveman.json` turns it off there.

## Why
Installing should be the only step.

## Verification
Tests install and uninstall every target at user and project scope, and check that your own text, hand edits and a failed write leave nothing lost.

## Limitations
Cursor has no file for user rules, so at user scope you paste the printed rule into its settings. The opt-out is an instruction to the model, not something the installer enforces.
