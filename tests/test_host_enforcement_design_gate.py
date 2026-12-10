# SPDX-License-Identifier: MIT
# Tests for the owner gate on native hooks: `docs/ENFORCEMENT_GATE.md`.
#
# Why this file is here: some hosts can run a hook when things happen (Claude Code
# `SessionStart`, `UserPromptSubmit`, `Stop`; Codex `hooks.json`; Gemini CLI `AfterAgent`).
# Owner said yes to ONE kind only: Option 1, hooks that add the skill rules as context on
# `SessionStart`, `SubagentStart` and `UserPromptSubmit`. A `PostToolUse` or `Stop` checker
# is deferred: not yes, not built. These tests make sure:
#   - The gate page records that decision (approved row and deferred row) and still shows
#     the host facts (versions, trust step, removed `plugin_hooks`, Gemini refusal) and what
#     a check with no model can and cannot prove.
#   - The page claims no live test it did not run.
#   - Every hook in the product (`hooks/hooks.json`, both plugin manifests, `install.py`) is
#     one of the three approved events and only adds context: no other event, no blocking
#     word, no `Stop`/`PostToolUse`, no hook in the portable skill folder.
#   - No dependency file crept in, and `install.py` and the hook script import only the
#     Python standard library.
#
# Ug want a new hook event or a checker? Owner must add a new row to the decision table
# first. Then change `APPROVED_EVENTS` or `FORBIDDEN_EVENTS` here in the same change.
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
HOOK_SCRIPT = "hooks/caveman_comments_context.py"

# Host facts the owner must see. Each pair is (host, words that must be on the page).
# Versions match the CLI versions in `docs/HOSTS.md`; if Ug bump one there, bump it here and
# on the gate page too, or the page tells of a host nobody looked at.
HOST_FACTS = (
    ("claude", ("Claude Code 2.1.339", "`Stop` hook", "plugin", "`SessionStart`", "`UserPromptSubmit`")),
    ("codex", ("0.166.0", "`hooks.json`", "`/hooks`", "`plugin_hooks`", "removed")),
    ("gemini", ("Gemini CLI 0.64.0", "`AfterAgent`", "`IneligibleTierError`")),
)

# Things a check with no model call cannot prove. Page must name each one in bold, so the
# owner does not think a hook could judge the comments for real.
CANNOT_PROVE = ("**Accuracy:**", "**Meaning:**", "**Voice:**", "**Depth:**")

# Things still forbidden without a new owner yes. Page must list each one.
GATED = ("native enforcement hook", "new dependency", "new permission requirement",
         "any hook event other than the three approved ones")

# The only hook events owner approved (Option 1, context injection).
APPROVED_EVENTS = {"SessionStart", "SubagentStart", "UserPromptSubmit"}

# Events that would mean a checker or blocker (deferred) or a host we could not test.
# Any of these as a hook key, or named in `install.py`, means the gate was skipped.
FORBIDDEN_EVENTS = ("PostToolUse", "Stop", "SubagentStop", "PreToolUse", "AfterAgent")

# Words that would turn a context hook into a blocker. Claude Code hooks block with
# `"decision": "block"` or exit code 2. Neither may show up in any hook we ship.
BLOCK_WORDS = ('"decision"', "'decision'", "sys.exit(2)", "exit 2", '"block"', "'block'")

DEP_FILES = ("requirements.txt", "requirements-dev.txt", "pyproject.toml", "setup.py", "setup.cfg",
             "Pipfile", "Pipfile.lock", "package.json", "package-lock.json", "poetry.lock")

# Host hook words that must never show up in the portable skill text. Skill must stay free of
# any one host; hooks live outside the skill folder.
HOOK_WORDS = ("hooks.json", "AfterAgent", "plugin_hooks", '"Stop"', "Stop hook", "SessionStart",
              "UserPromptSubmit", "SubagentStart", "PostToolUse")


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


def hook_maps(doc):
    # Walk a parsed JSON value and give back every map that sits under a `hooks` key and is
    # keyed by event name (the top `hooks` map, not the inner list of command hooks). Hooks
    # may hide deep in a plugin entry, so a top-level look is not enough.
    out = []
    if isinstance(doc, dict):
        for name, value in doc.items():
            if name == "hooks" and isinstance(value, dict):
                out.append(value)
            out.extend(hook_maps(value))
    elif isinstance(doc, list):
        for value in doc:
            out.extend(hook_maps(value))
    return out


def commands(doc):
    # Every `command` string in a parsed JSON value, at any depth.
    out = []
    if isinstance(doc, dict):
        for name, value in doc.items():
            if name == "command" and isinstance(value, str):
                out.append(value)
            out.extend(commands(value))
    elif isinstance(doc, list):
        for value in doc:
            out.extend(commands(value))
    return out


def product_hook_docs():
    # (name, parsed JSON) for each product file that may declare hooks.
    return [(name, json.loads(read(name))) for name in
            ("hooks/hooks.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json")]


class GatePageCase(unittest.TestCase):
    """Check gate page records the owner decision, gives all facts and claims nothing untested."""

    def setUp(self):
        self.text = read(GATE)
        self.flat = flat(self.text)

    def test_status_records_the_decision(self):
        # Top of page must say Option 1 is approved and the checker is deferred.
        top = flat(self.text.split("\n## ", 1)[0])
        self.assertIn("Option 1 (context-injection hooks) is approved and implemented.", top)
        self.assertIn("(`PostToolUse` or `Stop` checkers) is deferred and not implemented.", top)

    def test_decision_table(self):
        # Two rows, both from owner: Option 1 approved for the three events, checker deferred.
        rows = decision_rows()
        self.assertEqual(len(rows), 2)
        approved, deferred = rows
        self.assertTrue(approved[1].startswith("Option 1 approved"))
        for event in sorted(APPROVED_EVENTS):
            with self.subTest(event=event):
                self.assertIn("`{}`".format(event), approved[2])
        for words in ("superpowers","New dependency: none", "New permission", "`/hooks`"):
            with self.subTest(words=words):
                self.assertIn(words, approved[2])
        self.assertTrue(deferred[1].startswith("Deferred"))
        self.assertTrue(deferred[2].startswith("none"))
        self.assertIn("`PostToolUse` or `Stop`", deferred[2])
        for row in rows:
            with self.subTest(row=row[1]):
                self.assertRegex(row[0], r"^\d{4}-\d{2}-\d{2}$")
                self.assertIn("owner", row[3])

    def test_gated_things_are_listed(self):
        body = flat(section(self.text, "## The gate"))
        for words in GATED:
            with self.subTest(words=words):
                self.assertIn(words, body)
        self.assertIn("standard library only", body)
        self.assertIn("never exit with code 2", body)

    def test_host_facts_are_shown(self):
        body = flat(section(self.text, "## Host hook capabilities"))
        for host, facts in HOST_FACTS:
            for words in facts:
                with self.subTest(host=host, words=words):
                    self.assertIn(words, body)

    def test_no_live_claim(self):
        # Nobody ran a hook in a live host here. No row may say "Verified", Gemini row must
        # say blocked, and page must say it did not run the hosts again.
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

    def test_options_mark_what_is_approved(self):
        body = flat(section(self.text, "## Options"))
        self.assertIn("1. **Context injection (approved, shipped).**", body)
        self.assertIn("2. **Optional structural hook, Claude Code first (deferred).**", body)
        self.assertIn("4. **Model-graded hook (not approved).**", body)
        self.assertIn("Gemini CLI `AfterAgent` stays out of every option", body)

    def test_architecture_links_gate(self):
        self.assertIn("](ENFORCEMENT_GATE.md)", read("docs/ARCHITECTURE.md"))

    def test_no_leaks(self):
        # Gate page is public. No mail, no home paths.
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.\w+|/home/|/Users/|[A-Z]:\\", self.text))


class ProductHooksStayInScopeCase(unittest.TestCase):
    """Only the approved context hooks may ship; no checker, no blocker, no new dependency."""

    def test_hook_events_are_the_approved_ones(self):
        # Each hook map in the product names exactly the three approved events. plugin.json
        # may have none (Claude Code load `hooks/hooks.json` from plugin root by itself).
        for name, doc in product_hook_docs():
            for found in hook_maps(doc):
                with self.subTest(name=name):
                    self.assertEqual(set(found), APPROVED_EVENTS)
        events = set(json.loads(read("hooks/hooks.json"))["hooks"])
        self.assertEqual(events, APPROVED_EVENTS)
        entry = json.loads(read(".claude-plugin/marketplace.json"))["plugins"][0]
        self.assertEqual(set(entry["hooks"]), APPROVED_EVENTS)

    def test_no_forbidden_event_anywhere(self):
        for name, doc in product_hook_docs():
            text = json.dumps(doc)
            for event in FORBIDDEN_EVENTS:
                with self.subTest(name=name, event=event):
                    self.assertNotIn('"{}"'.format(event), text)

    def test_hooks_only_add_context(self):
        # Every shipped command is a `python3 -I` run of the context script, or the inline
        # twin of it in the marketplace entry. No blocking word in any of them.
        for name, doc in product_hook_docs():
            for command in commands(doc):
                with self.subTest(name=name, command=command[:60]):
                    self.assertTrue(command.startswith("python3 -I "))
                    self.assertTrue("additionalContext" in command
                                    or "/hooks/caveman_comments_context.py" in command)
                    for word in BLOCK_WORDS:
                        self.assertNotIn(word, command)

    def test_script_code_never_blocks(self):
        # Look at the hook script's code, not its comments (they explain why exit 2 is
        # banned, so a plain text search would trip on them). No string key that block a
        # turn, and no exit call with a number other than 0.
        tree = ast.parse(read(HOOK_SCRIPT))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                with self.subTest(text=node.value[:40]):
                    self.assertNotIn(node.value, ("decision", "block", "continue", "stopReason"))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "exit" and node.args:
                arg = node.args[0]
                if isinstance(arg, ast.Constant):
                    self.assertEqual(arg.value, 0)

    def test_hook_files_only_in_hooks_folder(self):
        # Portable skill folder and plugin folder hold no hook file.
        spots = [os.path.join(REPO, ".claude-plugin")]
        for folder, folders, names in os.walk(SKILL):
            spots.append(folder)
        for spot in spots:
            names = os.listdir(spot)
            for bad in ("hooks.json", "hooks", os.path.basename(HOOK_SCRIPT)):
                with self.subTest(spot=os.path.relpath(spot, REPO), bad=bad):
                    self.assertNotIn(bad, names)
        self.assertNotIn("hooks.json", os.listdir(REPO))
        # `__pycache__` may appear when a test imports the script; it is not shipped.
        self.assertEqual(sorted(n for n in os.listdir(os.path.join(REPO, "hooks")) if n != "__pycache__"),
                         ["caveman_comments_context.py", "hooks.json"])

    def test_no_dependency_manifests(self):
        names = os.listdir(REPO) + os.listdir(os.path.join(REPO, "site")) + os.listdir(os.path.join(REPO, "hooks"))
        for bad in DEP_FILES:
            with self.subTest(bad=bad):
                self.assertNotIn(bad, names)

    def test_skill_names_no_hook(self):
        for name in ("skills/caveman-comments/SKILL.md", "skills/caveman-comments/references/style.md"):
            text = read(name)
            for word in HOOK_WORDS:
                with self.subTest(name=name, word=word):
                    self.assertNotIn(word, text)

    def test_installer_adds_no_checker(self):
        # `install.py` may name the approved events, never a checker or blocker event.
        text = read("install.py")
        for word in ("PostToolUse", '"Stop"', "Stop hook", "AfterAgent", "PreToolUse", "SubagentStop"):
            with self.subTest(word=word):
                self.assertNotIn(word, text)
        events = ast.literal_eval(re.search(r"^HOOK_EVENTS = (\(.*\))$", text, re.M).group(1))
        self.assertEqual(set(events), APPROVED_EVENTS)

    def test_python_imports_stdlib_only(self):
        # Python 3.10+ has the real stdlib list. On 3.9 there is none, so skip there and let
        # newer runs catch a bad import.
        known = getattr(sys, "stdlib_module_names", None)
        if known is None:
            self.skipTest("sys.stdlib_module_names needs Python 3.10+")
        for name in ("install.py", HOOK_SCRIPT):
            tree = ast.parse(read(name))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    tops = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    tops = [node.module.split(".")[0]]
                else:
                    continue
                for top in tops:
                    with self.subTest(name=name, module=top):
                        self.assertIn(top, known)


if __name__ == "__main__":
    unittest.main()
