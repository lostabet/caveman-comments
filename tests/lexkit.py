# SPDX-License-Identifier: MIT
import os
import random
import shutil
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skill", "caveman-comments", "scripts"))

from cave import edit  # noqa: E402
from cave.lex import comments  # noqa: E402
from cave.model import LexError  # noqa: E402


def bash_prints(data=b"echo a\n"):
    # true if the `bash` here can print this code back; if not, a shell change gets a no
    path = edit._safe_path()
    tool = shutil.which("bash", path=path)
    return bool(tool) and edit._printed(tool, edit._PRINT, data, path) is not None


class LexCase(unittest.TestCase):
    def check(self, lang, src, want):
        found = comments(src, lang)
        self.assertEqual([c.raw(src) for c in found], want)
        self.sound(src, found)

    def refuse(self, lang, src):
        with self.assertRaises(LexError):
            comments(src, lang)

    def sound(self, src, found):
        last = 0
        for c in found:
            self.assertTrue(last <= c.start <= c.body_start <= c.body_end <= c.end <= len(src))
            if c.kind == "line":
                self.assertNotIn("\n", c.raw(src))
                self.assertNotIn("\r", c.raw(src))
            last = c.end

    def fuzz(self, lang, alphabet, rounds=3000, seed=1):
        # junk in: a sound list or `LexError`, no new kind of crash
        rng = random.Random(seed)
        for _ in range(rounds):
            src = "".join(rng.choice(alphabet) for _ in range(rng.randrange(40)))
            try:
                found = comments(src, lang)
            except LexError:
                continue
            self.sound(src, found)
