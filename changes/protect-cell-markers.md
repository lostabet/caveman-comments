# Keep titled notebook cell markers

## What
Python comments that start with `%%`, such as `# %% Load data` or `#  %%% Sub step`, are now protected: `scan` does
not list them and `apply` refuses to change them.

## Why
Jupytext, Spyder and VS Code use `%%` comments to split a Python file into cells. A bare `#%%` was already kept, but a
marker with a space after the `#` and a title was eligible, so a rewrite could drop the `%%` and merge two cells.

## Verification
The new tests in `tests/test_protect_cell_markers.py` were run before the fix and showed `protect.reason` returning
`None` for `# %% Load data` and `#  %%% Sub step`. With the fix the full test suite passes. The tests cover titled,
bare and indented markers, a marker after code, ordinary comments next to a marker (still eligible), `%%` or `%s` later
in a line (still eligible), `edit.apply` refusing both to change a marker and to turn prose into one, and `scan`
leaving markers out. No test ran Jupytext, Spyder or VS Code.

## Limitations
- Because the whole comment is kept, a marker's title is never rewritten and its words are not checked.
- A Python comment that is only talking about `%%` but starts with it is kept too.
- The rule is for Python only.
- From reading `store.py` and `edit.py` (not tested): if an earlier version rewrote a titled marker under `preserve`
  and dropped the `%%`, `restore` would now report a conflict for it, because putting `%%` back counts as adding a
  directive. The original text stays in `.caveman/originals.json` and can be copied back by hand.
