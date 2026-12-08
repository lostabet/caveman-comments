# SPDX-License-Identifier: MIT
# the bones work: pick a tongue by file name, say no to the rest
import unittest

from tests import lexkit
from cave.lex import language_for


class SkeletonCase(lexkit.LexCase):
    def test_pick_by_name(self):
        self.assertEqual(language_for("a/b.PY"), "python")
        self.assertEqual(language_for("run", "#!/usr/bin/env bash"), "shell")
        self.assertIsNone(language_for("a.rs"))

    def test_no_lexer_means_no(self):
        self.refuse("cobol", "x")


if __name__ == "__main__":
    unittest.main()
