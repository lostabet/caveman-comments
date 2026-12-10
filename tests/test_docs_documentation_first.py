# SPDX-License-Identifier: MIT
# Check read-me, LANGUAGE.md, web page and safe page tell same scope as skill: purpose, not syntax.
# Docstrings get cave talk now. Docs must say so, say big idea, and list two equal goals with no rank.
# Check both history pages say old docstring skip was AI misread, not new ask.
# Needs only the repo files. Reads, no writes. Fail means a doc drifts from SKILL.md.
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

from tests.test_website import page  # noqa: E402

MOTTO = "Engineering-grade information delivered in caveman-grade vocabulary."
# Two equal goals. Old ranked list (docs first, voice last) is gone: voice was not a goal to drop.
# LANGUAGE.md say "An entertaining caveman voice." where others say "personality", since an old
# test ban that word on that page.
GOALS = ("Thorough documentation.", "Entertaining caveman personality.")
# Old ranked lines. Must not come back anywhere, or docs tell agent voice can lose.
RANKED = ("2. Accurate and complete communication.", "3. Simple language.", "4. Entertaining caveman personality.",
          "4. An entertaining caveman voice.", "Humor comes last")
FAIL = "AI requirements interpretation failure"
NOT_NEW = "not a newly requested feature"
# Shapes that must not leak into pages all can read: mail, home path, keys, private run talk.
LEAKS = (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
         r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)",
         r"(?i)\b(?:harness|worktree|headless worker|dispatcher|ralph)")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    # Line breaks and tags do not count. Curly quote marks turn plain.
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.replace("’", "'").replace("“", '"').replace("”", '"').split())


def words(node):
    return " ".join(node.text().split())


def in_order(test, text, items):
    # Each item must be there, and each must come after the one before it.
    spots = [text.index(item) for item in items]
    test.assertEqual(spots, sorted(spots))


def no_rank(test, text):
    # Two goals tie. Any old ranked line back? Fail, because rank tell agent voice can be dropped.
    for line in RANKED:
        with test.subTest(gone=line):
            test.assertNotIn(line, text)


class SkillAnchorCase(unittest.TestCase):
    # Docs lean on these skill words. Skill lose them? Docs tests mean less, so fail here first.
    def test_skill_still_says_it(self):
        skill = flat(read("skills/caveman-comments/SKILL.md"))
        self.assertIn(MOTTO.rstrip(".").lower(), skill.lower())
        self.assertIn("Scope follows purpose, not syntax", skill.replace("**", ""))
        self.assertIn("Thorough documentation", skill)
        self.assertIn("Entertaining caveman voice", skill)
        self.assertIn("equally mandatory", skill)
        no_rank(self, skill)


class ReadMeCase(unittest.TestCase):
    def setUp(self):
        self.text = read("README.md")
        self.flat = flat(self.text)

    def test_motto_and_goals(self):
        self.assertIn(MOTTO, self.flat)
        self.assertIn("## Documentation first", self.text)
        in_order(self, self.flat, GOALS)
        self.assertIn("mandatory and equal", self.flat)
        no_rank(self, self.flat)
        self.assertIn("no comment-length limits and no comment-density quotas", self.flat)

    def test_purpose_scope(self):
        self.assertIn("Scope follows **purpose**, not syntax.", self.flat)
        row = re.search(r"^\| Ordinary.*\|$", self.text, re.M).group(0)
        cave, same, plain = [cell.strip() for cell in row.strip("|").split("|")]
        for name in ("Python docstrings", "JSDoc", "Javadoc", "Doxygen", "Go doc comments", "file headers"):
            with self.subTest(name=name):
                self.assertIn(name, cave)
        for name in ("identifiers", "documentation tags", "type declarations", "functional metadata",
                     "executable examples"):
            with self.subTest(name=name):
                self.assertIn(name, same)
        for name in ("Chat replies", "commit messages", "READMEs", "standalone docs", "UI text", "error messages"):
            with self.subTest(name=name):
                self.assertIn(name, plain)
        self.assertNotIn("docstring", plain.lower())

    def test_old_exclusion_gone(self):
        self.assertIsNone(re.search(r"identifiers, docstrings, commit messages", self.flat))
        self.assertIn("Comments, docstrings and the prose of doc comments use the caveman voice", self.flat)


class LanguageCase(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/LANGUAGE.md")
        self.flat = flat(self.text)

    def test_motto_and_goals(self):
        self.assertIn(MOTTO.rstrip("."), self.flat)
        self.assertIn("## Documentation first", self.text)
        self.assertNotIn("## Priority order", self.text)
        self.assertIn("## Completion contract", self.text)
        part = self.text.split("## Completion contract", 1)[1]
        in_order(self, part, (GOALS[0], "An entertaining caveman voice."))
        self.assertIn("mandatory and equal", flat(part))
        no_rank(self, self.flat)

    def test_purpose_scope(self):
        self.assertIn("Scope follows **purpose**, not syntax.", self.flat)
        rows = dict(re.findall(r"^\| (Caveman speech|Stays exactly as it is|Normal English) \| (.+) \|$",
                               self.text, re.M))
        self.assertEqual(sorted(rows), ["Caveman speech", "Normal English", "Stays exactly as it is"])
        for name in ("Python docstrings", "JSDoc", "Javadoc", "Doxygen", "Go doc comments"):
            self.assertIn(name, rows["Caveman speech"])
        for name in ("identifiers", "documentation tags", "type declarations", "functional metadata",
                     "executable examples"):
            self.assertIn(name, rows["Stays exactly as it is"])
        for name in ("Chat replies", "READMEs", "standalone docs", "UI text", "error messages"):
            self.assertIn(name, rows["Normal English"])
        self.assertNotIn("docstring", rows["Normal English"].lower())

    def test_old_exclusion_gone(self):
        self.assertNotIn("identifiers and Python docstrings stay in normal", self.flat)
        self.assertNotIn("Only source-code comments:", self.flat)


class SiteCase(unittest.TestCase):
    def test_motto_goals_and_jump(self):
        root = page()
        section = [s for s in root.find("section") if s.attrs.get("aria-labelledby") == "docs-first"]
        self.assertEqual(len(section), 1)
        self.assertIn(MOTTO, words(section[0]))
        self.assertIn("#docs-first", [a.attrs.get("href") for a in root.find("a")])
        # Bullets, not numbers: numbered list would say one goal beat the other.
        self.assertEqual(section[0].find("ol"), [])
        lists = section[0].find("ul", "goals")
        self.assertEqual(len(lists), 1)
        items = [words(li) for li in lists[0].find("li")]
        self.assertEqual(items, list(GOALS))
        no_rank(self, words(section[0]))

    def test_scope_lists(self):
        root = page()
        lists = {cls: words(root.find("ul", cls)[0]) for cls in ("caveman-scope", "normal-scope", "alone-scope")}
        self.assertIn("Python docstrings", lists["caveman-scope"])
        self.assertIn("JSDoc", lists["caveman-scope"])
        self.assertNotIn("docstring", lists["normal-scope"].lower())
        self.assertNotIn("docstring", lists["alone-scope"].lower())
        self.assertIn("standalone docs", lists["normal-scope"])
        self.assertIn("executable examples", lists["alone-scope"])
        self.assertIn("Scope follows purpose, not syntax.", words(root))


class SafetyCase(unittest.TestCase):
    def test_no_old_exclusion(self):
        text = flat(read("docs/SAFETY.md"))
        self.assertNotIn("Python docstrings and string literals stay in normal", text)
        self.assertIn("Error messages and other string literals stay in normal English", text)
        self.assertIn("published pages will be in caveman speech", text)


class HistoryCase(unittest.TestCase):
    def test_dev_history_names_the_failure(self):
        text = read("DEVELOPMENT_HISTORY.md")
        head = "## The docstring exclusion: an AI requirements interpretation failure\n"
        self.assertIn(head, text)
        body = flat(text.split(head, 1)[1].split("\n## ", 1)[0])
        for part in (FAIL, NOT_NEW, "0dc45d5", "2c1b99c", MOTTO.rstrip("."), "(#what-nate-contributed)",
                     "No live test of the corrected docstring behaviour"):
            with self.subTest(part=part):
                self.assertIn(part, body)

    def test_qa_history_names_the_failure(self):
        text = read("docs/QA_HISTORY.md")
        head = "## Phase 9: the docstring exclusion was a requirements failure\n"
        self.assertIn(head, text)
        self.assertIn("(#phase-9-the-docstring-exclusion-was-a-requirements-failure)", text)
        body = flat(text.split(head, 1)[1].split("\n## ", 1)[0])
        for part in (FAIL, NOT_NEW, "0dc45d5", "2c1b99c", "no longer a pass",
                     "No live test of the corrected docstring behaviour"):
            with self.subTest(part=part):
                self.assertIn(part, body)

    def test_no_leaks(self):
        for name in ("DEVELOPMENT_HISTORY.md", "docs/QA_HISTORY.md", "README.md", "docs/LANGUAGE.md",
                     "docs/SAFETY.md", "site/index.html", "changes/docs-documentation-first.md"):
            # Web page shows install paths as `~/...` on purpose. That one shape is fine there.
            shapes = [s for s in LEAKS if not (name == "site/index.html" and "~/" in s)]
            for shape in shapes:
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, read(name)))


class ChangeCase(unittest.TestCase):
    def test_record_shape(self):
        text = read("changes/docs-documentation-first.md")
        self.assertTrue(text.startswith("# "))
        in_order(self, text, ("\n## What\n", "\n## Why\n", "\n## Verification\n", "\n## Limitations\n"))


if __name__ == "__main__":
    unittest.main()
