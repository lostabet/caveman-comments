# SPDX-License-Identifier: MIT
# Skill must say: keep why, caveats, purpose. Never cut for short.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class PreserveCase(unittest.TestCase):
    def both(self):
        return {"SKILL.md": read("SKILL.md"), "style.md": read("references", "style.md")}

    def test_three_kinds_kept(self):
        for name, text in self.both().items():
            self.assertRegex(text, r"(?i)why-explanations", name)
            self.assertRegex(text, r"(?i)operational caveats", name)
            self.assertRegex(text, r"(?i)\bpurpose\b", name)

    def test_examples_named(self):
        for name, text in self.both().items():
            self.assertIn("time.sleep", text, name)
            self.assertIn("custom clock", text, name)
            self.assertIn("signature", text, name)
            self.assertIn("mypy still passes", text, name)

    def test_never_cut_for_brevity(self):
        for name, text in self.both().items():
            self.assertRegex(text, r"(?i)brevity|to be short|for brevity", name)

    def test_terms_may_stay_and_more_words_ok(self):
        for name, text in self.both().items():
            self.assertRegex(text, r"(?i)familiar technical terms may stay", name)
            self.assertRegex(text, r"(?i)reduce[s]? clarity|less clear", name)
            self.assertRegex(text, r"(?i)simple words", name)
            self.assertRegex(text, r"(?i)full message", name)


if __name__ == "__main__":
    unittest.main()
