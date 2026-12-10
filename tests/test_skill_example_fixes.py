# SPDX-License-Identifier: MIT
# Old examples and the old step list are gone. None may come back.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class ExampleCase(unittest.TestCase):
    def test_step_list_gone(self):
        text = read("SKILL.md")
        self.assertNotIn("State the full meaning and purpose of the file, function, or block in plain words", text)
        self.assertNotIn("How to write caveman comments", text)
        self.assertNotIn("Summarize the purpose", text)
        self.assertNotIn("one by one", text)

    def test_old_examples_gone(self):
        text = read("SKILL.md")
        for line in (
            "`# Find sleep time before try again. Wait grow by power each time request fail.`",
            "`# Grab read-write lock so many readers run at same time without block each other, "
            "while writers get own turn alone.`",
            "`# Skip empty lines. Also skip lines that start with hash.`",
            "`# Find sleep time before try again. More fail, more wait.`",
            "`# Lock rules: readers not block readers. Writers get own time.`",
            "`# No empty lines. No hash lines.`",
        ):
            self.assertNotIn(line, text)

    def test_style_has_no_old_example(self):
        text = read("references", "style.md")
        self.assertNotIn("No hash lines", text)
        self.assertNotIn("Writers get own time", text)
        self.assertNotIn("## More examples", text)


if __name__ == "__main__":
    unittest.main()
