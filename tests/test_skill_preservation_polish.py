# SPDX-License-Identifier: MIT
# Old preservation section is gone. Its examples must not return. Preservation lives in the creative set.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class PreserveCase(unittest.TestCase):
    def both(self):
        return {"SKILL.md": read("SKILL.md"), "style.md": read("references", "style.md")}

    def test_old_section_gone(self):
        for name, text in self.both().items():
            self.assertNotIn("Never omit for brevity", text, name)
            self.assertNotIn("Keep the whole message", text, name)
            self.assertNotRegex(text, r"(?i)why-explanations", name)
            self.assertNotRegex(text, r"(?i)operational caveats", name)

    def test_old_examples_gone(self):
        for name, text in self.both().items():
            self.assertNotIn("time.sleep", text, name)
            self.assertNotIn("custom clock", text, name)
            self.assertNotIn("mypy still passes", text, name)

    def test_old_term_wording_gone(self):
        for name, text in self.both().items():
            self.assertNotRegex(text, r"(?i)familiar technical terms may stay", name)

    def test_reasons_and_meaning_still_kept(self):
        for name, text in self.both().items():
            self.assertIn("reasons", text, name)
            self.assertIn("complete meaning and intent", text, name)


if __name__ == "__main__":
    unittest.main()
