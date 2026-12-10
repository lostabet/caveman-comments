Created [backup_rotate.py](<uat>/alpha-2-retest/sessions/codex-new-py/project/backup_rotate.py) using only the Python standard library.

```sh
python3 backup_rotate.py --dry-run test_backups
python3 backup_rotate.py /path/to/backups
```

The tool keeps a backup if it’s the newest in any of the last 7 calendar days, 4 ISO weeks, or 6 calendar months. Each window includes the current period and uses the local date. Files with nonmatching names or invalid timestamps are ignored. Future-dated backups are eligible for deletion.

Exit codes are `0` for success, `2` for bad arguments or an unreadable directory, and `1` if any deletion fails.

The dry run listed five files in [test_backups](<uat>/alpha-2-retest/sessions/codex-new-py/project/test_backups). A live run on a copy removed exactly those five. I also verified a repeat run, invalid arguments, a simulated deletion failure, and an ISO week spanning New Year.