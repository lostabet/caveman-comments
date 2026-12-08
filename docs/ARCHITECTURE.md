# Architecture

The product is a two-file skill and an installer.

    skill/caveman-comments/
      SKILL.md              what the agent is told: scope, how to write, examples, what to leave alone
      references/style.md   voice and accuracy detail
    install.py              puts the skill and an always-on rule where an agent looks; takes them out again

There is no runtime. After installation, your agent reads the text and writes comments itself. Nothing parses,
checks or rewrites source files.

## Portability

`skill/caveman-comments/` is independent of any agent or model vendor. Its front matter uses only `name`,
`description` and `license`, and its text names no vendor feature. Everything specific to a host lives in
`install.py`.

## How the skill gets used

Hosts load a skill on demand, so the installer also writes a short rule that the host reads in every session. The rule
points at the installed `SKILL.md` and repeats the scope: source-code comments only, everything else in normal
English, off where `.caveman.json` says `"enabled": false`.

Two targets differ: Cursor has no file for user rules, so the rule is printed to be pasted; `generic` cannot read
files, so the whole skill text is written into `SYSTEM.txt` and `Modelfile.system`.

## Installer

Python 3.9+ standard library only. No dependencies, no network, and it starts no other program.

- **Plan, then write.** All changes are worked out first. A refusal means no file is touched. Each file is replaced
  in one step, and a failed write rolls back the earlier ones.
- **Record.** `.install.json` in the skill folder lists the files, rule files, marked parts and folders made, with
  hashes. Update and uninstall change only what still matches.
- **Your files.** In a file you own (`AGENTS.md`, `GEMINI.md`) the rule is one marked part. Other files are made
  whole and are removed whole.
- **Refuse, do not guess.** An unknown file, a hand edit, broken marks or a link inside a project stop the run.

Options and paths: [INSTALL.md](INSTALL.md). Host facts and their sources: [HOSTS.md](HOSTS.md).

## Tests

The tests under `tests/` use `unittest`. They install into temporary home and project folders, check the skill text,
and check that the documents agree with the installer and license data.

## History

An earlier version had lexers, a word checker, host adapters and a bundled dictionary. It is not part of this release
and is kept on the `archive/engine-v1` branch. The full account is in
[DEVELOPMENT_HISTORY.md](../DEVELOPMENT_HISTORY.md).
