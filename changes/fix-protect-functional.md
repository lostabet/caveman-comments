# Protect more comments that tools act on

## What
Notebook cell marks, PowerShell script info, Sprockets directives, SQL migration marks, boot script headers, bundler comments and blog cut marks are now protected from rewriting.

- Notebook source files (Python and SQL): `Databricks notebook source`, `COMMAND ----------`, `MAGIC`, `DBTITLE`,
  the matching `Fabric`/`Synapse` cell marks, and the Python `jupyter:` header.
- PowerShell: `PSScriptInfo` and its `.KEY` lines; help keywords now match in any letter case.
- Sprockets and similar: a `=` directive on any line of a block comment, not only at its start.
- SQL: `!Ups`, `!Downs`, `Up Migration`, `Down Migration` and related migration tool headers.
- Shell: the whole run of an init script header (`chkconfig:`, `description:`, `processname:`, `pidfile:`).
- JavaScript: `turbopack...`, `rspack...` and `rolldown...` magic comments.
- HTML: `<!--more Read on-->`, `noteaser`, `break`, `pagebreak`.

## Why
A review found that these comments could be rewritten, which would change what a tool does with the file.

## Verification
`tests/test_fix_protect_functional.py` covers each form, shows that nearby ordinary prose stays eligible, and shows
that `edit.apply` refuses to change the marks. The full verify run passes.

## Limitations
- The rules are text heuristics that lean to protecting, so some ordinary comments are now kept: a line starting with
  `=`, a shell comment run that starts a line with `description:`, or a SQL comment that is only `up` or `down`.
- Prose inside a notebook markdown cell that carries no `MAGIC` prefix is still eligible.
- The tools named were not run; the forms come from the review and from knowledge of their syntax.
- `.sql` files that use `#` lines are still skipped by the SQL lexer, and signed PowerShell scripts are still skipped.
