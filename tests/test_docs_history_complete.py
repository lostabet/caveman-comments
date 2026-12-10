# SPDX-License-Identifier: MIT
# Check all 18 roles, who did what, token sums gone, full QA pairs, and no leaks.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = "DEVELOPMENT_HISTORY.md"
PAGE = "docs/QA_HISTORY.md"
ROLES = ("Founder", "Product Owner", "Project Lead", "Creative Director", "QA Lead", "Senior QA Analyst",
         "Requirements Engineer", "Release Manager", "Technical Editor", "Scope Control Manager", "AI Supervisor",
         "Chief Common Sense Officer", "Department of Redundancy Prevention",
         "AI Training and Development Manager", "CFO & Sole Financier", "Angel Investor",
         "Legal Affairs Coordinator", "AI Systems Architect")
LEAKS = (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
         r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    return " ".join(read(name).split())


class RoleCase(unittest.TestCase):
    def test_eighteen_roles_in_table(self):
        rows = re.findall(r"^\| ([^|]+?) \| [^|]+ \|$", read(HISTORY), re.M)
        for role in ROLES:
            with self.subTest(role=role):
                self.assertIn(role, rows)
        self.assertEqual(len(ROLES), 18)

    def test_three_ai_structure(self):
        text = flat(HISTORY)
        for words in ("Three AIs and one human", "| Claude | Implementation.", "| Antigravity | Research, architecture, prototyping",
                      "independent QA", "| ChatGPT | Independent advisory review and verification"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_rubber_stamping_and_probation(self):
        text = flat(HISTORY)
        for words in ("rubber-stamping", "Probationary status", "Remedial QA training"):
            with self.subTest(words=words):
                self.assertIn(words, text)


class TokenCase(unittest.TestCase):
    def test_token_figures_are_redacted(self):
        text = flat(HISTORY)
        self.assertIn("**Editorial correction:** A humorous remark by the Product Owner was mistakenly interpreted "
                      "by the AI team as a formal documentation requirement. The resulting token consumption "
                      "statistics have been redacted.", text)
        for name in (HISTORY, "changes/docs-history-complete.md"):
            for shape in (r"\b\d+(?:\.\d+)?\s?(?:M|million)\b", r"\b\d{1,3}(?:,\d{3}){2,}\b", r"(?i)\bponytail\b",
                          r"(?i)\bcache reads\b", r"(?i)\bacross \d+ steps\b"):
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, flat(name)))


class QaPageCase(unittest.TestCase):
    def test_four_contradictions_with_old_and_new_text(self):
        text = flat(PAGE)
        for words in ("39c89d4", "four places", "Summarize the purpose of the file, function, or block",
                      "State the full meaning and purpose of the file, function, or block",
                      "# Lock rules: readers not block readers. Writers get own time.",
                      "# Grab read-write lock so many readers run at same time without block each other, while writers get own turn alone.",
                      "# No empty lines. No hash lines.", "# Skip empty lines. Also skip lines that start with hash.",
                      "# Find sleep time before try again. More fail, more wait.",
                      "# Find sleep time before try again. Wait grow by power each time request fail."):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_verbatim_pairs_and_honest_gaps(self):
        text = flat(PAGE)
        for words in ("Verbatim paired comparisons", "# Clock that no go in reverse.",
                      "# Use a clock that no go in reverse.", "# Window full. Slot open when oldest call fall out of window.",
                      "half-open interval (now - period, now].", "No pair is paraphrased to fill a gap"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_generation_versus_translation_and_inherited_errors(self):
        text = flat(PAGE)
        for words in ("Generation testing and translation testing are different tests", "Automatic generation",
                      "Controlled translation", "Inherited-inaccuracy checks", "Don't sleep past the deadline",
                      "inherited inaccuracy"):
            with self.subTest(words=words):
                self.assertIn(words, text)


class LeakCase(unittest.TestCase):
    def test_no_private_paths_emails_or_keys(self):
        for name in (HISTORY, PAGE):
            for shape in LEAKS:
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, read(name)))


if __name__ == "__main__":
    unittest.main()
