# JavaScript, TypeScript and CSS lexer

`scripts/cave/lex/cfamily.py` follows the rule in `ARCHITECTURE.md`: refuse, do not guess.
A refusal raises `LexError` with a line number, and the whole file is skipped.

## JavaScript and TypeScript
Reported: `//` comments (`line`) and `/* */` comments, including `/** */` (`block`).
Not reported: a `#!` first line. Comment marks inside strings, template text and regex literals are not comments;
comments inside `${ }` are. Lines end at LF, CR, U+2028 or U+2029.

Refused:
- An unterminated string, template, regex, block comment or bracket, or a stray closing bracket.
- A `/` that may be a regex or a division:
  - after `}`, `await`, `yield`, `of`, `break`, `continue`, `debugger` or `extends`;
  - where it would be a division but starts a new line;
  - in TypeScript, after `>`.
- JSX. `.jsx` and `.tsx` files are not supported. In JavaScript, a `<` is also refused unless it follows a value
  on the same line, so JSX inside a `.js` file is refused. This also refuses a comparison with `<` at the start of
  a line, and Flow or TypeScript generic arrows in a `.js` file.
- `<!--`, and `-->` at the start of a line (HTML-like comments).
- `</` directly followed by a name or `>`.
- Characters or escapes that are not part of the language.

This is a lexer, not a syntax checker: much invalid code is not refused. TypeScript input is assumed to be a real
`.ts` file; JSX placed in one is not reliably detected.

## CSS
Reported: `/* */` comments only. `//` is not a comment. Marks inside strings, escapes and unquoted `url()` are
not comments.

Refused: an unterminated comment or string, a stray backslash, a NUL, a malformed unquoted `url()`, and `/*`
inside an unquoted `url-prefix()` or `domain()`.
