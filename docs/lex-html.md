# HTML lexer

`scripts/cave/lex/html.py` follows the rule in `ARCHITECTURE.md`: refuse, do not guess.
A refusal raises `LexError` with a line number, and the whole file is skipped.

## Reported
`<!-- -->` comments only, as `block`, including those inside `<template>`, `<svg>` and `<math>`.

Not comments:
- Anything inside a tag, such as a quoted attribute value.
- The text of `script`, `style`, `textarea`, `title`, `xmp`, `iframe`, `noembed`, `noframes` and `plaintext`.
  Comments in JavaScript or CSS embedded in a page are therefore not seen.
- A CDATA section inside `<svg>` or `<math>`.
- A complete Internet Explorer conditional comment, `<!--[if ...]> ... <![endif]-->`. It is left unreported.

## Refused
- An unterminated comment, tag, attribute value, CDATA section or raw text element.
- Malformed comments: `<!-->`, `<!--->`, `--!>`, or `<!--` inside a comment.
- Any other conditional comment form, or `<![` inside a comment.
- Malformed tags: `<`, a quote or a backtick where it does not belong, a missing value after `=`, text stuck to a
  quoted value, `</>`, or `</` followed by a non-letter.
- Any other `<!` construct, a doctype containing `<` or `[`, and CDATA outside `<svg>` or `<math>`.
- Server code: `<%`, and `<?` other than an `<?xml ...?>` first line.
- A `<!--` between template marks in page text: `{{ }}`, `{% %}`, `{# #}`.
- `<noscript>` containing `<!`, `<?`, `<%`, or tags that would end differently with scripting off.
- `<frameset>`; `<svg>` or `<math>` inside `<select>`; a raw text element with markup inside `<select>`
  (`script` and `textarea` excepted).
- Inside `<svg>` or `<math>`: `style`, `script`, `title` and the other raw text names when they contain `<`
  (this includes `<style><![CDATA[ ]]></style>`).
- After markup that leaves it unclear whether `<svg>` or `<math>` rules still apply (an HTML tag such as `<p>`
  inside them, `<foreignObject>` with child tags, a stray end tag): a raw text element containing `<`, CDATA, or
  `plaintext`, until the outer `</svg>` or `</math>`.
- Tags nested more than 200 deep inside `<svg>` or `<math>`.
- A NUL character, or a carriage return with no line feed.

## Limits
This is a tokenizer with a small part of the tree rules, not a full HTML parser: invalid nesting is mostly not
detected. Files must be HTML. Template languages are only partly recognised, by the marks listed above.
Comments that a server or build tool reads (`<!--#include -->`, `<!-- build:js -->`) are reported like any other;
deciding that they must not be rewritten is the job of the protection step, not the lexer.
