# Privacy

## Network

The installer and the bundled scripts make no network requests, collect no usage data and need no account.

They do start these local programs when they are present: `git` (read-only questions about which files are ignored or
changed, and the last committed version of a file), and `node --check`, `bash -n`, `bash --pretty-print -n` or `luac -p`
(parse-only checks on a temporary copy of a file being rewritten). The hooks tell `git` not to fetch missing objects; an older `git` may not
honour that in a partial clone.

**Your coding agent is a separate matter.** The skill is instructions and tools used by an agent you chose. That agent
and its model provider may send your code, comments and the tool's output to their servers, under their terms. This
project does not control that.

## What is stored on your computer

| What | Where | Holds | Removed by |
|---|---|---|---|
| Skill copy and `variant.json` | the agent's skills folder | the skill and your chosen variant | uninstall (files you edited or added stay) |
| `.install.json` | the skill folder | which files and folders the installer made, for which agents, and hashes of the hook entries | uninstall |
| `.originals/`, only if a hook config already existed | the skill folder | a copy of that config as it was, **including any keys or tokens in it** | uninstall (a copy you edited stays) |
| Instructions and hook entries | the agent's config files | the rules text; hook commands with **full paths on your computer** | uninstall |
| Preservation records, only under `preserve` | `<project>/.caveman/` | file names, original and new comment text, hashes of nearby code | `caveman.py purge` |
| Hook state, only with hooks | see [HOOKS.md](HOOKS.md#state) | file names, hashes, flagged words | after 14 days, at a later session start; or delete the folder |

Do not commit hook config files made by a project install. `.caveman/` carries its own ignore file so that git does not
pick it up, but other tools that copy a folder will copy it, including the original comment text. `purge` removes
records from the file; it is not a secure erase.

## Reports

Do not paste secrets or private code into issues or security reports. Use a small made-up example.
