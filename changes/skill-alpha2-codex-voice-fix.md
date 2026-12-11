# Make the caveman voice and thorough documentation equal, mandatory goals in a self-sufficient SKILL.md

## What
`SKILL.md` now opens with a mandatory completion contract: thorough documentation and the entertaining caveman voice are equal goals, the skill applies automatically to any new, modified or refactored code, it lists everything that must be documented, and the agent must reread its new or changed source and fix gaps before reporting completion. The old priority order that ranked the caveman voice fourth is gone, prehistoric imagery is now allowed but never forced, and `SKILL.md` carries its own caveman grammar mechanics, an explicit "Ug means YOU" rule, and worked samples in Python, Go and shell. The "Enough" samples in `references/style.md` were rewritten in real caveman voice, with a new CSS sample.

Details:
- Front matter `description` now says the skill is for all normal coding work, even when nobody mentions comments, and that documentation and voice are equally mandatory.
- New `## Completion contract (mandatory)` section before `## Scope (strict)`: two equal goals, auto-apply, a list of what to document (modules, functions, inputs, outputs, side effects, failure modes, state, constants and units, algorithms, rationale, configuration, dependencies, assumptions, recovery, maintenance, HTML/CSS/shell needs), self-inspection before completion, and no quotas or "self-documenting" excuses.
- `### Priority order` replaced by `### Two equal goals` in both skill files.
- `### Plain words over props` replaced by `### Prehistoric imagery: allowed, never forced`: imagery is neither required nor banned; the one hard rule is that a prop never replaces the real technical name.
- New `### Caveman grammar` (mechanics with examples) and a "Ug means YOU" sentence in `### Who is Ug`.
- New `## Samples` in `SKILL.md`: a wrong/wrong/right comment trio, a rendezvous-hashing `pick_shard()` in Python, a lock-file `acquireLock()` with stale-lock recovery and a documented race in Go, and a deploy-switch shell header with exit codes, a destructive step and rollback. None reuse an acceptance fixture.
- New `## When to read references/style.md` names which section of the reference to read and when.
- `references/style.md`: new "Caveman grammar in action" plain-versus-caveman pairs, a fine-imagery sample, and caveman-voiced "Enough" samples for Python, JavaScript, C, shell and CSS.
- README, `docs/LANGUAGE.md` and the website now describe two equal goals instead of the ranked list, and the website's style-guide quotes were updated to the new lines.

## Why
In the alpha.2 candidate acceptance run, agents (Codex most of all) wrote plain formal English comments and thin docs on ordinary edits. The skill gave them two outs: a priority list that put the caveman voice last, which read as permission to drop it, and the key samples sat only in `style.md`, which agents often never open. The owner's alpha.2 decision is that both goals are mandatory and equal, that imagery is permitted rather than near-banned, and that `SKILL.md` must work on its own.

## Verification
- `verify.sh` ends with `VERIFY PASSED`.
- New `tests/test_skill_alpha2_codex_voice_fix.py` checks the contract text and its place before Scope; that both goals are named as equal and both ways to fail are stated; that no ranked list survives in either skill file; the auto-apply, self-inspection and no-excuse wording; the description; the grammar mechanics, the Ug rule and the imagery rule; that `SKILL.md` has Python, Go and shell samples that are not acceptance fixtures; that every Ug in those samples gives an instruction; and that each "Enough" sample in `style.md` has caveman shape (a question used as a condition, a blunt negation, no formal-English tells) and that the Python ones compile. It runs the Python `pick_shard()` sample and confirms its docstring claims: the same result for str and bytes and for any list order, only keys of a removed shard move, and an empty list raises `ValueError`. It also checks that each style.md section named in `SKILL.md` exists.
- `tests/test_skill_text.py` gained checks for the description, the completion contract labels, the equal goals and self-sufficiency.
- Existing tests that encoded the old rules were updated to the new contract rather than deleted: the ranked-order checks in `test_skill_documentation_first.py` and `test_docs_documentation_first.py` now check for two equal goals and that no ranked line returns; the heading anchors in `test_skill_alpha2_consistency_fix.py` and `test_skills_standard_packaging.py` follow the renamed `### Two equal goals`; and the props rule check now asserts "allowed, never forced" and that a prop never replaces the real name.

## Limitations
- No live agent run was made against the new text. Whether Codex, Claude or other agents now keep the caveman voice and document fully on ordinary edits is untested until the next acceptance run.
- The Go and shell samples in `SKILL.md` are checked for content only; they are not compiled or run here (no Go toolchain is assumed).
- The caveman-shape test for `style.md` is a heuristic: it catches a slide back to plain English, but it cannot judge whether a sample is funny.
