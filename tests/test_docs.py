# SPDX-License-Identifier: MIT
# what the front docs show must match what the code does
import contextlib
import io
import json
import os
import re
import shlex
import tempfile
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import caveman
import install
from cave import config, words
from cave.lex import BY_EXT

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = (
    "README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "THIRD_PARTY_NOTICES.md",
    "docs/VARIANTS.md", "docs/SAFETY.md", "docs/PRIVACY.md", "docs/COMPATIBILITY.md",
    "docs/GOVERNANCE.md", "docs/INSTALL.md",
)


def read(name):
    with open(os.path.join(TOP, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    return " ".join(read(name).split())


def rows(text, head):
    # the rows of each grid whose top row is `head`
    out, on = [], False
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.startswith("|"):
            on = False
        elif cells == head:
            on = True
        elif on and set(line) - set("|-: "):
            out.append(cells)
    return out


def blocks(text, kind):
    return re.findall(r"^```" + kind + r"\n(.*?)^```$", text, re.M | re.S)


def slugs(text):
    # the marks a web view makes from each head line
    text = re.sub(r"^```.*?^```$", "", text, flags=re.M | re.S)
    heads = re.findall(r"^#+ +(.*)$", text, re.M)
    return {re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-") for head in heads}


class LinkCase(unittest.TestCase):
    def test_links(self):
        for name in DOCS:
            folder = os.path.dirname(os.path.join(TOP, name))
            for link in re.findall(r"\]\(([^)]+)\)", read(name)):
                if link.startswith("https://"):
                    continue
                with self.subTest(file=name, link=link):
                    path, _, mark = link.partition("#")
                    full = os.path.normpath(os.path.join(folder, path)) if path else os.path.join(TOP, name)
                    self.assertTrue(os.path.isfile(full))
                    if mark:
                        with open(full, encoding="utf-8") as handle:
                            self.assertIn(mark, slugs(handle.read()))

    def test_no_private_text(self):
        for name in DOCS:
            if name == "THIRD_PARTY_NOTICES.md":
                continue
            with self.subTest(file=name):
                self.assertNotRegex(read(name), r"/home/|/Users/|[\w.+-]+@[\w-]+\.[a-z]{2,}")


class FrontCase(unittest.TestCase):
    def test_tag_line(self):
        line = "Big words bad. Short words good. Code stays the same."
        self.assertIn("**{}**".format(line), read("README.md"))
        self.assertEqual(words.check(line, "strict"), [])

    def test_cave_side_is_short(self):
        found = rows(read("README.md"), ["Caveman", "Plain English"])
        self.assertGreater(len(found), 8)
        for cave, plain in found:
            with self.subTest(text=cave):
                self.assertEqual(words.check(cave, "strict"), [])
                self.assertTrue(plain)

    def test_must_say(self):
        text = flat("README.md")
        for part in (
            "not a standalone app", "without warranty", "Use version control",
            "Other adapters have not been run inside a live agent", "English only",
        ):
            self.assertIn(part, text)
        self.assertIn("Inbound equals outbound", flat("CONTRIBUTING.md"))
        self.assertIn("private vulnerability reporting", flat("SECURITY.md"))

    def test_six_variants(self):
        names = [row[0].split()[0].strip("`") for row in rows(read("README.md"), ["Variant", "Words", "Old comments"])]
        self.assertEqual(sorted(names), sorted(install.VARIANTS))
        base = "`{}+{}` (default)".format(config.DEFAULTS["mode"], config.DEFAULTS["existing"])
        self.assertIn(base, read("README.md"))

    def test_keys_and_base(self):
        found = rows(read("docs/VARIANTS.md"), ["Key", "Values", "Default", "Decides"])
        self.assertEqual({row[0].strip("`") for row in found}, set(config.CHOICES))
        for key, values, base, _ in found:
            key = key.strip("`")
            self.assertEqual(set(re.findall(r"`(\w+)`", values)), set(config.CHOICES[key]))
            self.assertEqual(base.strip("`"), config.DEFAULTS[key])

    def test_agents(self):
        said = flat("README.md").split("`--agent` takes ", 1)[1].split(". Use ", 1)[0]
        self.assertEqual(set(re.findall(r"`([a-z]+)`", said)), set(install.AGENTS) | set(install.ALIASES))
        grid = rows(read("docs/COMPATIBILITY.md"), ["Agent (`--agent`)", "Installs skill", "Rules at start",
                                                    "Check of new comments"])
        names = [name for row in grid for name in re.findall(r"`([a-z]+)`", row[0])]
        self.assertEqual(sorted(names), sorted((*install.AGENTS, *install.ALIASES)))

    def test_file_names(self):
        grid = rows(read("docs/COMPATIBILITY.md"), ["Language", "File names", "Notes"])
        said = {ext for row in grid for part in re.findall(r"`([^`]+)`", row[1]) for ext in part.split()}
        self.assertEqual({ext for ext in said if ext.startswith(".")}, set(BY_EXT))

    def test_examples(self):
        text = read("docs/VARIANTS.md").split("## Examples", 1)[1]
        both, practical = text.split("These pass `practical` but not `strict`", 1)
        for _, short in rows(both, ["Long", "Caveman"]):
            for mode in config.CHOICES["mode"]:
                with self.subTest(text=short, mode=mode):
                    self.assertEqual(words.check(short, mode), [])
        found = rows(practical, ["Long", "Caveman"])
        self.assertTrue(found)
        for _, short in found:
            with self.subTest(text=short):
                self.assertEqual(words.check(short, "practical"), [])
                self.assertTrue(words.check(short, "strict"))


class RunCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.root = os.path.realpath(hold.name)
        patch = mock.patch.object(config, "VARIANT_PATH", os.path.join(self.root, "none.json"))
        patch.start()
        self.addCleanup(patch.stop)

    def put(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def test_before_and_after(self):
        before, after = blocks(read("README.md"), "python")
        self.assertEqual(before.split("\n")[1:], after.split("\n")[1:])
        self.put("src/a.py", before)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = caveman.main(["--root", self.root, "check", "src/a.py"])
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), blocks(read("README.md"), "text")[0])
        for mode in config.CHOICES["mode"]:
            self.assertEqual(words.check(after.split("\n")[0][1:], mode), [])

    def test_shown_config(self):
        found = blocks(read("README.md"), "json") + blocks(read("docs/VARIANTS.md"), "json")
        self.assertEqual(len(found), 2)
        for text in found:
            with self.subTest(text=text):
                self.put(config.PROJECT_FILE, text)
                self.assertTrue(config.load(self.root).enabled)
                self.assertEqual(set(json.loads(text)) - set(config.CHOICES), {"enabled"})

    def test_shown_install_lines(self):
        count = 0
        for name in DOCS:
            for line in read(name).splitlines():
                if not line.startswith("    python3 install.py"):
                    continue
                with self.subTest(file=name, line=line.strip()):
                    argv = shlex.split(line)[2:]
                    argv = [arg for arg in argv if arg != "--dry-run"] + ["--dry-run", "--project", self.root]
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        code = install.main(argv)
                    self.assertEqual(code, 0, err.getvalue())
                count += 1
        self.assertGreater(count, 4)
        self.assertEqual(os.listdir(self.root), [])


class NoticeCase(unittest.TestCase):
    def test_word_list_terms(self):
        # all of the terms must ride with the note we give
        def bare(text):
            return " ".join(text.split())

        terms = read("skill/caveman-comments/data/cmudict.LICENSE")
        start = terms.index("Redistribution and use")
        self.assertIn(bare(terms[start:]), flat("THIRD_PARTY_NOTICES.md"))


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, "rb") as handle:
            data = handle.read()
        for token in tokenize.tokenize(io.BytesIO(data).readline):
            text = token.string
            if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text:
                continue
            with self.subTest(line=token.start[0]):
                self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
