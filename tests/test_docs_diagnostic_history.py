# SPDX-License-Identifier: MIT
# Check Tests 1 to 11, Option F, Ug, and verbatim outputs are in the docs, with no leaks.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "docs/QA_HISTORY.md"
HISTORY = "DEVELOPMENT_HISTORY.md"


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    return " ".join(read(name).split())


class DiagnosticCase(unittest.TestCase):
    def test_all_tests_named(self):
        text = flat(PAGE)
        for name in ["Test %d" % n for n in range(1, 12)] + ["Test 2B", "Test 3B"]:
            with self.subTest(name=name):
                self.assertIn("**%s**" % name, text)

    def test_option_f_and_ug(self):
        text = flat(PAGE)
        for words in ("Option F", "preferences, not test results", "Ug means the person reading the comment",
                      "Do not use `Ug` as the narrator", "applied 5 of 5 times"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_verbatim_outputs(self):
        text = flat(PAGE)
        for words in ("Ugg send ping, wait for pong frame.", "ug say NO: reject with 409 Conflict.",
                      "Me say NO! Give back 409 Conflict.", "Ug no leak secret rock!"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_missing_evidence_is_said(self):
        self.assertIn("none is invented", flat(PAGE))

    def test_history_links(self):
        self.assertIn("](docs/QA_HISTORY.md)", read(HISTORY))
        self.assertIn("Option F", read(HISTORY))

    def test_no_malformed_rows_or_leaks(self):
        self.assertNotIn("||", read(PAGE).replace("|||", ""))
        for name in (PAGE, HISTORY):
            for shape in (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", r"(?:/home/|/Users/|~/)"):
                self.assertIsNone(re.search(shape, read(name)))


if __name__ == "__main__":
    unittest.main()
