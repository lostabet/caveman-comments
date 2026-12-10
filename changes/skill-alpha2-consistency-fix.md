# Skill consistency fixes for thin docs, Ug misuse, voice swings and props

## What
`SKILL.md` now says how deep documentation must go (file headers, function and method docstrings, constants, error handling, non-obvious logic, inline comments), defines Ug as only the developer reading or maintaining the code and never the CLI or UI end user or narrator, asks for one steady voice per file, and tells the writer to avoid rock, cave, fire and meat props when plain technical words are clearer. `references/style.md` adds right-and-wrong Ug and prop samples and too-thin-versus-enough samples in Python, JavaScript, C and shell.

## Why
Alpha.1 runs showed four recurring problems. Terser agents such as Codex met the Documentation First rules with one-line docstrings, because the skill listed what to cover but not how much was enough. Some agents addressed the CLI or UI end user, or the narrator, as Ug. Voice drifted within a file, between plain English in long docstrings and heavy baby talk in short comments. Stone-age props kept appearing even though plain words were clearer, and the earlier rule against them had been removed. The new rules address each root cause directly, and the samples show what the rules mean without phrase tables an agent could copy.

## Verification
- New `tests/test_skill_alpha2_consistency_fix.py` (16 tests) checks:
  - neither skill file contains three double quotes, so the `install.py --agent ollama` Modelfile output stays valid;
  - the depth section in `SKILL.md` names every area with concrete words, and both files say a one-line docstring that restates the name is not documentation;
  - `style.md` has a too-thin sample and a full SPDX-headed sample in each of Python, JavaScript, C and shell;
  - the Who-is-Ug rule exists under Voice;
  - in every Ug wrong/right pair in `style.md`, the wrong line uses Ug and the right line does not, and one pair is a CLI flag addressed to the end user;
  - the prop rule is in both files, each prop wrong/right pair removes the prop, and the depth samples contain no props;
  - the steady-voice rule is in both files.
- All existing skill text tests still pass unchanged, including the ones that forbid the old `No forced props` wording, `## Examples` headings and example tables.
- `docs/LANGUAGE.md` describes the new Ug, prop, voice and depth rules.
- The verify script passes.

## Limitations
- These tests check the skill text only. They do not show how any model follows it. No new Codex, Claude or other agent run was made for this change.
- New tests went into a dedicated file rather than `tests/test_skill_text.py`, so that parallel workers do not edit the same test file. `test_skill_text.py` is unchanged and still passes.
- The Documentation First text is still duplicated between `SKILL.md` and `references/style.md`, because existing tests require it in both files. The new samples were added to `style.md` alongside it rather than replacing it.
- The Python samples in `style.md` use `'''` docstrings, not `"""`. The Ollama `Modelfile.system` from `install.py` wraps the whole skill in `SYSTEM """ ... """` and refuses text that contains `"""`. A one-line note in `style.md` tells the writer to follow the project's quote style in real code (PEP 257 uses double quotes).
- The `metadata.version` in `SKILL.md` stays `0.1.0-alpha.1`. The release step sets `0.1.0-alpha.2`.
