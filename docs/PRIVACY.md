# Privacy

## Network

The installer makes no network requests, collects no usage data, needs no account and starts no other program. The
skill is two text files.

**Your coding agent is a separate matter.** That agent and its model provider may send your code and comments to their
servers, under their terms. This project does not control that.

## What is stored on your computer

| What | Where | Holds | Removed by |
|---|---|---|---|
| Skill copy | the agent's skills folder | `SKILL.md` and `references/style.md` | uninstall (files you edited or added stay) |
| `.install.json` | the skill folder | which files and folders the installer made, for which agents, and hashes of them | uninstall |
| Always-on rule or prompt files | the agent's config files, or `.caveman-comments` | the rule text; in user scope the rule holds the **full path** to the skill | uninstall (text you edited stays) |

A project install writes paths relative to the project. `.caveman.json` is a file you write yourself; the installer
does not create or remove it.

## Reports

Do not paste secrets or private code into issues or security reports. Use a small made-up example.
