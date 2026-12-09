# SPDX-License-Identifier: MIT
# Token tale and QA tale must say what they know, keep three sources apart, and leak naught.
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


def flat(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return " ".join(handle.read().split())


class TokenCase(unittest.TestCase):
    def test_three_sources(self):
        text = flat(HISTORY)
        for words in ("50.5 million", "Ponytail counter", "VS Code alone", "4,310,261", "154,965", "4,465,226",
                      "26,504,753", "30,969,979", "231 steps", "in flight", "ChatGPT usage: unavailable",
                      "reported by the owner", "44.2 million", "48.6 million"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_no_combined_total(self):
        text = flat(HISTORY)
        self.assertIn("No combined total is presented", text)
        # The sum of the counter and the transcript count must not appear.
        self.assertNotIn("81.4", text)
        self.assertNotIn("81,4", text)


class RoleCase(unittest.TestCase):
    def test_role_and_why(self):
        text = flat(HISTORY)
        for words in ("AI Training and Development Manager", "faithful preservation", "superficial brevity",
                      "Technical accuracy", "Faithful preservation", "Why a human had to do this"):
            with self.subTest(words=words):
                self.assertIn(words, text)


class PhaseFourCase(unittest.TestCase):
    def test_findings(self):
        text = flat(PAGE)
        for words in ("Phase 4", "Module header | Fail", "`TypeVar` | Partial", "`RateLimitExceeded` | Partial",
                      "`SlidingWindowLimiter` | Partial", "`acquire` | Fail", "`_evict` | Pass",
                      "`try_acquire` | Pass", "`reset` | Pass", "`rate_limited` | Mostly Pass", "Slot no get",
                      "O(max_calls)", "`time.sleep`", "`None` means global", "`defaultdict`",
                      "Technical accuracy", "Faithful preservation"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_lesson(self):
        text = flat(PAGE)
        self.assertIn("Agreement is not evidence of correctness", text)
        self.assertIn("A summary of the original fails review", text)
        self.assertIn('calling an omission "optional"', text)


class LeakCase(unittest.TestCase):
    def test_no_leaks(self):
        for name in (PAGE, HISTORY, "changes/token-history-update.md"):
            for kind, shape in LEAKS.items():
                with self.subTest(doc=name, kind=kind):
                    self.assertIsNone(re.search(shape, flat(name)))


if __name__ == "__main__":
    unittest.main()
