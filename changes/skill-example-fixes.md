# Fix contradictory skill examples

## What
SKILL.md now tells the writer to state the full meaning and purpose in plain words, without dropping details or instructions. The backoff, read-write lock, and skip-lines examples are rewritten so each keeps the whole meaning of its original. The matching rows in docs/LANGUAGE.md were updated to agree.

## Why
The old examples dropped details (for example, the exclusive writer access and the word "skip"), which contradicted the core rule to keep the whole message.

## Verification
Added tests/test_skill_example_fixes.py. Updated one phrase check in tests/test_skill_text.py for the new skip-lines example. references/style.md was audited and has no similar contradiction, so it is unchanged. The verify script passes.

## Limitations
None.
