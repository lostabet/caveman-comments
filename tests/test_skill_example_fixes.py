# SPDX-License-Identifier: MIT
# Skill examples must keep full meaning. No example may drop a detail.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class ExampleCase(unittest.TestCase):
    def test_step_one_keeps_all_details(self):
        text = read("SKILL.md")
        self.assertIn("State the full meaning and purpose of the file, function, or block in plain words"
                      "—do not swap words mechanically, and do not drop details or instructions.", text)
        self.assertNotIn("Summarize the purpose", text)
        self.assertNotIn("one by one", text)

    def test_new_examples(self):
        text = read("SKILL.md")
        for line in (
            "`# Find sleep time before try again. Wait grow by power each time request fail.`",
            "`# Grab read-write lock so many readers run at same time without block each other, "
            "while writers get own turn alone.`",
            "`# Skip empty lines. Also skip lines that start with hash.`",
        ):
            self.assertIn(line, text)

    def test_old_lossy_examples_gone(self):
        text = read("SKILL.md")
        for line in (
            "`# Find sleep time before try again. More fail, more wait.`",
            "`# Lock rules: readers not block readers. Writers get own time.`",
            "`# No empty lines. No hash lines.`",
        ):
            self.assertNotIn(line, text)

    def test_style_has_no_lossy_example(self):
        text = read("references", "style.md")
        self.assertNotIn("No hash lines", text)
        self.assertNotIn("Writers get own time", text)


if __name__ == "__main__":
    unittest.main()
