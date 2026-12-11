# SPDX-License-Identifier: MIT
# Skill sits in `skills/caveman-comments/`, one copy, with head that fits Agent Skills spec.
# Claude plugin files point at that one copy. They hold no skill text of their own.
import json
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402

VERSION = "0.1.0-alpha.1"
HOME = "skills/caveman-comments"
SKILL = os.path.join(REPO, "skills", "caveman-comments")
PLUGIN = os.path.join(REPO, ".claude-plugin")
# Keys the spec lets a skill head hold. More keys? Spec says no.
ALLOWED = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
# Spec name: small letters, digits, one dash at a time, no dash at ends.
NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# Tool folders, not part of what we ship. Skip them when we hunt for `SKILL.md`.
SKIP = {".git", ".claude", "__pycache__"}


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def load(name):
    with open(os.path.join(PLUGIN, name), encoding="utf-8") as handle:
        return json.load(handle)


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def front(text):
    # Read head of `SKILL.md`. Small reader: plain `key: value` lines, and one deep for `metadata`.
    # Head shape it no know? It fail loud, so Ug fix head or fix reader.
    if not text.startswith("---\n"):
        raise AssertionError("SKILL.md must start with a front matter line `---`")
    head, sep, _ = text[4:].partition("\n---\n")
    if not sep:
        raise AssertionError("SKILL.md front matter has no closing `---`")
    out, inner = {}, None
    for line in head.split("\n"):
        if not line.strip():
            continue
        found = re.match(r"^( *)([A-Za-z][\w-]*):(?: (.*))?$", line)
        if not found:
            raise AssertionError("front matter line not understood: " + line)
        pad, key, value = found.groups()
        if pad:
            if inner is None or pad != "  ":
                raise AssertionError("bad nesting in front matter: " + line)
            if key in inner:
                raise AssertionError("key twice: " + key)
            inner[key] = unquote(value or "")
            continue
        if key in out:
            raise AssertionError("key twice: " + key)
        if value is None or not value.strip():
            inner = out[key] = {}
        else:
            inner = None
            out[key] = unquote(value)
    return out


def all_skill_files():
    found = []
    for folder, folders, names in os.walk(REPO):
        folders[:] = sorted(f for f in folders if f not in SKIP)
        if "SKILL.md" in names:
            found.append(os.path.relpath(os.path.join(folder, "SKILL.md"), REPO).replace(os.sep, "/"))
    return sorted(found)


class FrontMatterCase(unittest.TestCase):
    def setUp(self):
        self.text = read("skills", "caveman-comments", "SKILL.md")
        self.head = front(self.text)

    def test_only_spec_keys(self):
        self.assertLessEqual(set(self.head), ALLOWED)
        for key in ("name", "description", "license", "metadata"):
            self.assertIn(key, self.head)

    def test_name_fits_spec_and_folder(self):
        name = self.head["name"]
        self.assertEqual(name, "caveman-comments")
        self.assertRegex(name, NAME)
        self.assertLessEqual(len(name), 64)
        self.assertEqual(name, os.path.basename(SKILL))
        self.assertEqual(name, install.NAME)

    def test_license_and_metadata(self):
        self.assertEqual(self.head["license"], "MIT")
        meta = self.head["metadata"]
        self.assertIsInstance(meta, dict)
        self.assertEqual(meta, {"author": "lostabet", "version": VERSION})

    def test_description_fits_spec(self):
        text = self.head["description"]
        self.assertGreater(len(text.strip()), 0)
        self.assertLessEqual(len(text), 1024)
        self.assertNotIn("<", text)
        self.assertNotIn(">", text)

    def test_description_says_when_to_use(self):
        text = self.head["description"].lower()
        # Agent pick skill from these words, so all must be there.
        for word in ("create", "modify", "maintain", "document", "source code", "comment", "docstring",
                     "doc comment", "structured code documentation", "caveman"):
            with self.subTest(word=word):
                self.assertIn(word, text)

    def test_description_says_what_stays_normal(self):
        text = self.head["description"].lower()
        normal = text.split("keep chat and code normal", 1)
        self.assertEqual(len(normal), 2, "description must say chat and code stay normal")
        for word in ("chat", "code", "identifiers", "tags", "types", "error messages", "standalone docs",
                     "normal english"):
            with self.subTest(word=word):
                self.assertIn(word, normal[1])

    def test_body_kept_whole(self):
        # New head must not eat old body. Each big part still here, in same order.
        # Old "### Priority order" part became "### Two equal goals": cave voice no longer ranked last.
        # Ponytail-style redo: "## Documentation first" and its cover list moved to references/style.md, and
        # "### Two equal goals" now sit inside the contract, next to the 6-point check.
        parts = ("# Caveman Comments", "## Completion contract (mandatory)", "### Two equal goals",
                 "### The 6-point check", "## Scope (strict)", "## Voice",
                 "Ug means the person reading the comment", "## Caveman at work", "## Leave alone",
                 "[style](references/style.md)")
        spots = [self.text.index(part) for part in parts]
        self.assertEqual(spots, sorted(spots))
        body = self.text.split("\n---\n", 1)[1]
        self.assertEqual(body.count("Write source-code comments in funny cartoon caveman speech"), 1)


class OneCopyCase(unittest.TestCase):
    def test_single_canonical_skill(self):
        self.assertEqual(all_skill_files(), [HOME + "/SKILL.md"])

    def test_old_folder_gone(self):
        self.assertFalse(os.path.exists(os.path.join(REPO, "skill")),
                         "the old skill/ folder must be moved to skills/, not copied")

    def test_installer_reads_canonical_copy(self):
        self.assertEqual(os.path.realpath(install.SOURCE), os.path.realpath(SKILL))
        files = install._source_files()
        self.assertEqual(sorted(files), ["SKILL.md", "references/style.md"])


class PluginCase(unittest.TestCase):
    def check_skills(self, paths):
        self.assertEqual(paths, ["./" + HOME])
        for path in paths:
            full = os.path.realpath(os.path.join(REPO, path))
            self.assertTrue(full.startswith(os.path.realpath(REPO) + os.sep), path)
            self.assertTrue(os.path.isfile(os.path.join(full, "SKILL.md")), path)

    def test_folder_holds_just_manifests(self):
        self.assertEqual(sorted(os.listdir(PLUGIN)), ["marketplace.json", "plugin.json"])

    def test_plugin_manifest(self):
        doc = load("plugin.json")
        self.assertEqual(doc["name"], "caveman-comments")
        self.assertRegex(doc["name"], NAME)
        self.assertEqual(doc["version"], VERSION)
        self.assertEqual(doc["license"], "MIT")
        self.assertEqual(doc["author"], {"name": "lostabet"})
        self.assertTrue(doc["description"].strip())
        self.check_skills(doc["skills"])

    def test_marketplace_manifest(self):
        doc = load("marketplace.json")
        plugin = load("plugin.json")
        self.assertRegex(doc["name"], NAME)
        self.assertEqual(doc["owner"], {"name": "lostabet"})
        self.assertEqual(doc["metadata"]["version"], VERSION)
        self.assertEqual(len(doc["plugins"]), 1)
        entry = doc["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        # Entry ship only skill folder; its skill path count from that folder.
        self.assertEqual(entry["source"], "./" + HOME)
        self.assertEqual(entry["skills"], ["./"])
        self.assertEqual(entry["version"], plugin["version"])
        self.assertEqual(entry["license"], plugin["license"])

    def test_no_private_data(self):
        for name in ("plugin.json", "marketplace.json"):
            text = read(".claude-plugin", name)
            with self.subTest(name=name):
                self.assertNotIn("@", text)
                self.assertIsNone(re.search(r"/home/|/Users/|[A-Za-z]:\\\\", text))


if __name__ == "__main__":
    unittest.main()
