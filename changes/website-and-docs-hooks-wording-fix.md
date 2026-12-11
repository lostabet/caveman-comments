# Say directly that the context hooks are built in and active automatically

## What

- `site/index.html`: the "What it is" paragraph (plain and caveman copy) no longer says "Where the host supports
  them, optional context-injection hooks". It now says the context-injection hooks are built in, are active
  automatically in Claude Code once installed through the plugin or `install.py --agent claude --hooks`, and that
  Codex and other agents rely on `SKILL.md` and the always-on rule because their plugins cannot bring hooks. The
  plugin install method, the `install.py` hooks note, the alpha.2 timeline entry and the meta description use the
  same wording.
- `README.md`, `docs/ENFORCEMENT_GATE.md`, `docs/INSTALL.md` and `docs/ARCHITECTURE.md`: "optional context hooks"
  became "built-in context hooks", with the same host-support statement.
- `tests/test_website_alpha2_copy_and_voice_fix.py`: three asserted strings updated to the new page wording (same
  checks, new text).
- New `tests/test_website_and_docs_hooks_wording_fix.py`: checks the old wording is gone from the page and docs,
  the new wording is present in both page voices and in README and the enforcement gate, and the true limits are
  still stated (`--hooks` is off unless given; Codex setup stays manual).

## Why

"Optional ... where the host supports them" made the hooks sound like an uncertain extra. They ship with the
product and run on their own in Claude Code, so the copy should say so plainly while staying accurate about hosts
that cannot load plugin hooks.

## Verification

`verify.sh` ended with `VERIFY PASSED`, including the new test file and the updated existing website test.

## Limitations

Wording only; no behaviour changed. `install.py --hooks` is still opt-in, and the Codex hook setup is still manual
and not live-tested. The deferred structural checker (`PostToolUse`/`Stop`) is still described as optional and
deferred in `docs/ENFORCEMENT_GATE.md`, on purpose.
