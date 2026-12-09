# Two live tests: generation and translation

## What
Ran both live tests on `rate_limiter.py` and recorded them in docs/COMPATIBILITY.md and docs/QA_HISTORY.md. Test A gave bare code and did not mention the style. Test B asked for a rewrite of fixed normal comments.

## Why
The two tests answer different questions (automatic switch-on and voice, against survival of every message) and must not be mixed.

## Verification
Parse trees of both outputs equal the original. The original comments were read against the code; one inherited inaccuracy (up to 1 ms sleep past the deadline) is noted.

## Limitations
One session per test, one file, one host, one model. Test A's input kept one comment by mistake of the test setup. Test B was compared by reading, not by script.
