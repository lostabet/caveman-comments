I wrote `backup_rotate.py` and tested it on a folder of fake backups. Everything worked as intended.

**What it does**
- It handles files named `<prefix>-YYYYMMDD-HHMM.tar.gz`. It keeps the newest backup of each of the last 7 days, the last 4 ISO weeks and the last 6 months, and deletes the rest. In each case the count includes the current day, week or month.
- Each prefix (such as `db` or `web`) is rotated on its own, so lots of backups for one prefix can't push out another prefix's daily copy.
- It never deletes:
  - files that don't match the name pattern;
  - names that match but have an impossible date like `20261399` (it prints a warning);
  - folders or symlinks;
  - backups dated in the future.
- **Options:**
  - `--dry-run` only prints `would delete: ...`.
  - `-v` also shows what is kept and why.
  - `--now` sets a fixed reference time, which I used to make the tests repeatable.
- **Exit codes:** `0` for success, `2` for bad arguments or a missing/unreadable folder (the same code argparse uses), and `3` if any delete failed. When one delete fails it still tries all the others first.

**Test results** (folder `test_backups/`, reference time 2026-12-10 12:00)
- **Setup:** 640 `db`/`web` backups going back to March, plus junk files, a bad-date name, a future-dated file and a folder named like a backup.
- **Dry run:** listed 615 files to delete and deleted nothing. The kept set was right: one backup per day for Dec 4–10, the newest of weeks W47–W50, and the newest of each month from July to December.
- **Real run:** deleted those 615 files and left 26 backups plus all the files that don't match the pattern. Running it a second time deleted nothing.
- **Bad arguments:** an unknown flag, a folder that doesn't exist and `--now 2026-13-01` all exited with `2`.
- **Failed delete:** with the folder made read-only, the delete failed with "Permission denied" and exit code `3`. After restoring write permission it worked and exited `0`.

**Choices you may want to change**
- The date and time in the file name are treated as local time. The file's modification time is ignored.
- A bare `--now YYYY-MM-DD` means the end of that day.

All comments in the script are written in caveman style, because the project's `caveman-comments` skill requires it.

`test_backups/` is still in the project folder and isn't tracked by git. Delete it with `rm -rf test_backups` if you don't need it, and nothing has been committed.