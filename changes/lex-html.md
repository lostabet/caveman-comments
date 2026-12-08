# HTML comment lexer

## What
Added an HTML lexer that reports `<!-- -->` comments only and refuses files it cannot classify.

## Why
Comment marks inside `script`, `style`, `textarea`, `title`, attribute values and CDATA are not HTML comments,
and editing them would change code or visible text.

## Verification
`tests/test_lex_html.py` covers comment bounds, marks inside tags and raw text, the three `script` text states,
`noscript`, `svg` and `math` with CDATA, conditional comments, malformed input, template and server code marks,
random input, a large file, and strict wording of the new source comments. The full verify run passes.
The behavior follows the HTML tokenizing rules as written into these tests; it was not compared against a browser
or another HTML parser.

## Limitations
Refuses more than a browser would; see `docs/lex-html.md`. Comments in embedded JavaScript and CSS are not seen.
Comments read by servers or build tools are reported; protecting them is not part of the lexer.
