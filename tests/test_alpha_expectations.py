# SPDX-License-Identifier: MIT
# Read-me and web page must say true thing: this is first try, it has known flaws, and here is where to tell us.
# Also check install words still match tool, and big law and past files still stand.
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
from tests.test_website import Node, page  # noqa: E402

HOME_URL = "https://github.com/lostabet/caveman-comments"
ISSUES = HOME_URL + "/issues/new/choose"
DISCUSSIONS = HOME_URL + "/discussions"
ADVISORY = HOME_URL + "/security/advisories/new"
# Four flaws we own up to. Same words on both pages, so Ug can grep them.
LIMITS = ("Inconsistent creative quality", "Occasional incorrect Ug usage", "No claim of perfect accuracy",
          "No claim of universal compatibility")
MOVERS = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    return " ".join(text.replace("’", "'").split())


def part(text, head):
    # Text under one `##` head, up to next `##` head.
    found = re.search(r"^## " + re.escape(head) + r"\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert found, head
    return found.group(1)


def section(name):
    found = [s for s in page().find("section") if s.attrs.get("aria-labelledby") == name]
    assert len(found) == 1, name
    return found[0]


def hrefs(node):
    return [a.attrs.get("href") for a in node.find("a")]


class ReadMeCase(unittest.TestCase):
    def setUp(self):
        self.text = read("README.md")

    def test_alpha_is_said_plain(self):
        body = flat(part(self.text, "Early alpha: what to expect"))
        for words in ("`0.1.0-alpha.1` is an early alpha", "Community feedback shapes"):
            with self.subTest(words=words):
                self.assertIn(words, body)
        for words in LIMITS:
            with self.subTest(words=words):
                self.assertIn("**" + words + ".**", body)

    def test_ug_flaw_points_to_ug_part(self):
        body = part(self.text, "Early alpha: what to expect")
        self.assertIn("](#who-is-ug)", body)
        self.assertIn("## Who is Ug?", self.text)

    def test_links_to_tell_us(self):
        body = part(self.text, "Feedback and security")
        for link in (ISSUES, DISCUSSIONS, ADVISORY, "SECURITY.md", "CONTRIBUTING.md"):
            with self.subTest(link=link):
                self.assertIn("](" + link + ")", body)
        self.assertIn("do not open a public issue", flat(body))

    def test_both_parts_come_before_more(self):
        heads = re.findall(r"^## (.+)$", self.text, re.M)
        self.assertLess(heads.index("Early alpha: what to expect"), heads.index("More"))
        self.assertLess(heads.index("Feedback and security"), heads.index("More"))

    def test_both_parts_have_cave_twin(self):
        for head in ("Early alpha: what to expect", "Feedback and security"):
            with self.subTest(head=head):
                self.assertIn("| Caveman | Plain English |", part(self.text, head))


class SiteCase(unittest.TestCase):
    def test_nav_jumps_to_both(self):
        links = hrefs(page().find("nav")[0])
        self.assertIn("#alpha", links)
        self.assertIn("#feedback", links)

    def test_alpha_is_said_plain(self):
        node = section("alpha")
        plain = flat(" ".join(p.text() for p in node.find(cls="plain")))
        self.assertIn("0.1.0-alpha.1 is an early alpha", plain)
        self.assertIn("Community feedback shapes", plain)
        for words in LIMITS:
            with self.subTest(words=words):
                self.assertIn(words + ".", plain)

    def test_each_flaw_has_both_voices(self):
        items = section("alpha").find("ul", "limits")[0].find("li")
        self.assertEqual(len(items), len(LIMITS))
        for item in items:
            kids = [k for k in item.kids if isinstance(k, Node)]
            self.assertEqual([k.classes() for k in kids], [["plain"], ["cave"]])

    def test_links_to_tell_us(self):
        node = section("feedback")
        links = hrefs(node)
        for link in (ISSUES, DISCUSSIONS, ADVISORY, HOME_URL + "/blob/main/SECURITY.md",
                     HOME_URL + "/blob/main/CONTRIBUTING.md"):
            with self.subTest(link=link):
                # Both voices give the link, so swap to cave talk loses none.
                self.assertGreaterEqual(links.count(link), 2)
        self.assertIn("do not open a public issue", flat(node.text()))


class SameLinksCase(unittest.TestCase):
    def test_forms_and_contributing_use_same_links(self):
        # One link moves? All must move. Else folk land on wrong page.
        config = read(".github/ISSUE_TEMPLATE/config.yml")
        self.assertIn("url: " + DISCUSSIONS, config)
        self.assertIn("url: " + ADVISORY, config)
        contributing = read("CONTRIBUTING.md")
        for link in (DISCUSSIONS, ADVISORY, "issues/new/choose"):
            with self.subTest(link=link):
                self.assertIn(link, contributing)
        self.assertIn("Report a\nvulnerability", read("SECURITY.md"))


class NoBigTalkCase(unittest.TestCase):
    def test_no_claim_it_always_works(self):
        shapes = (r"(?i)\bworks (?:with|on|in) (?:every|all|any) (?:agent|model|host|tool)s?\b",
                  r"(?i)\b(?:always|perfectly|100%) accurate\b", r"(?i)\bguarantee[sd]?\b",
                  r"(?i)\bproduction[- ]ready\b", r"(?i)\bstable release\b")
        for name in ("README.md", "site/index.html"):
            text = flat(read(name))
            for shape in shapes:
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, text))


@contextlib.contextmanager
def fake_home():
    # Blank home, no hand-set host homes. Real home stays safe.
    with tempfile.TemporaryDirectory() as home:
        env = {k: v for k, v in os.environ.items() if k not in MOVERS}
        env.update(HOME=home, USERPROFILE=home)
        with mock.patch.dict(os.environ, env, clear=True):
            yield home


def shown_runs(name):
    # Each `install.py` line in one doc, in order, as list of args.
    out = []
    for line in read(name).splitlines():
        found = re.match(r"\s+python3 install\.py\b(.*)$", line)
        if found:
            out.append(shlex.split(found.group(1)))
    return out


def run(argv):
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        return install.main(argv)


def tree(top):
    return sorted(os.path.join(f, n) for f, dirs, names in os.walk(top) for n in dirs + names)


class InstallWordsCase(unittest.TestCase):
    def test_doc_runs_do_what_they_say(self):
        # Run lines as docs show them: look writes none, put-in writes, take-out leaves home blank.
        for name in ("README.md", "docs/INSTALL.md"):
            runs = shown_runs(name)
            puts = [argv for argv in runs if argv[0] != "uninstall"]
            outs = [argv for argv in runs if argv[0] == "uninstall"]
            with self.subTest(doc=name), fake_home() as home:
                self.assertTrue(puts and outs)
                for argv in puts:
                    self.assertEqual(run(argv), 0, argv)
                    if "--dry-run" in argv:
                        self.assertEqual(tree(home), [])
                self.assertTrue(tree(home))
                for argv in outs:
                    self.assertEqual(run(argv), 0, argv)
                self.assertEqual(tree(home), [])

    def test_readme_names_each_agent(self):
        text = part(read("README.md"), "Install")
        for agent in install.AGENTS + tuple(install.ALIASES):
            with self.subTest(agent=agent):
                self.assertIn("`{}`".format(agent), text)


class StillStandsCase(unittest.TestCase):
    def test_law_and_help_files(self):
        self.assertIn("MIT License", read("LICENSE"))
        self.assertIn("## License of contributions", read("CONTRIBUTING.md"))
        self.assertIn("private vulnerability reporting", read("SECURITY.md"))

    def test_history_kept_whole(self):
        text = read("DEVELOPMENT_HISTORY.md")
        self.assertIn("That makes 28 roles in all", text)
        gifts = re.findall(r"^(\d+)\. \*\*", text.split("### What Nate contributed", 1)[1].split("\n### ", 1)[0],
                           re.M)
        self.assertEqual(gifts, [str(n) for n in range(1, 15)])
        self.assertIn("### Token consumption\n\n**Editorial correction:**", text)
        self.assertIn("statistics have been redacted", text)

    def test_skill_is_two_files(self):
        top = os.path.join(REPO, "skills", "caveman-comments")
        self.assertEqual(sorted(os.path.relpath(p, top).replace(os.sep, "/") for p in tree(top)
                                if os.path.isfile(p)), ["SKILL.md", "references/style.md"])


if __name__ == "__main__":
    unittest.main()
