# Strengthen the skill: never drop why, caveats, or purpose for brevity

## What
`SKILL.md` and `references/style.md` now say that faithful preservation keeps why-explanations, operational caveats (for example, `time.sleep` uses real time even with a custom clock), and purpose (for example, the signature stays so mypy still passes). Information is never omitted for brevity, with Good and Bad examples. Both files also say that familiar technical terms may stay when replacing them would reduce clarity, and that more simple words are fine when needed to keep the full message.

## Why
Short comments sometimes kept the instruction but lost the reason, a warning, or the goal. A reader then missed the part that mattered most.

## Verification
New tests in `tests/test_skill_preservation_polish.py` check that both files state the three kinds of kept information, name the examples, reject omission for brevity, and allow familiar terms and extra simple words. The full verify run passed.

## Limitations
This is guidance for the model. Tests check the text is present, not how any model follows it.
