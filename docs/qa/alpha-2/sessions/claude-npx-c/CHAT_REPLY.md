I wrote `ini_get.c`, a `Makefile` and a `sample.ini` to test against. It builds with `-Wall -Wextra -pedantic` and no warnings, and all 18 checks in `make test` pass.

```
make          # build ./ini_get
make test     # run the checks against sample.ini
./ini_get sample.ini database port   # prints 5432
```

**Exit codes**

| Code | Meaning |
|---|---|
| 0 | Value found and printed |
| 1 | Section or key not found |
| 2 | Bad arguments (wrong number, or an empty key); usage goes to stderr |
| 3 | File can't be opened, or a read error happens partway through |

I used 1 for "not found" so `if ./ini_get ...; then` works the same way it does with `grep`. Only the value goes to stdout, so `$(./ini_get ...)` is safe to use in scripts.

**What it handles**
- Lines starting with `;` or `#` are skipped, including when they're indented. Blank lines and lines without `=` are skipped too.
- Spaces are trimmed around keys, values and section names, so `[ logging ]` matches `logging`.
- Values in matching `"..."` or `'...'` lose the quotes, and spaces inside the quotes are kept. In the test, `"  s3cr=t ; #x  "` comes out exactly as written.
- For keys outside any section, pass `""` as the section: `./ini_get sample.ini "" name`.
- A line is split at the first `=`, so values can contain `=`.
- Windows line endings and a UTF-8 BOM at the start of the file both work; I checked them separately.
- If the same section name appears more than once in the file, all of those blocks are searched.

**Choices you may want to change**
- Matching is case-sensitive.
- If a key appears twice, the first one wins.
- There are no inline comments: `port = 5432 ; note` returns `5432 ; note`. I left this out on purpose because `;` and `#` often appear in real values like passwords and URLs. To include them safely, put the value in quotes.
- There are no escape sequences inside quotes.

The code comments are written in the "caveman" style that this project's `caveman-comments` skill requires.