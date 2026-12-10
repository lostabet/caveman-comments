# SPDX-License-Identifier: MIT
# Docs must tell truth: links land, flags real, law files clean, no old big tool talk.
import ast
import contextlib
import glob
import io
import json
import os
import re
import shlex
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402

VERSION = "0.1.0-alpha.1"
# Hand-written docs only. `CHANGELOG.md` and `docs/FEATURES.md` get made by tool.
DOCS = sorted(
    os.path.relpath(path, REPO).replace(os.sep, "/")
    for pattern in ("*.md", "docs/*.md", "skills/**/*.md", "changes/*.md")
    for path in glob.glob(os.path.join(REPO, pattern), recursive=True)
    if os.path.basename(path) not in ("CHANGELOG.md", "FEATURES.md", "CLAUDE.md")
)
# Change notes may tell of old times. Rest must tell of now.
NOW = [name for name in DOCS if not name.startswith("changes/")]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
FLAG = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
FENCE = re.compile(r"^```(\w*)\n(.*?)^```$", re.M | re.S)


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def anchors(text):
    # Make jump names from heads, like `GitHub` does.
    heads = re.findall(r"^#+ +(.+?) *$", FENCE.sub("", text), re.M)
    return {re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-") for head in heads}


def commands():
    # Each `install.py` run shown in docs, as list of args.
    for name in NOW:
        for line in read(name).splitlines():
            found = re.match(r"\s*(?:python3?|py) install\.py\b(.*)$", line)
            if found:
                yield name, shlex.split(found.group(1), comments=True)


def help_text():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            install.main(["--help"])
        except SystemExit:
            pass
    return out.getvalue()


class LinkCase(unittest.TestCase):
    def test_local_links_land(self):
        for name in DOCS:
            for link in LINK.findall(FENCE.sub("", read(name))):
                if re.match(r"[a-z]+:", link):
                    continue
                with self.subTest(doc=name, link=link):
                    path, _, jump = link.partition("#")
                    goal = os.path.normpath(os.path.join(REPO, os.path.dirname(name), path)) if path \
                        else os.path.join(REPO, name)
                    self.assertTrue(os.path.exists(goal), "no such file")
                    if jump:
                        self.assertIn(jump, anchors(read(os.path.relpath(goal, REPO).replace(os.sep, "/"))))


class FlagCase(unittest.TestCase):
    def test_named_flags_are_real(self):
        real = set(FLAG.findall(help_text()))
        self.assertIn("--agent", real)
        for name in NOW:
            text = read(name)
            # These two pages show no flags but ours. Elsewhere, look just at lines that name the tool.
            if name not in ("README.md", "docs/INSTALL.md"):
                text = "\n".join(line for line in text.splitlines() if "install.py" in line)
            with self.subTest(doc=name):
                self.assertEqual(set(FLAG.findall(text)) - real, set())

    def test_all_flags_are_told(self):
        text = read("docs/INSTALL.md")
        for flag in FLAG.findall(help_text()):
            self.assertIn("`" + flag, text)

    def test_shown_runs_parse(self):
        runs = list(commands())
        self.assertTrue(runs)
        for name, argv in runs:
            with self.subTest(doc=name, argv=argv):
                install._parser().parse_args(argv)

    def test_all_agents_are_told(self):
        for name in ("README.md", "docs/INSTALL.md"):
            text = read(name)
            for agent in install.AGENTS + tuple(install.ALIASES):
                with self.subTest(doc=name, agent=agent):
                    self.assertIn("`{}`".format(agent), text)


class LawCase(unittest.TestCase):
    def test_sbom(self):
        text = read("sbom.spdx.json")
        self.assertNotIn("cmudict", text.lower())
        doc = json.loads(text)
        self.assertEqual([(p["name"], p["versionInfo"], p["licenseDeclared"]) for p in doc["packages"]],
                         [("caveman-comments", VERSION, "MIT")])
        self.assertTrue(doc["name"].endswith(VERSION))
        self.assertTrue(doc["documentNamespace"].endswith(VERSION))

    def test_no_word_list_left(self):
        for name in ("REUSE.toml", "THIRD_PARTY_NOTICES.md", "README.md"):
            with self.subTest(name=name):
                for word in ("cmudict", "pronouncing dictionary"):
                    self.assertNotIn(word, read(name).lower())

    def test_core_files_stay(self):
        for name in ("LICENSE", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md"):
            self.assertTrue(read(name).strip(), name)
        self.assertIn("MIT License", read("LICENSE"))


class TruthCase(unittest.TestCase):
    def test_no_old_tool_talk(self):
        gone = ("caveman.py", "--variant", "--enforcement", "--strict-block", "--no-hooks", "variant.json",
                "practical+", "strict+", "six variants", "VARIANTS.md", "HOOKS.md")
        for name in NOW:
            text = read(name).lower()
            for word in gone:
                with self.subTest(doc=name, word=word):
                    self.assertNotIn(word.lower(), text)

    def test_host_pages_claim_no_hook_or_checker(self):
        for name in ("docs/HOSTS.md", "docs/COMPATIBILITY.md"):
            with self.subTest(doc=name):
                self.assertIsNone(re.search(r"\bhooks?\b|checker", read(name), re.I))

    def test_readme_says_what_it_must(self):
        text = " ".join(read("README.md").split())
        for words in ("Big words bad. Short words good. Code stays the same.",
                      "Install once. Code normally. Get caveman comments.", "| Caveman | Plain English |",
                      "without warranty of any kind", "version control", "Styles.html", "retry_cache.py", VERSION):
            self.assertIn(words, text)

    def test_shown_code_stays_the_same(self):
        # `retry_cache.py` before and after: notes change, code does not.
        blocks = [body for lang, body in FENCE.findall(read("README.md")) if lang == "python"]
        self.assertEqual(len(blocks), 2)
        before, after = blocks
        self.assertNotEqual(before, after)
        self.assertEqual(ast.dump(ast.parse(before)), ast.dump(ast.parse(after)))


if __name__ == "__main__":
    unittest.main()
