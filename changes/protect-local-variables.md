# Keep Emacs Local Variables blocks

## What
Comments from an Emacs `Local Variables:` line to its `End:` line are now protected, or to the end of the file if `End:` is missing.

## Why
Setting lines such as `eval: turn on the long line mode` could be offered for rewriting, and so could the two marker lines. Changing them would break the editor settings.

The block markers were only looked for on the first line of each comment, so a block written inside one multi-line comment could not be found. All lines are now checked, for every begin/end block rule. A comment that holds any part of a block is kept whole.

## Verification
`tests/test_protect_local_variables.py` covers shell, Lua, CSS and JavaScript: runs of one-line comments (CSS uses one-line `/* */` comments), one multi-line block comment in Lua, CSS and JavaScript (shell has none), comments before and after the block, a missing `End:`, lower-case and longer prose that stays eligible, and refusal by `edit.apply`. The tests were run and seen to fail before the change; the full verify run passes with it. Behaviour inside Emacs itself was not tested.

## Limitations
- Marker lines must be exactly `Local Variables:` and `End:`, case included, after comment signs and space are removed. Other spellings or trailing text that Emacs may accept are not recognised.
- Emacs reads this block only near the end of a file. The rule does not check position, so a lone `Local Variables:` heading anywhere protects every later comment.
- The other begin/end blocks now also see markers on later lines of a block comment. So more comments may be protected after such a start marker, and fewer after such an end marker.
