# SPDX-License-Identifier: MIT
# Skill must say: easy words, same message, no fake props.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class ClarityCase(unittest.TestCase):
    def both(self):
        return {"SKILL.md": read("SKILL.md"), "style.md": read("references", "style.md")}

    def test_core_rule(self):
        for name, text in self.both().items():
            self.assertRegex(text, r"(?i)simplify the language", name)
            self.assertRegex(text, r"(?i)message", name)

    def test_meaning_kept(self):
        for name, text in self.both().items():
            for word in ("meaning", "intent", "imperative"):
                self.assertIn(word, text, name)

    def test_monotonic_contrast(self):
        for name, text in self.both().items():
            self.assertIn("`# Use a monotonic clock.`", text, name)
            self.assertIn("`# Use a clock that no go in reverse.`", text, name)
            self.assertIn("`# Clock that no go in reverse.`", text, name)

    def test_simple_words_beat_brevity(self):
        for name, text in self.both().items():
            self.assertRegex(text, r"(?i)(several|few) (easy|simple)", name)
            self.assertRegex(text, r"(?i)dropping meaning", name)

    def test_no_forced_props(self):
        for name, text in self.both().items():
            for word in ("rock", "cave", "fire", "meat", "cave people",
                         "cache", "thread", "CPU", "clock", "lock"):
                self.assertIn(word, text, name)
            self.assertRegex(text, r"(?i)force", name)
            self.assertIn("Good", text, name)
            self.assertIn("Bad", text, name)


if __name__ == "__main__":
    unittest.main()
