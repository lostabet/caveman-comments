# Preserve, restore, retire and purge original comments

## What
Added `store`: comment edits can keep their original text in local records (`.caveman/originals.json`) and be
restored, retired or purged later, with or without git.

## Why
Converting existing comments must be reversible without relying on version control and without overwriting work done
since the conversion.

## Verification
`tests/test_store.py` showed on Linux:
- restore returns the exact original bytes for each supported language, and keeps a BOM and mixed line endings;
- unrelated edits survive a restore; a changed, missing or duplicated target is reported as a conflict and no file
  changes; a failed write or record save puts written files back;
- forged records cannot add code, directives or markers;
- damaged, hand-edited, wrongly permissioned or linked record files and a symlinked `.caveman` are refused;
- records are mode 0600 even under an open umask, and `.caveman/.gitignore` is `*`;
- preserve and restore work with an empty `PATH`.

## Limitations
- Nothing calls `store` yet; the command line is separate work.
- A change to nearby code, a renamed file, or an edited converted comment makes a conflict. One conflict stops the
  whole `restore` call until it is narrowed or the stale record is retired.
- The checksum finds damage and hand edits, not deliberate forgery by someone who can write the file.
- Owner and mode checks are POSIX only. Windows and macOS were not tested.
- If the process is killed between writing a file and saving the records, the affected records report conflicts and
  need to be retired.
- A `.caveman` folder on a filesystem that cannot hold mode 0600 is refused.
- `purge` removes records from the file; it is not a secure erase.
