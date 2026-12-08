# SPDX-License-Identifier: MIT
# Old tale page must be there, be found, tell main points, and leak naught.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "DEVELOPMENT_HISTORY.md"
# Things that must not show up in page that all can read.
LEAKS = {
    "mail": r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}",
    "home path": r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
    "key": r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)",
    "own work rig": r"(?i)\b(?:harness|worktree|headless worker)",
}


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    # Line breaks do not count.
    return " ".join(read(name).split())


class PageCase(unittest.TestCase):
    def test_tells_main_points(self):
        text = flat(PAGE)
        for words in ("archive/engine-v1", "Lexers", "syllable checker", "six in all", "Hooks",
                      "requirements were misunderstood", "What testing revealed", "reference comparison",
                      "Why the minimal skill became the product", "two short text files", "0.1.0-alpha.1"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_claims_no_more_than_known(self):
        text = flat(PAGE)
        self.assertIn("**not** part of `0.1.0-alpha.1`", text)
        self.assertIn("No measured comparison of model output", text)
        self.assertIn("no recorded live agent session", text)

    def test_new_folks_are_sent_to_read_me_first(self):
        head = read(PAGE).split("\n## ", 1)[0]
        self.assertIn("You do not need this page", head)
        self.assertIn("(README.md)", head)

    def test_no_leaks(self):
        for name in (PAGE, "README.md", "docs/ARCHITECTURE.md", "changes/dev-history.md"):
            for kind, shape in LEAKS.items():
                with self.subTest(doc=name, kind=kind):
                    self.assertIsNone(re.search(shape, read(name)))


class LinkCase(unittest.TestCase):
    def test_read_me_links_once_and_late(self):
        text = read("README.md")
        link = "](" + PAGE + ")"
        self.assertEqual(text.count(link), 1)
        # Way down, past all that new folks need.
        self.assertGreater(text.index(link), text.index("\n## More"))

    def test_design_page_links(self):
        self.assertIn("](../" + PAGE + ")", read("docs/ARCHITECTURE.md"))


if __name__ == "__main__":
    unittest.main()
