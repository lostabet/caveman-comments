# SPDX-License-Identifier: MIT
# Skill text is whole product. Hold it to its promises.
import os
import re
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class SkillTextCase(unittest.TestCase):
    def test_front_matter(self):
        head = read("SKILL.md").split("---")[1]
        self.assertIn("\nname: caveman-comments\n", head)
        self.assertRegex(head, r"\ndescription: .*caveman.*chat and code normal")

    def test_scope_fence(self):
        text = read("SKILL.md")
        self.assertIn("**ONLY source-code comments** use caveman speech.", text)
        for word in ("chat replies", "commit messages", "READMEs", "error messages", "identifiers", "docstrings"):
            self.assertIn(word, text)

    def test_examples_and_leave_alone(self):
        text = read("SKILL.md")
        for word in ("license and SPDX", "tool directives", "commented-out code", '`"enabled": false`'):
            self.assertIn(word, text)
        for gone in ("More fail, more wait", "skip lines that start with hash"):
            self.assertNotIn(gone, text)

    def test_just_two_files_and_no_checker(self):
        found = sorted(os.path.relpath(os.path.join(f, n), SKILL).replace(os.sep, "/")
                       for f, _, names in os.walk(SKILL) for n in names)
        self.assertEqual(found, ["SKILL.md", "references/style.md"])
        text = read("SKILL.md") + read("references", "style.md")
        self.assertIsNone(re.search(r"syllable check|caveman\.py|\bscripts/|checker", text, re.I))

    def test_links_land(self):
        for target in re.findall(r"\]\(([^)]+)\)", read("SKILL.md")):
            self.assertTrue(os.path.isfile(os.path.join(SKILL, *target.split("/"))), target)


if __name__ == "__main__":
    unittest.main()
