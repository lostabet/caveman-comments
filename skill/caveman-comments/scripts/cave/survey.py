# SPDX-License-Identifier: MIT
# look at one file: which notes may be changed, and which words in them break the rules.
# the text in a note is just read. it is not run, and it does not name a file.
import io
import keyword
import os
import re
import stat
import tokenize
import unicodedata
from dataclasses import dataclass

from . import config, protect, words
from .lex import BY_EXT, comments, language_for
from .model import LexError, Refused

_MARKS = (config.PROJECT_FILE, ".caveman", ".git")
_HIDDEN = frozenset(("Cc", "Cf", "Co", "Cs", "Zl", "Zp"))
_BREAK = re.compile("\r\n|\r|\n")
# a string with no end runs to the end of its line, so one pass is all it takes
_STRING = re.compile(
    r'"(?:\\.|[^"\\\n])*(?:"|$)'
    r"|'(?:\\.|[^'\\\n])*(?:'|$)"
    r"|`(?:\\[\s\S]|[^`\\])*(?:`|\Z)",
    re.M,
)
_NAME = re.compile(r"(?<!\w)[A-Za-z_]\w*")
# in these, a bare word may be plain talk, so just take words in a spot that makes a name
_NAMED = {
    "shell": re.compile(
        r"\$\{?([A-Za-z_]\w*)"
        r"|^[ \t]*(?:(?:export|local|readonly)[ \t]+)?([A-Za-z_]\w*)(?:=|[ \t]*\(\))"
        r"|^[ \t]*function[ \t]+([A-Za-z_]\w*)",
        re.M,
    ),
    "powershell": re.compile(r"\$([A-Za-z_]\w*)|^[ \t]*function[ \t]+([A-Za-z_]\w*)", re.M | re.I),
    "yaml": re.compile(r"^[ \t]*(?:-[ \t]+)?([A-Za-z_]\w*)[ \t]*:(?=\s|$)", re.M),
    "toml": re.compile(r"^[ \t]*([A-Za-z_]\w*)[ \t]*=|^[ \t]*\[+([A-Za-z_]\w*)\]", re.M),
}
# words the tongue owns. they are not names that some one chose
_OWN = frozenset((
    "abstract", "arguments", "async", "await", "boolean", "catch", "const", "continue",
    "debugger", "declare", "default", "delete", "elseif", "enum", "export", "extends",
    "false", "finally", "function", "implements", "import", "instanceof", "interface",
    "local", "number", "object", "package", "private", "protected", "public", "readonly",
    "repeat", "return", "static", "string", "super", "symbol", "typeof", "undefined",
    "unknown", "until",
))


@dataclass(frozen=True)
class Note:
    index: int  # spot in the list from `lex.comments`
    line: int  # from 1
    kind: str
    body: str
    bad: tuple  # each (word, why) that breaks the rules


@dataclass(frozen=True)
class File:
    lang: str
    notes: tuple  # just the ones that may be changed
    names: frozenset


def clean(text):
    # text from a file must not drive the screen
    return "".join(
        char if char == "\t" or unicodedata.category(char) not in _HIDDEN
        else "\\u{:04x}".format(ord(char))
        for char in text
    )


def find_root(start):
    # walk up from `start` till a spot has a mark of a code base
    start = here = os.path.realpath(start)
    while True:
        if any(os.path.lexists(os.path.join(here, mark)) for mark in _MARKS):
            return here
        up = os.path.dirname(here)
        if up == here:
            return start
        here = up


def is_source(full, name):
    # in a walk, pass by files in a tongue we do not know
    ext = os.path.splitext(name)[1].lower()
    if ext:
        return ext in BY_EXT
    try:
        if not stat.S_ISREG(os.lstat(full).st_mode):
            return False
        with open(full, "rb") as handle:
            first = handle.readline(256)
    except OSError:
        return False
    # drop a BOM, as is done when the file is named on its own
    return language_for(name, first.decode("utf-8-sig", "replace")) is not None


def names(src, found, lang):
    # the code names in one file. when in doubt, leave a word out
    if lang == "python":
        return _python_names(src)
    if lang == "html":
        return frozenset()
    parts, done = [], 0
    for c in found:
        parts.append(src[done:c.start])
        done = c.end
    parts.append(src[done:])
    code = _STRING.sub(" ", " ".join(parts))
    if lang in _NAMED:
        out = {name for match in _NAMED[lang].finditer(code) for name in match.groups() if name}
    else:
        out = set(_NAME.findall(code))
    return frozenset(name for name in out if name.lower() not in _OWN)


def _python_names(src):
    out = set()
    try:
        for token in tokenize.generate_tokens(io.StringIO(src.lstrip("﻿")).readline):
            if token.type == tokenize.NAME and not keyword.iskeyword(token.string):
                out.add(token.string)
    except (tokenize.TokenError, SyntaxError, ValueError):
        return frozenset()
    return frozenset(out)


def look(path, data, mode, terms=frozenset()):
    # `data` is the bytes of the file at `path`. if not sure, say no for the whole file
    if b"\0" in data:
        raise Refused("file holds a NUL byte")
    try:
        # plain `utf-8`, so spots in the list match the ones `edit.apply` sees
        src = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise Refused("file is not UTF-8") from error
    lang = language_for(path, src.lstrip("﻿").split("\n", 1)[0])
    if lang is None:
        raise Refused("unknown language")
    try:
        found = comments(src, lang)
    except LexError as error:
        raise Refused("cannot be lexed: {}".format(error)) from error
    known = names(src, found, lang)
    notes = []
    row, done = 1, 0
    for i, c in enumerate(found):
        row += len(_BREAK.findall(src, done, c.start))
        done = c.start
        if protect.reason(c, found, src, lang):
            continue
        body = c.body(src)
        bad = tuple(words.check(body, mode, terms, known))
        notes.append(Note(i, row, c.kind, body, bad))
    return File(lang, tuple(notes), known)
