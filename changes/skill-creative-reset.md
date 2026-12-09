# Skill creative reset

## What
`SKILL.md` and `references/style.md` now carry one fixed three-paragraph creative instruction set: funny cartoon caveman speech with simple, mostly monosyllabic words that keeps the complete meaning and intent; a list of facts that short wording must not drop; and a rule that "Ug" is the reader, addressed when the comment tells them to do something. All older creative rules, examples, and good/bad tables were removed from both files. Scope, frontmatter, the "Leave alone" rules, the existing-comment policy, the `.caveman.json` opt-out, the doc comment rule, and the two-file layout are unchanged.

## Why
The earlier rules had grown into overlapping and sometimes conflicting instructions (props, grammar, personality, phrasing steps, many examples). One short set is easier for any agent to follow.

## Verification
Added `tests/test_skill_creative_reset.py`, which checks the three paragraphs appear exactly, in order, in both files, and that the removed rules and examples are gone. The five older skill test files were updated so they assert the removed text stays removed, while their scope, frontmatter, two-file, link, and "Leave alone" checks are kept. The full suite was run with the project verify script.

## Limitations
The tests check the text of the skill, not how any model follows it. README, site, and docs samples still show earlier example comments; they were not changed here.
