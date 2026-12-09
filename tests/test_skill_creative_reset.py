# SPDX-License-Identifier: MIT
# Skill has the exact 3 creative paragraphs in both files. Old creative rules and examples are gone.
import os
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skill", "caveman-comments")

PARAGRAPHS = (
    "Write source-code comments in funny cartoon caveman speech using simple, mostly monosyllabic words. "
    "Preserve the complete meaning and intent. Keep technical terms and identifiers when replacing them "
    "would change or obscure their meaning.",
    "Short or playful wording must not drop meaning. Keep negations, conditions, requirements, permissions, "
    "order, units, limits, reasons, and exact code names.",
    "Ug means the person reading the comment. When instructing the reader to do something, address them as "
    "Ug. Use phrases like 'Ug run', 'Ug check', and 'Ug no touch'. Do not use Ug as the narrator or when "
    "simply describing what the code does.",
)

REMOVED = (
    "More fail, more wait", "Core rule", "Keep the whole message", "Never omit for brevity",
    "How to write caveman comments", "Facts survive", "Simplify the language", "No forced props",
    "Cartoon voice, not broken English", "Grasp the whole point", "personality", "expressive reactions",
    "grammar mistakes", "Examples A-D", "Example A", "mandatory vocabulary", "## Examples",
    "## More examples", "| Good | Bad |", "| Original | Good | Bad |", "Big rock", "monotonic",
    "Find sleep time", "read-write lock", "Skip empty lines", "NEED auth.py", "Loyalty Review Hub",
    "time.sleep", "mypy",
)

FILES = (("SKILL.md",), ("references", "style.md"))


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


class CreativeResetCase(unittest.TestCase):
    def test_three_paragraphs_in_both_files(self):
        for name in FILES:
            paragraphs = read(*name).split("\n\n")
            for want in PARAGRAPHS:
                with self.subTest(file=name[-1], para=want[:20]):
                    self.assertIn(want, paragraphs)

    def test_paragraphs_in_order(self):
        for name in FILES:
            text = read(*name)
            spots = [text.index(p) for p in PARAGRAPHS]
            self.assertEqual(spots, sorted(spots), name)

    def test_removed_constraints_and_examples_gone(self):
        for name in FILES:
            text = read(*name)
            for gone in REMOVED:
                with self.subTest(file=name[-1], gone=gone):
                    self.assertNotIn(gone, text)

    def test_no_example_tables(self):
        for name in FILES:
            text = read(*name)
            self.assertNotIn("| Normal | Caveman |", text)
            self.assertNotIn("|---|", text)

    def test_kept_parts(self):
        skill = read("SKILL.md")
        for part in ("name: caveman-comments", "## Scope (strict)", "**ONLY source-code comments**",
                     "## Leave alone", "`.caveman.json`", "[style](references/style.md)"):
            self.assertIn(part, skill)
        style = read("references", "style.md")
        self.assertIn("## Doc comments", style)
        self.assertIn("tags, types, and parameter names stay exact", style)
        self.assertIn("Docstrings and string literals stay normal", style)


if __name__ == "__main__":
    unittest.main()
