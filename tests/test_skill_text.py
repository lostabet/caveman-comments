# SPDX-License-Identifier: MIT
# Skill text is whole product. Hold it to its promises.
import os
import re
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "caveman-comments")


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
        self.assertIn("Scope follows **purpose**, not syntax.", text)
        for word in ("chat replies", "commit messages", "READMEs", "error messages", "identifiers", "Python docstrings"):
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

    def test_description_fires_on_plain_coding_work(self):
        # Agent pick skill from description alone. Must fire on normal edit and refactor, even with no "comment" ask.
        head = read("SKILL.md").split("---")[1]
        for word in ("all normal coding work", "even when nobody mentions comments", "edit", "refactor", "fix",
                     "equally mandatory"):
            self.assertIn(word, head)

    def test_completion_contract(self):
        text = read("SKILL.md")
        self.assertIn("## Completion contract (mandatory)", text)
        part = " ".join(text.split("## Completion contract (mandatory)", 1)[1].split("\n## ", 1)[0].split())
        for word in ("**equally mandatory**", "Apply it automatically.", "new files", "refactors",
                     "### The 6-point check", "reread every new or modified source file",
                     "Fix every omission", "No quotas and no excuses.", "self-documenting"):
            with self.subTest(word=word):
                self.assertIn(word, part)
        # Old 16-label prose wall became the 6-point check. Each point must still be there, in order.
        labels = ("File, run, exit codes", "Every function contract", "Constants and units",
                  "Destructive boundaries", "Tricky logic, edge cases, known limits", "Voice and Ug self-check")
        spots = []
        for number, label in enumerate(labels, 1):
            with self.subTest(label=label):
                self.assertIn("{}. **{}:**".format(number, label), part)
                spots.append(part.index("**" + label + ":**"))
        self.assertEqual(spots, sorted(spots))
        # Facts the old labels named still live inside the six points.
        for word in ("exit code", "each parameter", "side effects", "which errors it raises", "its unit",
                     "what goes and what stays", "whether any undo exists", "races", "hard links", "names Ug"):
            with self.subTest(word=word):
                self.assertIn(word, part)

    def test_two_goals_equal_and_voice_not_subordinate(self):
        text = " ".join(read("SKILL.md").split())
        self.assertIn("The two goals are equal. Neither ranks above the other", text)
        self.assertIn("Plain, formal English comments fail this skill even when they are complete.", text)
        self.assertNotIn("Priority order", text)
        self.assertNotIn("4. Entertaining caveman personality.", text)

    def test_self_sufficient(self):
        # SKILL.md alone must carry grammar, Ug, imagery and real samples. style.md only add more.
        text = read("SKILL.md")
        for head in ("### Caveman grammar", "### Who is Ug", "### Prehistoric imagery: allowed, never forced",
                     "## Caveman at work", "## Red Flags", "## When to read references/style.md"):
            self.assertIn(head, text)
        self.assertIn("Ug means YOU: the human developer who reads the source code", text)
        for lang in ("python", "sh", "js"):
            self.assertIn("```" + lang + "\n", text)
        # Long samples moved to style.md, which must still hold them in every language.
        style = read("references", "style.md")
        for lang in ("python", "go", "sh", "js", "html", "bash", "c", "css"):
            self.assertIn("```" + lang + "\n", style)

    def test_deletes_ug_and_plain_words_in_skill_alone(self):
        # Retest holes: quiet deletes, instructions with no Ug, slang. SKILL.md alone must close all three.
        text = " ".join(read("SKILL.md").split())
        for word in ("**Destructive boundaries:**", "Ug is required, not optional.", "## Red Flags",
                     "five-year-old", "Opaque slang and idioms", "Simple language does not mean short explanations.",
                     "Implicit deletion fails.", "no undo"):
            with self.subTest(word=word):
                self.assertIn(word, text)
        self.assertIn("### Ug in full sentences", read("references", "style.md"))


if __name__ == "__main__":
    unittest.main()
