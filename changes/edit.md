# Safe comment editing

## What
Added `edit.apply`, which replaces comment bodies and refuses any change that breaks a code integrity rule.

## Why
Rewriting comments must never change code, move source lines, or add something a tool would act on.

## Verification
`tests/test_edit.py` has a test group for each of the six integrity rules, each with failing cases, plus a successful
edit in every supported language. The `bash -n` check ran for real. The `node --check` and `luac -p` refusals were
tested only with a stand-in, because neither tool was installed where the tests ran.

## Limitations
- The real `node` and `luac` checkers are untested.
- ES modules and TypeScript get no `node` check.
- The checks lean to refusing: a true rewrite that looks like code or a tool directive is rejected.
- `edit.apply` does not check the caveman word rules; that is `words.check`.
