# SPDX-License-Identifier: MIT
# Docs say Ug means the reader, with the exact phrases. Old language rules are gone from docs.
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = ("README.md", os.path.join("docs", "LANGUAGE.md"), os.path.join("site", "index.html"))
SKILL = os.path.join("skills", "caveman-comments", "SKILL.md")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


def flat(rel):
    text = re.sub(r"<[^>]+>", "", read(rel))
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').split())


class UgCase(unittest.TestCase):
    def test_reader_meaning_in_each_doc(self):
        for rel in DOCS:
            text = flat(rel)
            with self.subTest(doc=rel):
                self.assertIn("Ug means YOU, the person reading the comment", text)
                self.assertRegex(text, r"Ug is not the AI's name")
                self.assertIn("not a narrator", text)

    def test_exact_phrases_in_each_doc(self):
        pairs = (("Ug run", "You run"), ("Ug check", "You check"), ("Ug no touch", "Do not touch"))
        for rel in DOCS:
            text = flat(rel)
            for said, meant in pairs:
                with self.subTest(doc=rel, said=said):
                    self.assertIn(said, text)
                    self.assertIn(meant, text)

    def test_docs_match_skill(self):
        skill = read(SKILL)
        for said in ("'Ug run'", "'Ug check'", "'Ug no touch'", "Do not use Ug as the narrator"):
            self.assertIn(said, skill)


class LanguageCase(unittest.TestCase):
    def test_three_paragraph_set_described(self):
        text = read(os.path.join("docs", "LANGUAGE.md"))
        for part in ("## The creative instructions", "**Voice.**", "**Accuracy.**", "**Ug.**",
                     "mostly one-syllable words", "exact code names"):
            self.assertIn(part, text)

    def test_removed_rules_gone(self):
        text = read(os.path.join("docs", "LANGUAGE.md"))
        for gone in ("## How to write", "## Examples", "Find sleep time", "NEED auth.py", "| Normal | Caveman |",
                     "grammar mistakes", "forced prehistoric", "personality", "Grasp the whole point"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, text)

    def test_skill_wins_note_and_leave_alone_kept(self):
        text = read(os.path.join("docs", "LANGUAGE.md"))
        self.assertIn("if this\npage differs from them, they win", text)
        self.assertIn("## Leave alone", text)
        self.assertIn("## Scope", text)


if __name__ == "__main__":
    unittest.main()
