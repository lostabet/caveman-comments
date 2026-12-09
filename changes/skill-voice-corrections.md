# Skill voice corrections

## What
The skill now asks for a funny cartoon caveman voice instead of mechanical grammar stripping. Steps 2, 3 and 5 of "How to write caveman comments" are rewritten, Examples A-D are added to the skill text and to the style reference, and the "drop a, an, the" advice is gone. The language doc follows the same rules.

## Why
Stripping small words made comments sound like broken English, not like a cartoon character. The new rules ask for blunt, playful speech and keep the full message, with humor that never invents facts.

## Verification
New tests in `tests/test_skill_voice_corrections.py` check the new rule text, that no grammar-stripping advice remains, that Examples A-D appear in both skill files, and that scope, preservation and leave-alone rules stay. The full verify run passed.

## Limitations
These are model instructions. No program enforces the voice, and no live model run was done for this change.
