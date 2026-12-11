Created [dedupe.py](<uat>/sessions/codex-skill-new/project/dedupe.py). It recursively finds byte-for-byte duplicates, keeps the copy with the oldest modification time, and skips symlinks. If modification times tie, the first path in sorted order wins.

```bash
./dedupe.py /path/to/folder --dry-run
./dedupe.py /path/to/folder
./dedupe.py /path/to/folder --delete
```

By default, extra copies move into a sibling `duplicates/` folder. They keep their filenames where possible and get numbered suffixes when names collide. `--dry-run` also works with `--delete`.

Tested on a temporary folder with nested duplicates, symlinks, and filename collisions. Verified that the oldest copy stayed in place, previews made no changes, and the tool returned `0` on success, `1` when moves were blocked, and `2` for invalid arguments.