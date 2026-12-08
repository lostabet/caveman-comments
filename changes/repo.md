# Safe file reads and writes inside a project

## What
Added `repo.read` and `repo.write`, which refuse path traversal, links, non-regular and oversized files, git-ignored, vendored, build and generated files, and replace a file atomically only if it has not changed.

## Why
Comment edits must never reach outside the project, touch files the user does not own by hand, overwrite newer work, or change a file's permissions.

## Verification
`tests/test_repo.py` has tests for each boundary rule, including real git repositories (nested, submodule, tracked-but-ignored, odd file names), a check that `.git` is unchanged and a configured `core.fsmonitor` program is not run, late edits just before the replace, and failures that must leave no temporary file. Tests ran on Linux only. The path walk used where directory handles are missing was exercised on Linux by switching them off.

## Limitations
- Not tested on Windows or macOS.
- A change made between the last comparison and the rename is overwritten.
- Extended attributes and ACLs are not copied where Python has no calls for them (such as macOS).
- Only the owner-restore call is tested, not a real change of owner.
- A generated marker outside a comment (for example in a docstring) is not seen.
- Files in unknown languages are refused.
- If an enclosing git repository ignores the project folder, every file in it is refused.
- A killed process can leave a `.caveman-*.tmp` file beside the target.
