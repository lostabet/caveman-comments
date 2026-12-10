# SPDX-License-Identifier: MIT
# Old clarity rules, tables, and prop rules are gone. Meaning rule stays in new words.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class ClarityCase(unittest.TestCase):
    def both(self):
        return {"SKILL.md": read("SKILL.md"), "style.md": read("references", "style.md")}

    def test_core_rule_gone(self):
        for name, text in self.both().items():
            self.assertNotRegex(text, r"(?i)simplify the language", name)
            self.assertNotIn("Core rule", text, name)

    def test_meaning_kept(self):
        for name, text in self.both().items():
            self.assertIn("complete meaning and intent", text, name)

    def test_monotonic_contrast_gone(self):
        for name, text in self.both().items():
            self.assertNotIn("monotonic clock", text, name)
            self.assertNotIn("no go in reverse", text, name)

    def test_old_brevity_wording_gone(self):
        for name, text in self.both().items():
            self.assertNotRegex(text, r"(?i)dropping meaning", name)
            self.assertNotRegex(text, r"(?i)(several|few) (easy|simple)", name)

    def test_prop_rules_gone(self):
        for name, text in self.both().items():
            self.assertNotIn("No forced props", text, name)
            self.assertNotIn("cave people", text, name)
            self.assertNotIn("Big rock", text, name)


if __name__ == "__main__":
    unittest.main()
