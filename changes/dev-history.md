# Development history page

## What
Added `DEVELOPMENT_HISTORY.md`, which explains the earlier engine, where the requirements were misunderstood, what testing and a reference comparison showed, and why the two-file skill became the product. The README and `docs/ARCHITECTURE.md` link to it.

## Why
The reasons for replacing the engine were recorded only in short notes. The history keeps the lessons without putting old features in front of new users.

## Verification
Tests in `tests/test_dev_history.py` check that the page covers those topics, states what is not part of this release, sends new users to the README first, is linked from the README (once, under "More") and the architecture page, and holds no email address, home-directory path or key-like text. The existing documentation tests check its local links. The account was compared by hand with the `archive/engine-v1` history, documents and change records.

## Limitations
The page is an interpretation of the repository's records. No measured comparison of model output between the two designs is recorded, and the page says so. Line counts are approximate. The page names the `archive/engine-v1` branch, so readers of a published repository can browse it only if that branch is published too. The existing documentation tests reject certain old file, flag and setting names in current documents, so the page describes those features in words.
