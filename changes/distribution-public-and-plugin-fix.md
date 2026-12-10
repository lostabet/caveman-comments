# Public install status and plugin packaging

## What
The install guide and compatibility page now label every install method and source as Verified, Failed, Expected or
Untested, add a credential-free HTTPS form of the Claude Code plugin install, and state that the plugin cache holds the
whole repository; the marketplace entry now carries the same homepage, repository and keywords as `plugin.json`.

- `.claude-plugin/marketplace.json`: the plugin entry gained `homepage`, `repository` and `keywords`, matching
  `plugin.json`, so the marketplace listing and the installed plugin describe the same thing. `"source": "./"` and the
  single skill path `./skills/caveman-comments` are unchanged.
- `docs/INSTALL.md`: the method table's last column is now a status with the shared labels; the stale "not yet"
  entries for `npx skills add` and the plugin were replaced by what the recorded logs show. New section "Public install
  without credentials" with the HTTPS plugin command `/plugin marketplace add https://github.com/lostabet/caveman-comments.git`.
  The plugin section explains why the source stays the repository root and what that copies into the cache.
- `docs/COMPATIBILITY.md`: the "By install method" table has a separate Status column. New section "Install methods
  from the public repository" with a Verified / Failed / Expected / Untested row for each method and source, including
  the plugin on a machine without a GitHub SSH key (Untested) and the Gemini CLI live session (Failed).
- `tests/test_distribution_public_and_plugin_fix.py`: offline tests for the manifests (no duplicate keys, entry and
  `plugin.json` in sync, versions equal to `SKILL.md`, HTTPS links only, source and skill path resolve to the canonical
  folder), for `install.py` run in an isolated interpreter from an unpacked copy with no `.git` (user scope for four
  agents, project scope, dry run, the Ollama prompt), for a manual copy, and for the status labels in both documents.

## Why
The guide still said `npx skills add` and the plugin were "not yet" tested, although runs from GitHub were recorded,
and it did not say what a person without this machine's SSH key should do: the recorded plugin install cloned over SSH.
The plugin's packaging scope was also undocumented.

Narrowing the plugin source to `skills/caveman-comments/` was considered and rejected: it would need a plugin manifest
inside the skill folder, which must stay a plain, host-neutral Agent Skills folder for `npx skills add`, `install.py`
and manual installs. Claude Code offers no ignore list for a relative plugin source that this project could test
offline, so the whole-repository cache is documented as a limitation instead.

## Verification
`verify.sh` passed with the new tests and all existing tests unchanged. The new tests run `install.py` from a copy that
contains only `skills/`, `.claude-plugin/` and `install.py`, and check that the installed skill files are byte-identical
to the folder the plugin manifests point at and that uninstall leaves the fake home and project empty.

No live install or session was run for this change. The statuses in the documents come from the logs already in
`docs/qa/standard-distribution/`.

## Limitations
- The added marketplace fields were not checked with `claude plugin validate` or a live plugin install after this
  change; they are fields the plugin manifest already uses.
- The HTTPS plugin form, a plugin install on a machine without a GitHub SSH key, a user-scope `npx skills add` from
  GitHub, a release archive install and any live session after a GitHub install remain untested.
- The plugin cache still holds the whole repository.
- The manifests still say `0.1.0-alpha.1`; the version bump belongs to the release step.
