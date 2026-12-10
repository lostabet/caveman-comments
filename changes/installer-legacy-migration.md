# install.py as an optional alternative to npx skills add

## What
`install.py --help` and `docs/INSTALL.md` now recommend `npx skills add lostabet/caveman-comments` as the default
install. They present `install.py` as an optional alternative for offline or non-Node setups, an explicit always-on
rule, and an Ollama `Modelfile` system prompt. The installer also handles a copy of the skill that it did not create
more clearly.

- `install.py` copies from `skills/caveman-comments/`. This was already the case after the packaging change, and a
  test now checks it.
- The help text gives the recommended command, names the cases where `install.py` is the better fit, and explains how
  to switch: run `install.py uninstall` first.
- If a `caveman-comments` skill folder or link that `install.py` did not create is in the target spot, install still
  refuses and changes nothing. The message now says the copy may come from `npx skills add` and that you can keep it
  or remove it. Uninstall leaves that folder and says the same.
- On install, `install.py` names any other skills folder it knows that holds a `caveman-comments` skill without its
  `.install.json`. An agent that reads both folders may load the skill twice.
- `docs/INSTALL.md` has a new section, "Next to `npx skills add`", and states that uninstall also removes installs
  made by earlier versions of `install.py`.

## Why
`npx skills add` is now the main way to install the skill. `install.py` is still useful where Node is missing, where
there is no network, or where a user wants an always-on rule or an Ollama prompt. Users who switch from one to the
other should not end up with two copies of the skill, or with their own configuration removed.

## Verification
`tests/test_installer_legacy_migration.py` (17 tests) checks the following, using a fake home and project folder:
- The help text has the recommended `npx skills add` command, says "optional alternative", lists offline, Node.js,
  always-on rule, Modelfile and Ollama, and does not say obsolete or deprecated. `install.SOURCE` is
  `skills/caveman-comments` and `skill/` is gone.
- In user and project scope, a foreign copy of the skill in the target spot makes install refuse, with the file tree
  unchanged. Uninstall leaves it byte for byte. A linked skill folder in user scope is refused by both.
- A foreign copy in `~/.agents/skills` or a project's `.agents/skills` is named when installing for `claude`, and
  is untouched after uninstall. No such note appears for copies that `install.py` made itself.
- An install aged to look like an earlier build has older skill text, older rule text, an extra skill file, and an
  older marked part in `AGENTS.md` or `GEMINI.md`. Uninstall removes all of it and restores the user's own text.
  Installing over it updates every file and drops the extra one.
- Installing and then uninstalling all eight agents leaves unrelated settings, rules, skills and notes in the home
  folder unchanged, with no `.install.json` left behind.
- A hand-edited skill file from an earlier install is kept and named, and the rest is removed.
- After `install.py uninstall`, a copy put in the same spot by another tool is the only `caveman-comments` skill.

The full suite passes with no test changed or weakened.

## Limitations
`npx skills add` was not run, because this work was done offline. Its copies were simulated by writing the skill
files into the expected folders without `.install.json`, and its linking by a symlink. Which folders `npx skills add`
writes to for each agent was not checked, so the duplicate note covers only the skills folders listed in
`docs/INSTALL.md`. The "earlier build" installs were simulated by rewriting the record of a current install, not by
running an old release. The transition specification referenced by the task was not available in this worktree. The
work follows the task description.
