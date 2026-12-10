# SPDX-License-Identifier: MIT
# Tests for the owner gate on native enforcement hooks: `docs/ENFORCEMENT_GATE.md`.
#
# Why this file is here: some hosts can run a hook after the agent writes (Claude Code
# `Stop`, Codex `hooks.json`, Gemini CLI `AfterAgent`). Adding one would bring host code,
# trust prompts and maybe new dependencies into a product that is just two skill files and
# an installer. Owner must say yes first. Until then, these tests make sure:
#   - The gate page shows the host facts the owner needs (versions, trust step, removed
#     `plugin_hooks`, Gemini refusal) and what a check with no model can and cannot prove.
#   - The page says "pending" and claims no live test it did not run.
#   - No hook, hook file or dependency file has crept into the product while the gate is
#     shut: not in the plugin manifests, not in the skill folder, not in `install.py`, not
#     at repo top.
#
# When owner fills in the decision table with a real yes, the "product" checks skip, and the
# change that adds the hook must bring its own tests for the scope owner named.
#
# Needs: Python 3.9+ and its own library. No net, no writes. Ug run this only through the
# project test runner.
import ast
import json
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATE = "docs/ENFORCEMENT_GATE.md"
SKILL = os.path.join(REPO, "skills", "caveman-comments")

# Host facts the owner must see before deciding. Each pair is (host, words that must be on
# the page). Versions match the CLI versions in `docs/HOSTS.md`; if Ug bump one there, bump
# it here and on the gate page too, or the page tells of a host nobody looked at.
HOST_FACTS = (
    ("claude", ("Claude Code 2.1.339", "`Stop` hook", "plugin")),
    ("codex", ("0.166.0", "`hooks.json`", "`/hooks`", "`plugin_hooks`", "removed")),
    ("gemini", ("Gemini CLI 0.64.0", "`AfterAgent`", "`IneligibleTierError`")),
)

# Things a check with no model call cannot prove. Page must name each one in bold, so the
# owner does not think a hook could judge the comments for real.
CANNOT_PROVE = ("**Accuracy:**", "**Meaning:**", "**Voice:**", "**Depth:**")

# Things that need owner yes first. Page must list all three as forbidden until then.
GATED = ("native enforcement hook", "new dependency", "new permission requirement")

# File names that mean "hook" or "dependency" in some host or package tool. Any of these in
# a product spot means the gate was skipped.
HOOK_FILES = ("hooks.json", "hooks")
DEP_FILES = ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg",
             "Pipfile", "Pipfile.lock", "package.json", "package-lock.json", "poetry.lock")

# Host hook words that must never show up in the portable skill text or in `install.py`.
# Skill must stay free of any one host; installer must not write hook config.
HOOK_WORDS = ("hooks.json", "AfterAgent", "plugin_hooks", '"Stop"', "Stop hook")


def read(name):
    # Give back text of a repo file, path given with `/`.
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    # Squash all runs of space and line breaks to one space, so a phrase split across
    # wrapped lines still matches.
    return " ".join(text.split())


def section(text, head):
    # Text under heading `head` up to the next heading of same or higher rank. Raise if the
    # heading is gone, so a renamed part fails loud and does not pass on empty text.
    level = len(head) - len(head.lstrip("#"))
    start = ("\n" + text).index("\n" + head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def table_rows(body):
    # Cells of every md table row in `body`, minus the head row and the dash row.
    lines = [line for line in body.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines[2:]]


def decision_rows():
    # Rows of the owner decision table on the gate page.
    return table_rows(section(read(GATE), "## Decision record"))


def approved():
    # True only when some decision row says more than "pending". Owner is the only one who
    # fills that table, so a yes here means the gate is open on purpose.
    return any(row[1].lower() != "pending" for row in decision_rows())


def find_keys(doc, key):
    # Walk a parsed JSON value and give back every path where `key` is a map key. Hooks may
    # hide deep in a plugin entry, so a top-level look is not enough.
    out = []
    if isinstance(doc, dict):
        for name, value in doc.items():
            if name == key:
                out.append(name)
            out.extend(name + "." + inner for inner in find_keys(value, key))
    elif isinstance(doc, list):
        for index, value in enumerate(doc):
            out.extend("[{}].{}".format(index, inner) for inner in find_keys(value, key))
    return out


class GatePageCase(unittest.TestCase):
    """Check gate page gives owner all facts and claims nothing untested."""

    def setUp(self):
        self.text = read(GATE)
        self.flat = flat(self.text)

    def test_status_is_pending(self):
        # Top of page must say nothing is approved yet. Table must agree.
        self.assertIn("**Status: awaiting owner decision. No enforcement is approved or implemented.**",
                      self.text)
        rows = decision_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0], ["pending", "pending", "none", "pending"])

    def test_gated_things_are_listed(self):
        body = flat(section(self.text, "## The gate"))
        for words in GATED:
            with self.subTest(words=words):
                self.assertIn(words, body)
        self.assertIn("standard library only", body)

    def test_host_facts_are_shown(self):
        body = flat(section(self.text, "## Host hook capabilities"))
        for host, facts in HOST_FACTS:
            for words in facts:
                with self.subTest(host=host, words=words):
                    self.assertIn(words, body)

    def test_no_live_claim(self):
        # Nobody ran a hook here. No row may say "Verified", Gemini row must say blocked,
        # and page must say it did not run the hosts again.
        body = section(self.text, "## Host hook capabilities")
        rows = table_rows(body)
        self.assertEqual(len(rows), 4)
        for row in rows:
            with self.subTest(host=row[0]):
                self.assertNotIn("Verified", row[3])
                self.assertNotIn("passed", row[3].lower())
        gemini = next(row for row in rows if row[0].startswith("Gemini CLI"))
        self.assertTrue(gemini[3].startswith("Blocked"))
        for row in rows[:2]:
            with self.subTest(host=row[0]):
                self.assertIn("not live-tested here", row[3])
        self.assertIn("Writing this page did not run any host again.", flat(body))

    def test_check_limits_are_told(self):
        body = flat(section(self.text, "## What a deterministic check can and cannot do"))
        self.assertIn("can only check structure", body)
        for words in CANNOT_PROVE:
            with self.subTest(words=words):
                self.assertIn(words, body)
        self.assertIn("model call", body)

    def test_options_keep_no_enforcement_first(self):
        # Current state must be option 1, so the do-nothing path is plain to see.
        body = section(self.text, "## Options for the owner")
        self.assertIn("1. **No native enforcement (current state).**", body)
        self.assertIn("Gemini CLI `AfterAgent` stays out of every option", flat(body))

    def test_architecture_links_gate(self):
        self.assertIn("](ENFORCEMENT_GATE.md)", read("docs/ARCHITECTURE.md"))

    def test_no_leaks(self):
        # Gate page is public. No mail, no home paths.
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.\w+|/home/|/Users/|[A-Z]:\\", self.text))


class ProductStaysHookFreeCase(unittest.TestCase):
    """While gate is shut, no hook, hook file or dependency file may be in the product."""

    def setUp(self):
        # Owner said yes? Then the change that adds the hook owns its tests. Skip, do not fail.
        if approved():
            self.skipTest("owner approved enforcement in docs/ENFORCEMENT_GATE.md")

    def test_plugin_manifests_declare_no_hooks(self):
        for name in ("plugin.json", "marketplace.json"):
            with self.subTest(name=name):
                doc = json.loads(read(".claude-plugin/" + name))
                self.assertEqual(find_keys(doc, "hooks"), [])

    def test_no_hook_files_in_product(self):
        # Look in every product spot: repo top, skill folder, plugin folder.
        spots = [REPO, os.path.join(REPO, ".claude-plugin")]
        for folder, folders, names in os.walk(SKILL):
            spots.append(folder)
        for spot in spots:
            names = os.listdir(spot)
            for bad in HOOK_FILES:
                with self.subTest(spot=os.path.relpath(spot, REPO), bad=bad):
                    self.assertNotIn(bad, names)

    def test_no_dependency_manifests(self):
        names = os.listdir(REPO) + os.listdir(os.path.join(REPO, "site"))
        for bad in DEP_FILES:
            with self.subTest(bad=bad):
                self.assertNotIn(bad, names)

    def test_skill_and_installer_name_no_hook(self):
        for name in ("skills/caveman-comments/SKILL.md", "skills/caveman-comments/references/style.md",
                     "install.py"):
            text = read(name)
            for word in HOOK_WORDS:
                with self.subTest(name=name, word=word):
                    self.assertNotIn(word, text)

    def test_installer_imports_stdlib_only(self):
        # Python 3.10+ has the real stdlib list. On 3.9 there is none, so skip there and let
        # newer runs catch a bad import.
        known = getattr(sys, "stdlib_module_names", None)
        if known is None:
            self.skipTest("sys.stdlib_module_names needs Python 3.10+")
        tree = ast.parse(read("install.py"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                tops = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                tops = [node.module.split(".")[0]]
            else:
                continue
            for top in tops:
                with self.subTest(module=top):
                    self.assertIn(top, known)


if __name__ == "__main__":
    unittest.main()
