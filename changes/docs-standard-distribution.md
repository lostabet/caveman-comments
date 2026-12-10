# Standard distribution in the docs, website and compatibility matrix

## What
The README, `docs/INSTALL.md` and the website now lead with `npx skills add lostabet/caveman-comments` and document every
other install method as a real choice: the Claude Code plugin, a manual copy into a host's skills folder, the optional
`install.py`, version-specific release downloads, offline installs and `git clone`, with updates and removal for each.
`docs/COMPATIBILITY.md` has a host and operating system matrix, `site/CNAME` names `caveman-comments.lostabet.dev`, and
`DEVELOPMENT_HISTORY.md` adds roles 29 to 33 and credits Nate for the distribution direction.

- `README.md`: new "Quick install" and "Other ways to install" (method table, plugin, manual, `install.py`, specific
  version, offline), "Updates and removal" per method, an agent summary that separates expected from tested, and a note
  on install methods not yet tried live.
- `docs/INSTALL.md`: method overview table, then a part for each method; a manual-install table of user and project
  skills folders for each agent; an updates and removal table; known limitations; help and feedback links. The existing
  `install.py` reference is unchanged.
- `docs/COMPATIBILITY.md`: matrix of Claude Code, OpenAI Codex, Google Antigravity, GitHub Copilot, Cursor, Windsurf
  (Devin Desktop), Gemini CLI, OpenCode and Ollama/generic tools across Linux, WSL, macOS and Windows, each cell
  Verified, Expected, Host-limited or Untested, with notes and a status table per install method.
- `docs/ARCHITECTURE.md`: a "Distribution" part explaining that every method delivers the one skill folder, why the
  standard tool comes first and the others stay, and what `site/CNAME` is for.
- `CONTRIBUTING.md`: rules to keep every method documented, update the four central documents together, mark a host
  verified only with a recorded live session, and leave the domain to the owner.
- `site/index.html` and `site/style.css`: quick install first, other ways, `install.py` as optional, updates and
  removal, a compatibility section with the same matrix, and a note on untested install methods.
- `site/CNAME`: `caveman-comments.lostabet.dev`.
- `DEVELOPMENT_HISTORY.md`: roles 1 to 28 kept as they were; a new table for roles 29 to 33 (Director of Evidence
  Preservation, Independent Verification and Accountability Officer, Director of Community Relations, Director of
  Software Distribution, Standards and Interoperability Officer); a "Distribution: what Nate contributed" list; a new
  part, "The distribution requirements failure"; and a seventh lesson.
- `tests/test_website.py`: the site folder listing now expects `CNAME` beside the two page files. It is still an exact
  list.

## Why
For most of the work toward `0.1.0-alpha.1` the only documented way in was a project-specific installer. The owner
identified that as a distribution requirements failure, required the industry-standard install, required that users
keep their choice of method, and set a broader distribution strategy with one central place to start. The docs and the
site had to say all of that, and say honestly which hosts and platforms have been tried.

## Verification
`tests/test_docs_standard_distribution.py` checks that `site/CNAME` holds just the domain; that the README puts
`npx skills add` before any `install.py` line and names every method; that `docs/INSTALL.md` has a part per method; that
the plugin command matches `.claude-plugin/marketplace.json`; that the manual-install folders equal the ones
`install.py` uses for each agent in user and project scope; that the compatibility matrix has the nine hosts and four
systems, uses only the four labels, marks only Claude Code as verified, and matches the table on the website; that the
history keeps the 28 earlier roles, adds the five new ones in order with reasons, and credits Nate; and that none of the
changed documents leaks private details. The full suite passes.

## Limitations
- `npx skills add`, the Claude Code plugin, release downloads and installs on macOS and native Windows were not run;
  the documents say so. The commands for updating and removing with `npx skills add` and the plugin point to those
  tools' own help and menus instead of naming subcommands that were not checked.
- No `v0.1.0-alpha.1` release is published yet; the archive URL is described as available once it is.
- `site/CNAME` is in the repository only. The DNS records and the GitHub Pages custom-domain setting were not changed,
  and the Pages workflow was not edited; with an Actions-based Pages deployment the domain is set in the repository
  settings, which is for the owner to do.
- OpenCode was not researched; it is listed as untested.
- `CLAUDE.md` was not edited: the project rules for this work forbid it.
