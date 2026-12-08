# SPDX-License-Identifier: MIT
# find `#` notes with `tokenize`. `docstring` text and strings are not notes
import ast
import codecs
import io
import tokenize
import warnings

from ..model import Comment, LexError

BOM = "﻿"
SAME_AS_UTF8 = {"utf-8", "utf-8-sig", "ascii"}
# these read plain `ascii` the same way, but not the rest
SAME_IF_PLAIN = {"iso8859-1", "iso8859-15", "cp1252"}
# new in 3.12 and 3.14; old ones see the whole thing as one string
OPENS = {getattr(tokenize, n) for n in ("FSTRING_START", "TSTRING_START") if hasattr(tokenize, n)}
SHUTS = {getattr(tokenize, n) for n in ("FSTRING_END", "TSTRING_END") if hasattr(tokenize, n)}


def comments(src, lang):
    skip = 1 if src.startswith(BOM) else 0
    # `\r\n` to `\n` cuts line ends, so each `row` and `col` stays put
    text = src[skip:].replace("\r\n", "\n")
    if "\r" in text:
        raise LexError("lone carriage return")
    if "\0" in text:
        raise LexError("null byte")
    try:
        with warnings.catch_warnings():
            # do not pass on warns from the code we read
            warnings.simplefilter("ignore")
            spots = _find(text)
    except LexError:
        raise
    except Exception as e:
        # bad code can make the tools throw all sorts of things
        raise LexError(f"cannot read as python: {type(e).__name__}: {e}") from e

    starts = []
    at = skip
    for line in src[skip:].split("\n"):
        starts.append(at)
        at += len(line) + 1

    found = []
    for row, col, size in spots:
        start = starts[row] + col
        found.append(Comment(start, start + size, start + 1, start + size, "line"))
    return found


def _find(text):
    # gives `(row, col, size)` for each note; rows start at 0
    _check_charset(text)
    # `tokenize` lets some bad code pass, so the full parse must like it too
    tree = ast.dump(ast.parse(text))

    lines = text.split("\n")
    bare = list(lines)
    spots = []
    depth = 0
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type == tokenize.ERRORTOKEN:
            raise LexError(f"bad token on line {tok.start[0]}")
        if tok.type in OPENS:
            depth += 1
        elif tok.type in SHUTS:
            depth -= 1
        elif tok.type == tokenize.COMMENT and not depth:
            # a note in an f-string is left be: old ones can't have it
            row, col = tok.start[0] - 1, tok.start[1]
            # a true note runs from its `#` to the end of its line
            if not tok.string.startswith("#") or lines[row][col:] != tok.string:
                raise LexError(f"lost place on line {row + 1}")
            spots.append((row, col, len(tok.string)))
            bare[row] = lines[row][:col + 1]

    # proof: cut all note text and the code must mean the same
    if ast.dump(ast.parse("\n".join(bare))) != tree:
        raise LexError("a found note is part of the code")
    return spots


def _check_charset(text):
    # some `charset` kinds can hide code in what looks like a note
    name = tokenize.detect_encoding(io.BytesIO(text.encode("utf-8")).readline)[0]
    name = codecs.lookup(name).name
    if name in SAME_AS_UTF8 or (name in SAME_IF_PLAIN and text.isascii()):
        return
    raise LexError(f"file says its charset is {name}")
