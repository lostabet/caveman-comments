# Existing comments: convert

Old comments may be rewritten in place. **No record of the old text is kept**, and `restore` cannot bring it back.

- Rewrite only when the user asks, in the files or folders they mean. Doing other work in a file is not a request to
  convert it.
- Follow [rewrite](rewrite.md). Always preview with `--dry-run`.
- Before a large run, tell the user that version control is the only way back. If the files are untracked or have
  uncommitted changes, ask before going on, or suggest `preserve`.
- Do not commit unless asked.

Records made earlier under `preserve` are not removed by switching to `convert`. A comment rewritten now gets no new
record, and an older record for it may then report a conflict on `restore`.
