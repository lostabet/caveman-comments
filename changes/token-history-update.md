# QA recalibration and owner role

## What
It adds the owner's role as AI Training and Development Manager to the development history, with the distinction between technical accuracy and faithful preservation, and the QA history gains a Phase 4 with the paired rate limiter findings and the lesson that agreement is not evidence of correctness. This change also added token consumption statistics to the development history; they have since been redacted (see `docs-token-redaction`).

## Why
The QA standard needed to be written down: a comment can match the code and still lose the message, and only a person reading both texts caught that.

## Verification
`tests/test_token_history_update.py` checks that the role and the accuracy versus preservation distinction are present, that every Phase 4 grade and the lesson are present, that the token section carries the editorial correction and no consumption figures, and that the pages hold no mail, home path, key or private tooling name. The full suite passed.

## Limitations
Phase 4 covers one pair of runs on one file.
