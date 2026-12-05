# SPDX-License-Identifier: MIT
from dataclasses import dataclass


class LexError(Exception):
    # not sure: skip the whole file, do not guess
    pass


class Refused(Exception):
    # a change is not safe, so no change is made
    pass


@dataclass(frozen=True)
class Comment:
    start: int  # first char of the mark, in the text
    end: int  # one past the last char; a line end is not part of it
    body_start: int
    body_end: int
    kind: str  # "line" or "block"

    def raw(self, src):
        return src[self.start:self.end]

    def body(self, src):
        return src[self.body_start:self.body_end]
