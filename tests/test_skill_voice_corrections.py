# SPDX-License-Identifier: MIT
# Voice rules: cartoon voice, no forced broken grammar, Examples A-D.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")

PAIRS = (
    ("# Validate arguments up front so a misconfigured limiter fails fast.",
     "# Check args first. Bad setup? Me yell now, not wait till things break."),
    ("# One lock guards all of _calls.", "# One lock. It guard whole _calls pile."),
    ("# Room left in the window: accept and record this call.",
     "# Window still have room? Good! Let call in. Write it down."),
    ("# Resetting an unknown key does nothing.", "# Key not here? Me have nothing to wipe."),
)


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class VoiceCase(unittest.TestCase):
    def test_rules_two_three_five(self):
        text = read("SKILL.md")
        for part in (
            "Use simple, mostly one-syllable words and clear cause-and-effect.",
            "Use as many words as needed to preserve the full message.",
            "Keep technical terms when simpler words cannot express the same meaning accurately.",
            "Speak like a funny cartoon caveman, not like someone making grammar mistakes.",
            "do not mechanically remove words or change grammar just to make English sound broken.",
            "Give comments recognizable cartoon caveman personality.",
            "never from invented facts or forced prehistoric metaphors.",
        ):
            self.assertIn(part, text)

    def test_no_mechanical_stripping(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            self.assertNotIn("Strip grammar", text)
            self.assertNotIn("drop `a`", text)

    def test_examples_in_both_files(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            for plain, cave in PAIRS:
                self.assertIn(plain.strip("# "), text)
                self.assertIn(cave, text)
            self.assertIn("not mandatory vocabulary", text)

    def test_protected_rules_stay(self):
        text = read("SKILL.md") + read("references", "style.md")
        for part in ("**ONLY source-code comments**", "Leave alone", "Never omit for brevity", "Facts survive"):
            self.assertIn(part, text)


if __name__ == "__main__":
    unittest.main()
