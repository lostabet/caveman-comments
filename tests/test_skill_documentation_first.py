# SPDX-License-Identifier: MIT
# Check the skill says: document thoroughly, scope by purpose, two equal goals (no rank), and the rule text matches.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "skills", "caveman-comments")
PARAS = (
    "Document source code thoroughly as you write it. Do not assume that descriptive names or readable code eliminate the need for documentation.",
    "Write explanations that allow another developer, unfamiliar with the project, to understand, maintain, troubleshoot, and modify the software.",
    "Explain what the code does, why it exists, how it works, what it depends on, and what happens when things go wrong.",
    "Include relevant limitations, assumptions, warnings, configuration requirements, and maintenance instructions.",
    "Write all such explanations in caveman speech.",
)
TRIVIAL = "Documentation must be meaningful and sufficiently detailed. Do not substitute trivial section labels for actual explanations."
AREAS = ("**Files:**", "**Functions:**", "**Classes and modules:**", "**Variables and constants:**", "**Logic:**",
         "**HTML:**", "**CSS:**", "**Shell scripts:**", "**Configuration:**", "**Error handling:**",
         "**Workarounds:**", "**Maintenance:**")
# Old ranked list put cave voice 4th, so agents dropped it. Now docs and voice tie; ranked lines must stay gone.
ORDER = ("1. Thorough documentation.", "2. Accurate and complete communication.", "3. Simple language.",
         "4. Entertaining caveman personality.")
EQUAL = "Thorough documentation and an entertaining caveman voice are equal, mandatory goals. There is no ranking between them."


def read(*parts):
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return " ".join(handle.read().split()) if parts[-1] == "x" else handle.read()


class DocFirstCase(unittest.TestCase):
    def files(self):
        return (read("SKILL.md"), read("references", "style.md"))

    # Ponytail-style redo: SKILL.md is a short core, so the five paragraphs and the twelve-area list live in
    # style.md only. SKILL.md keep the motto, the no-quota rule, and the 6-point check (guarded in
    # test_skill_text.py) that sums the twelve areas up.

    def test_five_paragraphs_and_anti_trivial(self):
        skill, style = self.files()
        flat = " ".join(style.split())
        for para in PARAS + (TRIVIAL,):
            with self.subTest(para=para[:30]):
                self.assertIn(para, flat)
        for text in self.files():
            self.assertIn("engineering-grade information delivered in caveman-grade vocabulary", " ".join(text.split()))

    def test_twelve_areas_as_expectations(self):
        skill, style = self.files()
        for area in AREAS:
            self.assertIn(area, style)
        self.assertIn("not templates and not a checklist", style)
        for text in self.files():
            self.assertIn("no comment-length limits and no comment-density quotas", text)
        self.assertIn("### The 6-point check", skill)

    def test_goals_are_equal_not_ranked(self):
        for text in self.files():
            flat = " ".join(text.split())
            self.assertIn("### Two equal goals", text)
            self.assertIn(EQUAL, flat)
            self.assertIn("Do not give up useful information for brevity or humor.", flat)
            self.assertIn("Do not give up the caveman voice for length, formality, or a hard topic.", flat)
            self.assertNotIn("Priority order", text)
            for item in ORDER:
                with self.subTest(gone=item):
                    self.assertNotIn(item, text)

    def test_purpose_based_scope(self):
        skill, style = self.files()
        for part in ("Scope follows **purpose**", "Python docstrings", "JSDoc", "Javadoc", "Doxygen", "Go doc comments",
                     "documentation tags", "type declarations", "functional metadata", "executable examples",
                     "error messages"):
            self.assertIn(part, skill)
        self.assertNotIn("Docstrings and string literals stay normal", style)
        self.assertNotIn("and Python docstrings.", skill)

    def test_kept_parts(self):
        skill = self.files()[0]
        for part in ("Ug means the person reading the comment", "## Leave alone", "`.caveman.json`",
                     "Keep technical terms and identifiers", "[style](references/style.md)"):
            self.assertIn(part, skill)

    def test_rule_text_in_installer(self):
        with open(os.path.join(REPO, "install.py"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIsNone(re.search(r"READMEs,\s+docstrings", text))
        self.assertIn("docstrings, and the prose of doc comments", text)

    def test_still_two_files(self):
        found = sorted(os.path.relpath(os.path.join(d, n), SKILL) for d, _, ns in os.walk(SKILL) for n in ns)
        self.assertEqual(found, ["SKILL.md", os.path.join("references", "style.md")])


if __name__ == "__main__":
    unittest.main()
