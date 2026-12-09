# SPDX-License-Identifier: MIT
# Voice corrections were replaced by the creative reset. Old rules and Examples A-D must stay gone.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")

OLD_RULES = (
    "Use simple, mostly one-syllable words and clear cause-and-effect.",
    "Use as many words as needed to preserve the full message.",
    "Speak like a funny cartoon caveman, not like someone making grammar mistakes.",
    "do not mechanically remove words or change grammar just to make English sound broken.",
    "Give comments recognizable cartoon caveman personality.",
    "never from invented facts or forced prehistoric metaphors.",
)

OLD_EXAMPLES = (
    "Check args first. Bad setup? Me yell now, not wait till things break.",
    "One lock. It guard whole _calls pile.",
    "Window still have room? Good! Let call in. Write it down.",
    "Key not here? Me have nothing to wipe.",
    "not mandatory vocabulary",
)


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class VoiceCase(unittest.TestCase):
    def test_old_rules_gone(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            for part in OLD_RULES:
                self.assertNotIn(part, text)

    def test_no_mechanical_stripping(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            self.assertNotIn("Strip grammar", text)
            self.assertNotIn("drop `a`", text)

    def test_old_examples_gone_from_both_files(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            for part in OLD_EXAMPLES:
                self.assertNotIn(part, text)

    def test_protected_rules_stay(self):
        text = read("SKILL.md") + read("references", "style.md")
        for part in ("**ONLY source-code comments**", "Leave alone"):
            self.assertIn(part, text)
        for gone in ("Never omit for brevity", "Facts survive"):
            self.assertNotIn(gone, text)


if __name__ == "__main__":
    unittest.main()
