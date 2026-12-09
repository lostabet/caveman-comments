# Token history, QA recalibration and owner role

## What
The development history now separates three sources of usage figures (observed counter readings including 50.5 million, measured session transcript usage, and unavailable ChatGPT usage) and never combines them. It also adds the owner's role as AI Training and Development Manager, and the QA history gains a Phase 4 with the paired rate limiter findings and the lesson that agreement is not evidence of correctness.

## Why
The earlier 44.2 and 48.6 million figures could be read as the total cost of the project. They are Claude's observed usage in VS Code alone. The QA standard also needed to be written down: a comment can match the code and still lose the message, and only a person reading both texts caught that.

## Verification
`tests/test_token_history_update.py` checks that the three sources and the transcript numbers are present, that no combined total is shown, that the role and the accuracy versus preservation distinction are present, that every Phase 4 grade and the lesson are present, and that the pages hold no mail, home path, key or private tooling name. The full suite passed.

## Limitations
The counter readings are reported by the owner and their method is not recorded here. The transcript count leaves out turns still in flight and isolated command line test runs. Phase 4 covers one pair of runs on one file.
