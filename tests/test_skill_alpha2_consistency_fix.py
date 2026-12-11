# SPDX-License-Identifier: MIT
"""Check skill text fixes four alpha.1 flaws: thin docs, wrong Ug, voice swings, and props hiding real names.

Each test reads `SKILL.md` and `references/style.md` straight from repo and
looks for rule words. Needs only standard library. Reads files, writes
nothing. Fail means a rule fell out of the skill text, so agents (Codex most
of all) can slide back to the old flaw. Ug change rule wording in the skill?
Change the matching words here too, but keep what each test guards.
"""
import os
import re
import unittest

SKILL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills", "caveman-comments")

# Stone-age props agents once forced in place of real names. Wrong samples use them; right samples and
# depth samples must not lean on them.
PROPS = ("rock", "cave", "fire", "meat")


def read(*parts):
    """Give back text of one skill file.

    Args:
        parts: Path pieces under the skill folder, like ("references", "style.md").

    Returns:
        str: Whole file text.

    Raises:
        OSError: File is missing or cannot be read. Test then errors, which is right:
            skill must ship both files.
    """
    with open(os.path.join(SKILL, *parts), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    """Squash all runs of white space to one space, so line wraps do not break phrase search."""
    return " ".join(text.split())


def fences(text, lang):
    """Give back body of every fenced code block tagged `lang`, in file order."""
    return re.findall(r"```" + re.escape(lang) + r"\n(.*?)```", text, re.S)


class DepthCase(unittest.TestCase):
    """Documentation First must say how deep to go, not only what to cover.

    Ponytail-style redo cut SKILL.md to a short core: its 6-point check is the short form, and the long
    "How deep to go" part now live in style.md beside the cover list. So depth checks read style.md,
    and `tests/test_skill_text.py` guard the 6-point check in SKILL.md.
    """

    def test_skill_has_depth_part_in_right_spot(self):
        text = read("references", "style.md")
        # Depth part sits after the cover list and before the two-equal-goals part.
        spots = [text.index(h) for h in ("### What good documentation covers", "### How deep to go",
                                         "### Two equal goals")]
        self.assertEqual(spots, sorted(spots))
        self.assertIn("### The 6-point check", read("SKILL.md"))

    def test_each_depth_area_is_spelled_out(self):
        text = read("references", "style.md")
        part = text.split("### How deep to go", 1)[1].split("### Two equal goals", 1)[0]
        for label in ("**File headers:**", "**Function and method docstrings:**", "**Constants:**",
                      "**Error handling:**", "**Non-obvious logic:**", "**Inline comments:**"):
            self.assertIn(label, part)
        body = flat(part)
        # Words that make each area concrete, so a 1-line docstring cannot pass.
        for word in ("what each parameter means", "what it returns", "side effects",
                     "which errors it raises or returns", "its unit", "why it has this value",
                     "what happens next", "why it is done this way", "every source file starts",
                     "how it is used or run"):
            with self.subTest(word=word):
                self.assertIn(word, body)

    def test_one_line_docstring_is_named_as_not_enough(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            with self.subTest(file=name[-1]):
                self.assertRegex(flat(read(*name)), r"one-line docstring that (only )?restates? the (function )?name is not documentation")
        self.assertIn("could a developer new to this project maintain it from these comments alone",
                      flat(read("SKILL.md")))

    def test_style_shows_thin_and_enough_in_each_language(self):
        text = read("references", "style.md")
        self.assertIn("## Depth: too thin versus enough", text)
        for lang in ("python", "js", "c", "sh"):
            with self.subTest(lang=lang):
                blocks = fences(text, lang)
                # Need a thin sample and a full sample in each language. No license line in any sample:
                # bot copy samples, and bot must not stamp a license on code that Ug did not ask for.
                self.assertFalse(any("SPDX-License-Identifier" in b for b in blocks))
                biggest = max(len(b.splitlines()) for b in blocks)
                self.assertGreaterEqual(biggest, 10)
        self.assertIn("do not copy their phrases", text)

    def test_full_python_sample_documents_everything(self):
        block = [b for b in fences(read("references", "style.md"), "python") if "def load_settings" in b
                 and "Raises:" in b][0]
        for part in ("Args:", "Returns:", "Raises:", "DEFAULTS =", "except FileNotFoundError:"):
            self.assertIn(part, block)


class UgCase(unittest.TestCase):
    """Ug is the developer being told what to do, never the end user or narrator."""

    def test_skill_has_who_is_ug_rule(self):
        text = read("SKILL.md")
        self.assertIn("### Who is Ug", text)
        rule = flat(text.split("### Who is Ug", 1)[1].split("###", 1)[0])
        for word in ("ONLY the developer who reads or maintains", "NEVER", "end user", "CLI", "UI",
                     "narrator", "plain description of behavior", 'Call that person "user"'):
            with self.subTest(word=word):
                self.assertIn(word, rule)
        # Old paragraph stays word for word.
        self.assertIn("Do not use Ug as the narrator or when simply describing what the code does.", text)

    def test_who_is_ug_sits_under_voice(self):
        text = read("SKILL.md")
        # "## Documentation first" left SKILL.md in the ponytail-style redo; next part after Voice is now
        # "## Caveman at work".
        spots = [text.index(h) for h in ("## Voice", "### Who is Ug", "## Caveman at work")]
        self.assertEqual(spots, sorted(spots))

    def test_style_has_right_and_wrong_ug(self):
        text = read("references", "style.md")
        self.assertIn("## Who is Ug: right and wrong", text)
        part = text.split("## Who is Ug: right and wrong", 1)[1].split("\n## ", 1)[0]
        body = flat(part)
        for word in ("end user of the CLI", "narrator", "plain description of behavior"):
            self.assertIn(word, body)
        # Each wrong line must have a right line right after it, and right line has no Ug.
        pairs = re.findall(r"Wrong: (.*)\n.*Right: (.*)", part)
        self.assertGreaterEqual(len(pairs), 3)
        for wrong, right in pairs:
            with self.subTest(wrong=wrong):
                self.assertIn("Ug", wrong)
                self.assertNotIn("Ug", right)
        # Right samples that do use Ug tell the maintainer to act.
        self.assertIn("Ug no touch", part)
        self.assertIn("Ug change", part)

    def test_end_user_wrong_sample_is_a_cli_flag(self):
        part = read("references", "style.md").split("## Who is Ug: right and wrong", 1)[1]
        self.assertRegex(part, r"Wrong: Ug type --\w+")
        self.assertRegex(part, r"Right: User pass --\w+")


class PropCase(unittest.TestCase):
    """Props like rock and fire are allowed, never forced, and never stand in for the real technical name.

    Old rule said "avoid props, only rarely", which read as near-ban. Owner call for alpha.2: imagery is
    neither required nor banned. What still must hold: prop never hide what the thing really is.
    """

    def test_rule_in_both_files(self):
        for name in (("SKILL.md",), ("references", "style.md")):
            text = read(*name)
            with self.subTest(file=name[-1]):
                self.assertIn("Prehistoric imagery: allowed, never forced", text)
                rule = flat(text.split("Prehistoric imagery: allowed, never forced", 1)[1])
                self.assertIn("rock, cave, fire", rule)
                self.assertIn("It is not mandatory and not forbidden.", rule)
                self.assertIn("every technical fact stays exact", rule)
                self.assertRegex(rule, r"(never let a prop replace|a prop never replaces) the real technical name")
                # Old near-ban wording must stay gone.
                self.assertNotIn("Plain words over props", text)
                self.assertNotIn("allowed only rarely", text)

    def test_style_prop_samples_fix_props(self):
        part = read("references", "style.md").split("## Prehistoric imagery: allowed, never forced", 1)[1]
        part = part.split("\n## ", 1)[0]
        pairs = re.findall(r"Wrong: (.*)\n.*Right: (.*)", part)
        self.assertGreaterEqual(len(pairs), 2)
        for wrong, right in pairs:
            with self.subTest(wrong=wrong):
                self.assertTrue(any(p in wrong.lower() for p in PROPS))
                self.assertFalse(any(re.search(r"\b" + p + r"\b", right.lower()) for p in PROPS))

    def test_depth_samples_carry_no_props(self):
        # Samples agents copy from must not teach props by accident.
        part = read("references", "style.md").split("## Depth: too thin versus enough", 1)[1]
        for prop in PROPS + ("club", "mammoth"):
            with self.subTest(prop=prop):
                self.assertIsNone(re.search(r"\b" + prop + r"\b", part.lower()))


class VoiceCase(unittest.TestCase):
    """Voice must stay at one steady level across a whole file."""

    def test_same_voice_rule_in_both_files(self):
        self.assertIn("### Same voice everywhere", read("SKILL.md"))
        for name in (("SKILL.md",), ("references", "style.md")):
            with self.subTest(file=name[-1]):
                text = flat(read(*name))
                self.assertIn("plain English for long", text.replace("normal English", "plain English"))
                self.assertIn("heavy baby talk", text)

    def test_samples_fit_in_modelfile(self):
        # install.py wraps both files in Ollama `SYSTEM """ ... """`. Three double quotes inside
        # would end that block early, so Python samples use three single quotes instead.
        for name in (("SKILL.md",), ("references", "style.md")):
            with self.subTest(file=name[-1]):
                self.assertNotIn('"""', read(*name))

    def test_samples_are_not_old_tables(self):
        text = read("references", "style.md")
        self.assertNotIn("|---|", text)
        self.assertNotIn("## Examples", text)


if __name__ == "__main__":
    unittest.main()
