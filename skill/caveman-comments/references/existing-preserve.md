# Existing comments: preserve

Old comments may be rewritten, and each original is recorded in `.caveman/originals.json` under the project root.
The folder hides itself from git, so records stay on this machine and do not travel with a clone. Version control is
not needed.

- Rewrite only when the user asks, in the files or folders they mean, by following [rewrite](rewrite.md). A hand
  edit makes no record.
- Do not read, edit or copy the record files yourself. Use the commands.

## Commands

    python3 SKILL_DIR/scripts/caveman.py --root PROJECT status
    python3 SKILL_DIR/scripts/caveman.py --root PROJECT restore PATH
    python3 SKILL_DIR/scripts/caveman.py --root PROJECT retire PATH
    python3 SKILL_DIR/scripts/caveman.py --root PROJECT purge PATH

- `status` counts records per file.
- `restore` puts originals back, then marks those records retired.
- `retire` keeps the record but stops it being restored.
- `purge` deletes records. The originals are then gone for good.

`restore`, `retire` and `purge` also take `--id ID` (repeatable); `apply` and `restore` print ids. **With no path and
no id they act on all records**, without asking. Run them only when the user asks, with the narrowest path or id.

Exit code `2` with `no record and no such path` or `no record has this id` on stderr means a target matched nothing,
and nothing at all was changed, not even for the good targets. Check the name against `status` and run again; do not
drop the target to act on more. A deleted or renamed file can still be named by its old path while it has records. A
path that exists but has no records is not an error: the printed list is just empty, so read it.

## Conflicts

`restore` changes a comment only if it still reads as the tool left it and the code near it still matches. One
conflict means nothing at all is restored. Show the user the conflicts, then restore a narrower set, or retire the
stale record if they agree. Do not paste old text back by hand.

## When your code change makes a rewritten comment false

Correct it with your normal editor and tell the user. Its original is now stale too, so suggest retiring that record
(by id if known; by path retires every record in the file).
