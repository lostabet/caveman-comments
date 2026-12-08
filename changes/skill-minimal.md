# Minimal two-file skill

## What
The product is now two files, `SKILL.md` and `references/style.md`. The earlier engine (lexers, syllable checker, hooks, six variants and bundled dictionary) is removed from `main` and kept on `archive/engine-v1`.

## Why
The goal is caveman comments while you develop normally. A rewriting platform was not needed for that.

## Verification
Tests check the front matter, the scope rules, the examples, that no checker is mentioned and that the skill holds exactly those two files.

## Limitations
Nothing checks the comments a model writes. How well the style is followed depends on the agent and model.
