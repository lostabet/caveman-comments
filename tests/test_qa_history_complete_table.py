# SPDX-License-Identifier: MIT
# Table rows must be split, and all 15 pairs plus the lesson must be there.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


class QaHistoryCompleteTable(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/QA_HISTORY.md")

    def test_no_joined_table_rows(self):
        for number, line in enumerate(self.text.splitlines(), 1):
            if line.startswith("|"):
                self.assertNotIn("||", line, "joined rows on line %d" % number)

    def test_split_rows_present(self):
        self.assertRegex(self.text, r"(?m)^\| `Do not call this from a signal handler\.`.*\|$")
        self.assertRegex(self.text, r"(?m)^\| `Calculates exponential backoff delay.*\|$")

    def test_table_rows_have_same_cells(self):
        lines = self.text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("| Original | Rewrite | Reading |"):
                cells = line.count("|")
                j = i + 1
                while j < len(lines) and lines[j].startswith("|"):
                    self.assertEqual(lines[j].count("|"), cells, "row %d" % (j + 1))
                    j += 1

    def test_section_c_heading(self):
        self.assertIn("### C. Complete 15 Controlled Translation Comparisons", self.text)
        self.assertIn("Controlled AST identical (incl docstrings): True", self.text)

    def test_fifteen_comparisons(self):
        start = self.text.index("### C. Complete 15")
        end = self.text.index("### D.", start)
        block = self.text[start:end]
        self.assertEqual(len(re.findall(r"(?m)^\d+\. \*\*", block)), 15)
        for label in ("*Code behavior*", "*Original*", "*Caveman*", "*Assessment*"):
            self.assertEqual(block.count(label), 15, label)
        self.assertEqual(
            [int(n) for n in re.findall(r"(?m)^(\d+)\. \*\*", block)], list(range(1, 16)))

    def test_inherited_deadline_inaccuracy(self):
        self.assertIn("inherited technical inaccuracy", self.text)
        self.assertIn("`time.sleep(max(wait, 0.001))` can sleep up to 1 ms past `remaining`", self.text)

    def test_generation_section(self):
        self.assertIn("### A. Automatic generation test on a genuinely bare file", self.text)
        self.assertIn("auto-activated", self.text)
        self.assertIn("prop-free", self.text)
        self.assertIn("# No sleep past deadline.", self.text)

    def test_lesson_and_gap_note(self):
        self.assertIn("### B. Lesson learned", self.text)
        self.assertIn("not the same as adopting a creative voice", self.text)
        self.assertIn("### D. What the older comparisons are missing", self.text)
        self.assertIn("No missing comment has been reconstructed or invented", self.text)

    def test_roles_untouched(self):
        history = read("DEVELOPMENT_HISTORY.md")
        for role in ("Founder", "QA Lead", "AI Systems Architect", "Angel Investor"):
            self.assertIn(role, history)


if __name__ == "__main__":
    unittest.main()
