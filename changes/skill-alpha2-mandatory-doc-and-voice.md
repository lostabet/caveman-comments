# Require Ug in every instruction, state every destructive step, and ban opaque slang in SKILL.md

## What
`SKILL.md` now closes the three gaps the Phase 14 retest found, on its own, without relying on `references/style.md`:

- **Destructive boundaries** is a new item in the completion contract: every step that deletes, overwrites, truncates, moves or sends data away for good must say what goes, what stays, the edge cases (future dates, empty input, missing fields, clock jumps, partial failure), whether any undo exists, and how to recover. The self-inspection step now checks for unstated destructive steps too.
- **Ug works both ways.** `### Who is Ug` now says that a sentence instructing the developer must name Ug; a bare command such as "Change here to change pace." (Codex's real line), "you", "we" or a passive line is the wrong shape. A new `### Ug in full sentences` part shows positive, full-sentence Ug samples in Python, JavaScript, HTML and shell, plus one wrong/right pair. The voice goal in the contract and the front-matter description now say the developer is called Ug in every instruction.
- **Five-year-old words, no slang, not shorter.** The contract gains a "Simple words, full story" paragraph: each sentence must be easy for a five-year-old to follow, simple language does not mean short explanations, and opaque slang and idioms ("mean squat", "ballpark") fail the voice goal just as formal English does. The caveman grammar list gains "Plain words, no slang", and both skill files' "Two equal goals" parts say simple does not mean short.
- A new `## Samples` entry, `pruneSessions()` in JavaScript, shows a technically substantive delete: what goes, what stays, two kept edge cases (future `lastSeen`, missing `lastSeen`), no undo, a NaN-safe guard, and why deleting from a `Map` during iteration is safe.
- `## When to read references/style.md` now says the reference is never needed to follow a rule and points at its slang pairs.
- `references/style.md` gains `### No slang, no idioms` (under "Caveman grammar in action"), `## Ug in every instruction` (Python, HTML, shell pairs), and `## Destructive steps: say what goes`.
- `docs/LANGUAGE.md` describes destructive boundaries, the two-way Ug rule, and the no-slang, simple-is-not-short rule.

The two goals stay equal and unranked, prehistoric imagery stays allowed but never forced, and Scope (strict), Leave alone and the `.caveman.json` opt-out are unchanged.

## Why
The Phase 14 retest (commit `610a5e4`) failed on consistency across agents. Codex never used Ug even when it told the developer what to do, because the skill only said when Ug must *not* be used and gave few positive samples. Codex documented a script that deletes backups dated in the future only as "Future dates get no bucket", leaving the delete implicit. Codex also used slang such as "mean squat" that a child or a reader new to English cannot decode. Many agents never open `style.md`, so the rules and samples had to live in `SKILL.md`.

## Verification
- `verify.sh` ends with `VERIFY PASSED`.
- New `tests/test_skill_alpha2_mandatory_doc_and_voice.py` checks: the destructive-boundaries item and its wording; the five-year-old and Ug wording in the voice goal and the description; "simple does not mean short" in the contract and in both "Two equal goals" parts; slang named as failing; the self-check covering deletes, Ug and slang; that no ranking wording returned; that imagery is still neither mandatory nor forbidden; the two-way Ug rule; Ug samples in Python, JavaScript, HTML and shell where every Ug leads an instruction verb and gives a reason; the wrong/right Ug pair; that the Python Ug sample compiles; that the `pruneSessions()` sample states its boundaries and that its code order matches its words (guard before the loop, future and missing `lastSeen` skipped before delete); that the samples carry no slang, no license line and no acceptance fixture; the new `style.md` parts and their pairs; the pointer from `SKILL.md`; that Scope, Leave alone and the opt-out are kept in order; and that no triple double quote breaks the Ollama Modelfile wrapper.
- `tests/test_skill_text.py` gained a check that `SKILL.md` alone carries the destructive-boundary rule, the two-way Ug rule, the Ug samples, the five-year-old and slang rules, and JavaScript, HTML and shell samples.

## Limitations
- No live agent run was made against the new text. Whether Codex now uses Ug for instructions, states every delete and avoids slang is untested until the next acceptance run.
- The JavaScript `pruneSessions()` sample is checked for content and code order only; it is not run (no JavaScript engine is assumed in the offline tests).
- The slang list in the tests is a fixed sample of idioms. It cannot catch every opaque phrase an agent might write, and nothing checks that a comment is funny.
