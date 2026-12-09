# Document the Ug reader convention

## What
The README, `docs/LANGUAGE.md` and the website now explain that Ug means YOU, the person reading the comment, with the exact phrases "Ug run" (You run), "Ug check" (You check) and "Ug no touch" (Do not touch), and that Ug is not the AI's name or a narrator. `docs/LANGUAGE.md` now describes the three-paragraph creative instruction set and no longer carries the removed how-to-write rules and example table.

## Why
The skill files were reset to three creative paragraphs, one of which defines Ug. The user-facing docs still described the older rule list and examples, which contradicted the skill.

## Verification
`tests/test_docs_ug_convention.py` checks the Ug meaning and phrases in all three docs, that they match the skill text, and that the removed language rules are gone from `docs/LANGUAGE.md`. The full verify run passed with the existing README and website tests unchanged.

## Limitations
The docs describe an instruction to a model. Nothing enforces that an agent uses Ug correctly. The README's hand-written sample comments were left as they were.
