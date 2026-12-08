# SPDX-License-Identifier: MIT
# all that is true of just one tongue sits here: its sounds, terms and caps.
# a new tongue needs its own file with the same three calls.
import functools
import os
import re

_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data")
DICT_PATH = os.path.join(_DATA, "cmudict.dict")
TERMS_PATH = os.path.join(_DATA, "terms.txt")

# two to five caps, and it may end in `s`. long caps are just loud words
_ACRONYM = re.compile(r"[A-Z]{2,5}(?:'?s)?")
# `word(2)` is a next way to say `word`
_VARIANT = re.compile(r"\(\d+\)$")


@functools.lru_cache(maxsize=None)
def _table():
    # word -> bit set of beat counts. bit 0: none, bit 1: one, bit 2: more.
    # built on first use, then kept
    table = {}
    with open(DICT_PATH, encoding="utf-8") as handle:
        for line in handle:
            parts = line.split(" #", 1)[0].split()
            if len(parts) < 2:
                continue
            word = _VARIANT.sub("", parts[0])
            # each beat is a sound that ends in a stress mark: `0`, `1`, `2`
            beats = sum(sound[-1].isdigit() for sound in parts[1:])
            table[word] = table.get(word, 0) | 1 << min(beats, 2)
    return table


def sounds(word):
    # beat counts for all ways to say a low case `word`, where 2 means two
    # or more. `None` if the list does not have it
    bits = _table().get(word)
    if bits is None:
        return None
    return frozenset(count for count in range(3) if bits & 1 << count)


def is_acronym(word):
    return _ACRONYM.fullmatch(word) is not None


def parse_terms(text):
    # one word per line, `#` starts a note. a line that is not one word adds
    # not one thing
    found = set()
    for line in text.splitlines():
        word = line.split("#", 1)[0].strip().replace("’", "'")
        if re.fullmatch(r"[^\W\d_]+(?:'[^\W\d_]+)*", word):
            found.add(word.lower())
    return frozenset(found)


@functools.lru_cache(maxsize=None)
def terms():
    with open(TERMS_PATH, encoding="utf-8") as handle:
        return parse_terms(handle.read())
