# SPDX-License-Identifier: MIT
# Page must tell truth on small skill: same samples as read-me, real runs, real paths, firm fence.
import ast
import contextlib
import io
import os
import re
import shlex
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402
from tests.test_website import page, read  # noqa: E402

FENCE = re.compile(r"^```(\w*)\n(.*?)\n```$", re.M | re.S)
MOVERS = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME")


def words(node):
    return " ".join(node.text().split())


def code(cls):
    found = page().find("code", cls)
    assert len(found) == 1, cls
    return found[0].text()


def articles():
    return {a.attrs["data-agent"]: a for a in page().find("article", "agent")}


def runs(node, cls):
    # Each shown `install.py` line, as list of args.
    out = []
    for block in node.find("code", cls):
        for line in block.text().splitlines():
            head, tool, *rest = shlex.split(line)
            assert (head, tool) == ("python3", "install.py"), line
            out.append(rest)
    return out


@contextlib.contextmanager
def fake_home():
    # Blank home, and no hand-set host homes. Real home stays safe.
    with tempfile.TemporaryDirectory() as home:
        env = {k: v for k, v in os.environ.items() if k not in MOVERS}
        env.update(HOME=home, USERPROFILE=home)
        with mock.patch.dict(os.environ, env, clear=True):
            yield home


def call(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = install.main(argv)
    return status, out.getvalue()


def tree(top):
    return sorted(os.path.join(folder, name) for folder, folders, names in os.walk(top)
                  for name in folders + names)


class SampleCase(unittest.TestCase):
    def test_same_as_read_me(self):
        blocks = FENCE.findall(read("README.md"))
        for lang, kind in (("html", "styles"), ("python", "retry")):
            with self.subTest(kind=kind):
                before, after = [body for tag, body in blocks if tag == lang]
                self.assertEqual(code(kind + "-before"), before)
                self.assertEqual(code(kind + "-after"), after)

    def test_retry_code_stays_the_same(self):
        before, after = code("retry-before"), code("retry-after")
        self.assertNotEqual(before, after)
        self.assertEqual(ast.dump(ast.parse(before)), ast.dump(ast.parse(after)))

    def test_says_hand_made(self):
        text = words(page())
        self.assertIn("Styles.html", text)
        self.assertIn("retry_cache.py", text)
        self.assertIn("written by hand and are not recorded output from a model", text)


class RunCase(unittest.TestCase):
    def test_every_agent_has_its_runs(self):
        found = articles()
        self.assertEqual(sorted(found), sorted(install.AGENTS))
        for agent, node in found.items():
            with self.subTest(agent=agent):
                self.assertEqual(runs(node, "install"), [["--agent", agent, "--dry-run"], ["--agent", agent]])
                self.assertEqual(runs(node, "uninstall"), [["uninstall", "--agent", agent]])

    def test_aliases_named(self):
        found = articles()
        for alias, agent in install.ALIASES.items():
            with self.subTest(alias=alias):
                self.assertIn("--agent " + alias, words(found[agent]))

    def test_shown_runs_work(self):
        # Run each line as shown: look first writes nothing, take-out leaves home blank.
        for agent, node in articles().items():
            with self.subTest(agent=agent), fake_home() as home:
                look, put = runs(node, "install")
                self.assertEqual(call(look)[0], 0)
                self.assertEqual(tree(home), [])
                self.assertEqual(call(put)[0], 0)
                self.assertTrue(tree(home))
                self.assertEqual(call(runs(node, "uninstall")[0])[0], 0)
                self.assertEqual(tree(home), [])

    def test_shown_paths_are_real(self):
        for agent, node in articles().items():
            with self.subTest(agent=agent), fake_home():
                spot = install.spot_for(agent, "user")
                want = [spot.skill, *spot.own, *([spot.block] if spot.block else [])]
                self.assertEqual([p.text() for p in node.find("code", "path")],
                                 ["~/" + spot.rel(path) for path in want])

    def test_cursor_extra_step_is_true(self):
        with fake_home():
            _, said = call(["--agent", "cursor"])
        self.assertIn("not active yet", said)
        self.assertIn("paste", words(articles()["cursor"]))
        with fake_home(), tempfile.TemporaryDirectory() as project:
            self.assertEqual(call(["--agent", "cursor", "--project", project])[0], 0)
            rule = ".cursor/rules/caveman-comments.mdc"
            self.assertTrue(os.path.isfile(os.path.join(project, *rule.split("/"))))
        self.assertIn(rule, words(articles()["cursor"]))

    def test_named_flags_are_real(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            install.main(["--help"])
        flag = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
        self.assertEqual(set(flag.findall(page().text())) - set(flag.findall(out.getvalue())), set())


class FenceCase(unittest.TestCase):
    def items(self, cls):
        found = page().find("ul", cls)
        self.assertEqual(len(found), 1)
        return " | ".join(words(item) for item in found[0].find("li"))

    def test_lists_match_skill(self):
        skill = read("skills", "caveman-comments", "SKILL.md")
        for cls, names in (
            ("caveman-scope", ("file headers", "function descriptions", "inline comments", "Python docstrings",
                               "JSDoc", "Javadoc", "Doxygen", "Go doc comments")),
            ("normal-scope", ("chat replies", "reasoning", "commit messages", "READMEs", "error messages",
                              "UI text")),
            ("alone-scope", ("shebang", "encoding", "SPDX", "noqa", "type: ignore", "eslint-disable",
                             "TODO", "doc tags", "URLs", "commented-out code", "identifiers",
                             "documentation tags", "type declarations", "functional metadata",
                             "executable examples")),
        ):
            shown = self.items(cls).lower()
            for name in names:
                with self.subTest(cls=cls, name=name):
                    self.assertIn(name.lower(), shown)
                    self.assertIn(name.lower(), skill.lower())
        # Docstrings get cave talk now. They must not sit in the plain list.
        self.assertNotIn("docstring", self.items("normal-scope").lower())

    def test_off_switch(self):
        self.assertEqual(code("config"), '{"enabled": false}')
        self.assertIn(".caveman.json", words(page()))


class ClaimCase(unittest.TestCase):
    def test_says_what_it_must(self):
        text = words(page())
        for line in ("Big words bad. Short words good. Code stays the same.",
                     "Install once. Code normally. Get caveman comments.", "0.1.0-alpha.1",
                     "Only Claude Code and Codex have live tests, on Linux under WSL.", "nothing enforces it",
                     "without warranty of any kind", "version control"):
            with self.subTest(line=line):
                self.assertIn(line, text)

    def test_no_old_tool_talk(self):
        # Old v1 engine words must stay gone. Plain word "hooks" was banned here too, back when only the
        # old engine had hooks. Owner then OK'd context-only hooks, and page must name them. So ban now
        # hits the hook kinds that block or check work (`PostToolUse`, `PreToolUse`, `Stop` hook),
        # which owner pushed off. Ug no add those back to the page.
        for name in ("index.html", "app.js"):
            text = read("site", name).lower()
            for word in ("caveman.py", "--variant", "--enforcement", "variants", "practical+", "strict+",
                         "preserve", "restore", "checker", "syllable", "pronouncing", "posttooluse",
                         "pretooluse", "stop hook", "blocking hook"):
                with self.subTest(name=name, word=word):
                    self.assertNotIn(word, text)

    def test_no_leaks(self):
        for name in ("index.html", "style.css", "app.js"):
            text = read("site", name)
            self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.\w+|/home/|/Users/|[A-Z]:\\", text), name)


if __name__ == "__main__":
    unittest.main()
