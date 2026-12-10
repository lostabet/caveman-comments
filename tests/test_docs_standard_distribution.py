# SPDX-License-Identifier: MIT
# Docs must show all ways in, with `npx skills add` up top. Site must have its name file.
# Host grid must be honest. Tale must keep old 28 hats and add five more, with credit to Nate.
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402
from tests.test_docs_roles_and_attribution import NEW_ROLES, OLD_ROLES, role_rows  # noqa: E402
from tests.test_website import page  # noqa: E402

NPX = "npx skills add lostabet/caveman-comments"
DOMAIN = "caveman-comments.lostabet.dev"
HOME_URL = "https://github.com/lostabet/caveman-comments"
TALK = (HOME_URL + "/issues/new/choose", HOME_URL + "/discussions")
HOSTS = ("Claude Code", "OpenAI Codex", "Google Antigravity", "GitHub Copilot", "Cursor",
         "Windsurf (Devin Desktop)", "Gemini CLI", "OpenCode", "Ollama and other generic tools")
SYSTEMS = ("Linux", "WSL", "macOS", "Windows")
LABELS = ("Verified", "Expected", "Host-limited", "Untested")
LATE_ROLES = ("Director of Evidence Preservation", "Independent Verification and Accountability Officer",
              "Director of Community Relations", "Director of Software Distribution",
              "Standards and Interoperability Officer")
LEAKS = (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)",
         r"(?i)\b(?:harness|worktree|headless worker|dispatcher|ralph)")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    return " ".join(text.replace("’", "'").split())


def part(text, head):
    # Text from one head to next head of same or more rank.
    level = len(head) - len(head.lstrip("#"))
    start = text.index(head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def table(body, first):
    # Rows of the md grid whose top row starts with `first`, as lists of cells. Stop at first line not in grid.
    lines = body.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("| " + first + " |"))
    rows = []
    for line in lines[at:]:
        if not line.startswith("|"):
            break
        if rows and set(line) <= set("|-: "):
            continue
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


class SiteNameCase(unittest.TestCase):
    def test_cname_holds_just_the_domain(self):
        text = read("site/CNAME")
        self.assertEqual(text, DOMAIN + "\n")

    def test_domain_is_named_where_it_is_kept(self):
        for name in ("docs/ARCHITECTURE.md", "CONTRIBUTING.md", "DEVELOPMENT_HISTORY.md"):
            with self.subTest(doc=name):
                self.assertIn(DOMAIN, read(name))


class MethodsCase(unittest.TestCase):
    def test_quick_install_comes_first_in_read_me(self):
        text = read("README.md")
        body = part(text, "## Install")
        self.assertIn("### Quick install\n\n    " + NPX + "\n", body)
        self.assertLess(body.index(NPX), body.index("python3 install.py"))

    def test_read_me_names_every_method(self):
        body = flat(part(read("README.md"), "## Install"))
        for words in (NPX, "Claude Code plugin", "/plugin marketplace add lostabet/caveman-comments",
                      "/plugin install caveman-comments@caveman-comments", "Native skills folder (manual install)",
                      "`install.py` (optional)", "A specific version", HOME_URL + "/releases",
                      "v0.1.0-alpha.1", "Offline", "git clone " + HOME_URL):
            with self.subTest(words=words):
                self.assertIn(words, body)

    def test_install_guide_has_a_part_per_method(self):
        text = read("docs/INSTALL.md")
        for head in ("## Quick install", "## Claude Code plugin", "## Manual install", "## A specific version",
                     "## Offline", "## git clone", "## install.py", "## Updates and removal",
                     "## Known limitations", "## Help and feedback"):
            with self.subTest(head=head):
                self.assertIn("\n" + head + "\n", text)
        self.assertIn("    " + NPX + "\n", text)
        self.assertIn("optional alternative", text)

    def test_plugin_line_matches_manifest(self):
        market = json.loads(read(".claude-plugin/marketplace.json"))
        line = "/plugin install {}@{}".format(market["plugins"][0]["name"], market["name"])
        for name in ("README.md", "docs/INSTALL.md"):
            with self.subTest(doc=name):
                self.assertIn(line, read(name))
        self.assertIn(line, page().text())

    def test_manual_folders_match_installer(self):
        # Hand copy must go where `install.py` puts it, for each bot.
        body = part(read("docs/INSTALL.md"), "## Manual install")
        rows = table(body, "Agent")[1:]
        self.assertEqual(len(rows), len(install.AGENTS) - 1)
        names = {"claude": "Claude Code", "codex": "OpenAI Codex", "antigravity": "Google Antigravity",
                 "copilot": "GitHub Copilot", "cursor": "Cursor", "windsurf": "Windsurf (Devin Desktop)",
                 "gemini": "Gemini CLI"}
        found = {row[0]: row[1:] for row in rows}
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as project:
            env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_CONFIG_DIR", "CODEX_HOME",
                                                                     "COPILOT_HOME")}
            env.update(HOME=home, USERPROFILE=home)
            with mock.patch.dict(os.environ, env, clear=True):
                for agent, label in names.items():
                    with self.subTest(agent=agent):
                        user = install.spot_for(agent, "user")
                        here = install.spot_for(agent, "project", project)
                        want = ["`~/" + user.rel(os.path.dirname(user.skill)) + "`",
                                "`" + here.rel(os.path.dirname(here.skill)) + "`"]
                        self.assertEqual(found[label], want)

    def test_updates_and_removal_per_method(self):
        body = part(read("docs/INSTALL.md"), "## Updates and removal")
        rows = [row[0] for row in table(body, "Method")[1:]]
        self.assertEqual(rows, ["`npx skills add`", "Claude Code plugin", "Manual install", "`install.py`",
                                "Release download or clone"])
        self.assertIn("## Updates and removal", read("README.md"))

    def test_site_shows_every_method(self):
        text = flat(page().text())
        for words in (NPX, "Claude Code plugin", "Manual install", "A specific version", "v0.1.0-alpha.1",
                      "Offline", "git clone", "install.py (optional)", "Updates and removal", "Compatibility"):
            with self.subTest(words=words):
                self.assertIn(words, text)
        self.assertEqual([c.text() for c in page().find("code", "npx")], [NPX])
        heads = [h.text() for h in page().find("h3")]
        self.assertLess(heads.index("Quick install"), heads.index("install.py (optional)"))

    def test_help_and_limits_are_linked(self):
        for name in ("README.md", "docs/INSTALL.md"):
            text = read(name)
            for link in TALK:
                with self.subTest(doc=name, link=link):
                    self.assertIn(link, text)
            self.assertIn("SECURITY.md", text)
        self.assertIn("not yet", flat(part(read("docs/INSTALL.md"), "## Known limitations")))
        self.assertIn("Install methods not yet tried live", flat(read("README.md")))


class GridCase(unittest.TestCase):
    def setUp(self):
        self.body = part(read("docs/COMPATIBILITY.md"), "## Host and operating system matrix")
        self.rows = table(self.body, "Host")

    def test_shape_and_labels(self):
        self.assertEqual(self.rows[0], ["Host"] + list(SYSTEMS))
        self.assertEqual([row[0] for row in self.rows[1:]], list(HOSTS))
        for row in self.rows[1:]:
            for cell in row[1:]:
                with self.subTest(host=row[0], cell=cell):
                    self.assertIn(cell, LABELS)
        for label in LABELS:
            with self.subTest(label=label):
                self.assertIn("**" + label + ":**", self.body)

    def test_claims_stay_small(self):
        grid = {row[0]: row[1:] for row in self.rows[1:]}
        self.assertEqual(grid["Claude Code"], ["Verified", "Verified", "Expected", "Expected"])
        # Codex has one live run, under WSL only. Nothing else may say Verified.
        self.assertEqual(grid["OpenAI Codex"], ["Expected", "Verified", "Expected", "Expected"])
        for host, cells in grid.items():
            if host not in ("Claude Code", "OpenAI Codex"):
                with self.subTest(host=host):
                    self.assertNotIn("Verified", cells)
        self.assertEqual(set(grid["Gemini CLI"]), {"Host-limited"})
        self.assertEqual(set(grid["OpenCode"]), {"Untested"})
        self.assertEqual(set(grid["Ollama and other generic tools"]), {"Host-limited"})
        self.assertIn("consent", self.body)

    def test_site_grid_matches(self):
        found = page().find("table")
        self.assertEqual(len(found), 1)
        rows = [[" ".join(cell.text().split()) for cell in tr.kids if hasattr(cell, "tag")]
                for tr in found[0].find("tr")]
        self.assertEqual(rows, self.rows)

    def test_methods_have_status(self):
        rows = [row[0] for row in table(self.body, "Method")[1:]]
        self.assertEqual(len(rows), 6)
        self.assertIn("`" + NPX + "`", rows)


class HistoryCase(unittest.TestCase):
    def setUp(self):
        self.text = read("DEVELOPMENT_HISTORY.md")

    def test_old_roles_kept(self):
        self.assertEqual(sorted(role_rows(self.text)), sorted(OLD_ROLES + NEW_ROLES))
        self.assertIn("That makes 28 roles in all", self.text)

    def test_five_new_roles_with_reasons(self):
        body = part(self.text, "### Five more: evidence, community and distribution")
        rows = table(body, "Role (29-33)")[1:]
        self.assertEqual([row[0] for row in rows], list(LATE_ROLES))
        for role, why in rows:
            with self.subTest(role=role):
                self.assertGreater(len(why.split()), 8)
        self.assertIn("That makes 33 roles in all, every one held by Nate", flat(self.text))
        self.assertIn("33 in all", flat(self.text))

    def test_distribution_credit_to_nate(self):
        body = flat(part(self.text, "### Distribution: what Nate contributed"))
        self.assertIn("came from Nate, not from the AI team", body)
        for words in ("The distribution requirements failure.", "Industry-standard installation.",
                      "User choice.", "A broader software distribution strategy.", NPX):
            with self.subTest(words=words):
                self.assertIn(words, body)
        story = flat(part(self.text, "## The distribution requirements failure"))
        self.assertIn("Nate identified it", story)
        self.assertIn("distribution requirements failure", story)

    def test_no_leaks(self):
        for name in ("DEVELOPMENT_HISTORY.md", "README.md", "docs/INSTALL.md", "docs/COMPATIBILITY.md",
                     "docs/ARCHITECTURE.md", "CONTRIBUTING.md", "site/index.html",
                     "changes/docs-standard-distribution.md"):
            for shape in LEAKS:
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, read(name)))


if __name__ == "__main__":
    unittest.main()
