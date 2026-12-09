# Recalibrate the skill: simpler words, same message

## What
The skill text now says the core rule: simplify the language without changing the message. It requires keeping full meaning, intent, and imperatives, with a worked contrast (`Use a monotonic clock.` becomes `Use a clock that no go in reverse.`, not `Clock that no go in reverse.`). It prefers swapping one complex word for several simple ones over dropping meaning for brevity. It bans forced prehistoric props (rock, cave, fire, meat, cave people) when plain words such as cache, thread, CPU, clock, and lock are clearer, with Good and Bad examples.

## Why
Short comments that dropped the instruction part (for example the order to use something) misled readers. Forced cave props made comments harder to read, not easier.

## Verification
New tests in `tests/test_skill_clarity_recalibration.py` check that both skill files state the core rule, the meaning-preservation requirement, the exact contrast, the simple-words-over-brevity rule, and the anti-prop rule. The full verify run passed.

## Limitations
This is guidance for the model. Tests check the text is present, not how any model follows it.
