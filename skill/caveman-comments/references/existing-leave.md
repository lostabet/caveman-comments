# Existing comments: leave

The default. Comments that were already there are not restyled.

- Do not rewrite, shorten, move or delete them for style, by hand or with the tool.
- `apply` refuses under this setting, with or without `--dry-run`. That is intended. Do not change the config to get
  past it.
- `scan` and `check` still work and only report.
- New comments you write are caveman. You may go on editing the ones you wrote in this task.

## When your code change makes an old comment false

A false comment is a bug. Correct what became false as part of the code change, keep the rest of the comment as it
was, and tell the user. This is upkeep, not a chance to restyle.

## When the user asks to convert old comments

Explain that `existing` is `leave`, and that `convert` (no record) or `preserve` (originals kept, can be restored)
in `.caveman.json` allows it. Let the user choose:

    {"existing": "preserve"}

Add the key to an existing `.caveman.json`; keep its other keys.

Records made earlier under `preserve` can still be restored, retired or purged: see
[preserve](existing-preserve.md).
