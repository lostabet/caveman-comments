# SPDX-License-Identifier: MIT
# find the words in a note and say which ones break the rules.
# the chart in `docs/LANGUAGE.md` is the law here.
import os
import re
import stat
import unicodedata

from . import english
from .model import Refused

TWO = "two or more syllables"
UNKNOWN = "unknown word"
DIFFER = "pronunciations differ in syllable count"
SILENT = "no vowel sound"

TERMS_FILE = ".caveman-terms"
_TERMS_CAP = 64 * 1024

# text in back ticks, on one line
_TICKED = re.compile(r"(`+)[^\n]*?\1")
# the look back lets a match start at one spot per run, so it stays fast
_URL = re.compile(r"(?<![A-Za-z0-9+.\-])(?:[A-Za-z][A-Za-z0-9+.\-]*://|www\.)\S+")
# `word(s)` is plain talk, not a call
_PLURAL = re.compile(r"(?<=[A-Za-z])\((?:s|es)\)")
# `f()`, `f(a, b)`, `a[0]`. if the first thing in `()` has a gap, it is talk.
# each `,` splits in just one way, so a long bad line stays fast
_CALL = re.compile(
    r"(?<![\w.])[A-Za-z_][\w.]*"
    r"(?:\([^()\s,]*(?:,[ \t]*[^()\s,]*)*\)|\[[^\[\]\s]*\])"
)

_OPEN = "([{<\"'*"
_EDGE = ".,;:!?\"'*()[]{}<>"
# at the front: `.env`, `--flag`, `$HOME`, `@name`, `%s`
_CODE_HEAD = re.compile(r"\.[A-Za-z_]|--[A-Za-z]|[$@%][A-Za-z_{]")
# at one spot or more: `a_b`, `a\b`, `a.b`, `a::b`, `a->b`, `a=b`, `a@b`, `aB`, `ABcd`
_CODE_BODY = re.compile(
    r"_|\\|::|\w\.\w|\w(?:->|=>|[=!<>]?=|@)\w|[a-z][A-Z]|[A-Z]{2}[a-z]{2}"
)
# `and/or` is talk. all else with a slash is a path
_PAIR = re.compile(r"{0}/{0}".format(r"[^\W\d_]+(?:['\-][^\W\d_]+)*"))

_SPLIT = re.compile("[-/‐‑‒–—]")
_WORD = re.compile(r"'?[^\W_]+(?:'[^\W_]+)*'?")


def load_terms(root):
    # the terms a code base adds, from its own file. no file means none.
    # a link, a huge file or bad bytes: say no
    path = os.path.join(root, TERMS_FILE)
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            raise Refused(TERMS_FILE + " is not a regular file")
        if info.st_size > _TERMS_CAP:
            raise Refused(TERMS_FILE + " is too large")
        with open(path, encoding="utf-8-sig") as handle:
            return english.parse_terms(handle.read())
    except FileNotFoundError:
        return frozenset()
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(TERMS_FILE + " cannot be read") from error


def _prose(body):
    # blank out the code spans that may hold gaps
    text = unicodedata.normalize("NFC", body)
    text = text.replace("’", "'").replace("‘", "'")
    text = _TICKED.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _PLURAL.sub("", text)
    # calls in calls: eat the deep one first, till none are left
    count = 1
    while count:
        text, count = _CALL.subn("\0", text)
    return text.replace("\0", " ")


def _is_code(chunk):
    head = chunk.lstrip(_OPEN)
    if _CODE_HEAD.match(head):
        return True
    core = head.strip(_EDGE)
    if _CODE_BODY.search(core):
        return True
    return "/" in core and not _PAIR.fullmatch(core)


def _shouts(chunks):
    # all caps from end to end: case can not tell which words are short forms
    found = [word for chunk in chunks for word in _WORD.findall(chunk)]
    return len(found) > 1 and not any(c.islower() for word in found for c in word)


def _spell(token):
    # keep a tick mark at the edge if the list has it that way, as in `'tis`.
    # else it is just a quote mark
    bare = token.strip("'")
    if token == bare or (token.startswith("'") and token.endswith("'")):
        return bare
    return token if english.sounds(token.lower()) is not None else bare


def _fault(counts, practical):
    # why this word fails, or `None` if it is good
    if counts is None:
        return UNKNOWN
    if counts == {1}:
        return None
    if 1 in counts:
        return None if practical else DIFFER
    if counts == {2}:
        return TWO
    if counts == {0}:
        return SILENT
    return DIFFER


def check(body, mode, terms=frozenset(), identifiers=frozenset()):
    # list of (word, why) for each bad word, first seen comes first.
    # strict mode takes no terms and no names from the file
    if mode not in ("strict", "practical"):
        raise ValueError("mode must be strict or practical")
    practical = mode == "practical"
    allowed = frozenset()
    if practical:
        allowed = english.terms() | {term.lower() for term in terms}
    chunks = [chunk for chunk in _prose(body).split() if not _is_code(chunk)]
    shouting = _shouts(chunks)
    found = []
    for chunk in chunks:
        if practical and chunk.strip(_EDGE) in identifiers:
            continue
        for part in _SPLIT.split(chunk):
            for token in _WORD.findall(part):
                # if it has `0` to `9` in it, it is a count or a code name
                if any(c.isdigit() for c in token):
                    continue
                word = _spell(token)
                if practical and (
                    word in identifiers
                    or word.lower() in allowed
                    or (not shouting and english.is_acronym(word))
                ):
                    continue
                why = _fault(english.sounds(word.lower()), practical)
                if why:
                    found.append((word, why))
    return found
