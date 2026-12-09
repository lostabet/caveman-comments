# SPDX-License-Identifier: MIT
# QA tale must be there, link in, keep fails as fails, and leak naught.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = "docs/QA_HISTORY.md"
HISTORY = "DEVELOPMENT_HISTORY.md"
LEAKS = {
    "mail": r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}",
    "home path": r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
    "key": r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)",
    "own work rig": r"(?i)\b(?:harness|worktree|headless worker|dispatcher|ralph)",
}
ROLES = ("Founder", "Product Owner", "Project Lead", "Creative Director", "QA Lead", "Senior QA Analyst",
         "Requirements Engineer", "Release Manager", "Technical Editor", "Scope Control Manager", "AI Supervisor",
         "Chief Common Sense Officer", "Department of Redundancy Prevention",
         "AI Training and Development Manager", "CFO & Sole Financier", "Angel Investor",
         "Legal Affairs Coordinator", "AI Systems Architect")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    return " ".join(read(name).split())


class PageCase(unittest.TestCase):
    def test_all_phases_and_commits(self):
        text = flat(PAGE)
        for words in ("Phase 1", "Phase 2", "Phase 3", "Final live verification", "archive/engine-v1",
                      "00c3668", "d30b65f", "68b7511", "16014e4", "0ffef4d", "69c2916",
                      "rate_limiter.py", "Use a monotonic clock.", "Clock that no go in reverse.",
                      "Big rock guard meat pile"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_fails_stay_fails(self):
        text = flat(PAGE)
        for words in ("narrowed, not achieved", "A premature", "not proof", "No CI logs are stored",
                      "check that the text is present, not how any model follows it"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_no_leaks(self):
        for name in (PAGE, HISTORY):
            for kind, shape in LEAKS.items():
                with self.subTest(doc=name, kind=kind):
                    self.assertIsNone(re.search(shape, read(name)))


class LinkCase(unittest.TestCase):
    def test_history_links_to_page(self):
        self.assertIn("](docs/QA_HISTORY.md)", read(HISTORY))

    def test_page_links_back(self):
        self.assertIn("](../DEVELOPMENT_HISTORY.md)", read(PAGE))
        self.assertTrue(os.path.exists(os.path.join(REPO, "docs", "COMPATIBILITY.md")))


class OwnerCase(unittest.TestCase):
    def test_every_role_and_the_token_report(self):
        text = flat(HISTORY)
        for role in ROLES:
            with self.subTest(role=role):
                self.assertIn(role, text)
        self.assertIn("44.2 million", text)
        self.assertIn("48.6 million", text)
        self.assertIn("reported by the owner", text)
        self.assertEqual(len(ROLES), 18)
        self.assertIn("Measured Antigravity transcript usage", text)


if __name__ == "__main__":
    unittest.main()
