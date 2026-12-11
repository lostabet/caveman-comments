# SPDX-License-Identifier: MIT
# Tests for how skill get out to people: Claude plugin files, `install.py` from a copy
# with no `.git`, plain hand copy, and docs that say what was tried and what was not.
#
# What this file check:
#   - Both plugin files parse with no key twice, and say same name, version, links and
#     skill path. Version must match `SKILL.md` head too, or one place lie.
#   - Plugin skill path land on the one true skill folder, `skills/caveman-comments/`,
#     and that folder hold just the two skill files.
#   - No link in plugin files need SSH. Public HTTPS only, so a person with no key can
#     still get the skill.
#   - `install.py` work from a fresh unpacked copy (like a release zip: no `.git`), put
#     the very same bytes the plugin point at, and take all out again.
#   - Hand copy of the folder give a skill whose head name match its folder name.
#   - `docs/INSTALL.md` and `docs/COMPATIBILITY.md` use only the four status words, and
#     do not call untried ways "Verified".
#
# Needs: Python 3.9+ and its own library. No net. All writes go in temp folders that
# vanish after. Ug run this only through the project test runner.
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402

PLUGIN = os.path.join(REPO, ".claude-plugin")
SKILL = os.path.join(REPO, "skills", "caveman-comments")
HOME_URL = "https://github.com/lostabet/caveman-comments"
HTTPS_ADD = "/plugin marketplace add " + HOME_URL + ".git"
# The four status words both docs share. Ug keep this list same as the docs say.
LABELS = ("Verified", "Failed", "Expected", "Untested")
# Host home vars that move where `install.py` write. Drop them so test use fake home only.
MOVERS = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME")
# Fields plugin entry in marketplace must share with `plugin.json`. Two files, one truth.
SHARED = ("name", "version", "description", "license", "author", "homepage", "repository", "keywords")


def read(name):
    # Give back text of a repo file, path given with `/`.
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def strict_json(name):
    # Load a plugin file. Same key twice? Python keep last one quiet, so we yell instead.
    def once(pairs):
        keys = [key for key, _ in pairs]
        if len(keys) != len(set(keys)):
            raise AssertionError("{}: a key is there twice".format(name))
        return dict(pairs)

    with open(os.path.join(PLUGIN, name), encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=once)


def skill_version():
    # Pull `version:` from `SKILL.md` head. Head shape is fixed by other tests, so one regex do.
    head = read("skills/caveman-comments/SKILL.md").split("\n---\n", 1)[0]
    found = re.search(r'^\s+version:\s*"?([^"\n]+)"?\s*$', head, re.M)
    if not found:
        raise AssertionError("SKILL.md head has no metadata version")
    return found.group(1)


def files_in(top):
    # Map of every file under `top` (path with `/`) to its bytes. Skip Python leftovers.
    out = {}
    for folder, folders, names in os.walk(top):
        folders[:] = sorted(f for f in folders if f != "__pycache__")
        for name in sorted(names):
            if name.endswith((".pyc", ".pyo")):
                continue
            path = os.path.join(folder, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, top).replace(os.sep, "/")] = handle.read()
    return out


def section(text, head):
    # Text from heading `head` up to next heading of same or higher rank.
    level = len(head) - len(head.lstrip("#"))
    # Head may be first line of file, with no line break before it. Pad so one search fit both.
    start = ("\n" + text).index("\n" + head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def rows(body, first):
    # Rows of the md table whose top row start with `first`, minus top row and dash row.
    lines = body.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("| " + first + " |"))
    out = []
    for line in lines[at + 2:]:
        if not line.startswith("|"):
            break
        out.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return out


class ManifestCase(unittest.TestCase):
    def setUp(self):
        self.plugin = strict_json("plugin.json")
        self.market = strict_json("marketplace.json")
        self.entry = self.market["plugins"][0]

    def test_entry_matches_plugin_file(self):
        # Marketplace entry and `plugin.json` must not drift. Drift mean list show one thing, install get other.
        self.assertEqual(len(self.market["plugins"]), 1)
        for key in SHARED:
            with self.subTest(key=key):
                self.assertIn(key, self.plugin)
                self.assertEqual(self.entry.get(key), self.plugin[key])
        self.assertEqual(self.market["name"], self.plugin["name"])

    def test_versions_agree_everywhere(self):
        version = skill_version()
        self.assertEqual(self.plugin["version"], version)
        self.assertEqual(self.entry["version"], version)
        self.assertEqual(self.market["metadata"]["version"], version)

    def test_links_need_no_ssh(self):
        # Person with no SSH key must still reach every link. So HTTPS only.
        for name in ("plugin.json", "marketplace.json"):
            text = read(".claude-plugin/" + name)
            with self.subTest(name=name):
                self.assertNotIn("git@", text)
                self.assertNotIn("ssh://", text)
        for doc in (self.plugin, self.entry):
            for key in ("homepage", "repository"):
                with self.subTest(key=key):
                    self.assertEqual(doc[key], HOME_URL)

    def test_source_is_skill_folder_only(self):
        # Source point at skill folder, not repo top, so host copy only skill files into plugin cache.
        # Folder hold no plugin file, so entry must say `strict: false` and name skill itself.
        self.assertEqual(self.entry["source"], "./skills/caveman-comments")
        self.assertIs(self.entry["strict"], False)
        self.assertEqual(self.entry["skills"], ["./"])
        root = os.path.realpath(os.path.join(REPO, self.entry["source"]))
        self.assertEqual(root, os.path.realpath(SKILL))
        self.assertTrue(os.path.isfile(os.path.join(REPO, ".claude-plugin", "plugin.json")))

    def test_skill_path_is_the_one_canonical_folder(self):
        # Plugin, `install.py` and `npx skills add` all read this one folder. No second copy.
        # Entry skill path count from its own source folder; plugin file path count from repo top.
        for base, doc in ((REPO, self.plugin), (os.path.join(REPO, self.entry["source"]), self.entry)):
            self.assertEqual(len(doc["skills"]), 1)
            full = os.path.realpath(os.path.join(base, doc["skills"][0]))
            self.assertEqual(full, os.path.realpath(SKILL))
            self.assertEqual(full, os.path.realpath(install.SOURCE))
        self.assertEqual(sorted(files_in(SKILL)), ["SKILL.md", "references/style.md"])

    def test_skill_folder_holds_no_host_files(self):
        # Skill folder stay plain and host-neutral: no plugin file, no host config inside it.
        names = files_in(SKILL)
        for name in names:
            with self.subTest(name=name):
                self.assertNotIn(".claude-plugin", name)
                self.assertFalse(name.endswith(".json"))


class InstallerPathCase(unittest.TestCase):
    def setUp(self):
        # Fresh unpacked copy, like a release zip: skill, installer, plugin files, no `.git`.
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top, ignore_errors=True)
        self.copy, self.home, self.work = (os.path.join(self.top, n) for n in ("unpacked", "home", "work"))
        os.makedirs(self.home)
        os.makedirs(self.work)
        shutil.copytree(SKILL, os.path.join(self.copy, "skills", "caveman-comments"))
        shutil.copytree(PLUGIN, os.path.join(self.copy, ".claude-plugin"))
        shutil.copy(os.path.join(REPO, "install.py"), self.copy)
        self.env = {k: v for k, v in os.environ.items() if k not in MOVERS}
        self.env.update(HOME=self.home, USERPROFILE=self.home, PYTHONDONTWRITEBYTECODE="1")

    def run_tool(self, *argv):
        # Run the copied `install.py` in its own isolated Python, so nothing from this repo sneaks in.
        done = subprocess.run([sys.executable, "-I", os.path.join(self.copy, "install.py"), *argv],
                              env=self.env, cwd=self.work, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_user_scope_from_unpacked_copy(self):
        # Each agent in user scope: same bytes as plugin skill, then home blank again after uninstall.
        want = files_in(SKILL)
        for agent in ("claude", "codex", "copilot", "gemini"):
            with self.subTest(agent=agent):
                self.run_tool("install", "--agent", agent)
                found = [f for f, _, names in os.walk(self.home) if "SKILL.md" in names]
                self.assertEqual(len(found), 1, found)
                got = files_in(found[0])
                got.pop(install.RECORD)
                self.assertEqual(got, want)
                self.run_tool("uninstall", "--agent", agent)
                self.assertEqual(os.listdir(self.home), [])

    def test_project_scope_needs_no_git(self):
        # Project with no `.git` above it: `--project` name it, so the tool need not hunt.
        self.run_tool("install", "--agent", "claude", "--project", self.work)
        placed = os.path.join(self.work, ".claude", "skills", "caveman-comments")
        got = files_in(placed)
        got.pop(install.RECORD)
        self.assertEqual(got, files_in(SKILL))
        self.run_tool("uninstall", "--agent", "claude", "--project", self.work)
        self.assertEqual(os.listdir(self.work), [])
        self.assertEqual(os.listdir(self.home), [])

    def test_dry_run_from_copy_writes_nothing(self):
        out = self.run_tool("install", "--agent", "claude", "--dry-run")
        self.assertIn("would create", out)
        self.assertEqual(os.listdir(self.home), [])

    def test_generic_prompt_from_copy(self):
        # Ollama way: prompt files hold the skill body with no head.
        self.run_tool("install", "--agent", "ollama")
        base = os.path.join(self.home, ".caveman-comments")
        with open(os.path.join(base, "SYSTEM.txt"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith("# Caveman Comments"))
        self.assertNotIn("\nname: caveman-comments\n", text)
        self.run_tool("uninstall", "--agent", "ollama")
        self.assertEqual(os.listdir(self.home), [])


class ManualCopyCase(unittest.TestCase):
    def test_plain_copy_is_a_valid_skill(self):
        # Hand copy: folder name must equal skill name in head, or host may skip or rename it.
        with tempfile.TemporaryDirectory() as top:
            target = os.path.join(top, "skills", "caveman-comments")
            shutil.copytree(SKILL, target)
            with open(os.path.join(target, "SKILL.md"), encoding="utf-8") as handle:
                head = handle.read().split("\n---\n", 1)[0]
            self.assertIn("\nname: " + os.path.basename(target) + "\n", head)
            self.assertTrue(os.path.isfile(os.path.join(target, "references", "style.md")))
            self.assertEqual(files_in(target), files_in(SKILL))


class DocsCase(unittest.TestCase):
    def setUp(self):
        self.install = read("docs/INSTALL.md")
        self.compat = read("docs/COMPATIBILITY.md")

    def test_install_guide_gives_https_plugin_form(self):
        self.assertIn("    " + HTTPS_ADD + "\n", self.install)
        body = section(self.install, "## Public install without credentials")
        self.assertIn(HTTPS_ADD, body)
        self.assertIn("Permission denied (publickey)", body)
        for row in rows(body, "Method"):
            with self.subTest(row=row[0]):
                self.assertIn(row[2].split(":")[0].split(";")[0].split(" ")[0], LABELS)

    def test_install_guide_table_uses_labels(self):
        body = section(self.install, "# Installing")
        for row in rows(body, "Method"):
            with self.subTest(row=row[0]):
                self.assertIn(row[3].split(":")[0].split(" ")[0], LABELS)
        for label in LABELS:
            self.assertIn("**" + label + "**", body)

    def test_compat_public_table(self):
        body = section(self.compat, "## Install methods from the public repository")
        for label in LABELS:
            with self.subTest(label=label):
                self.assertIn("**" + label + ":**", body)
        table = rows(body, "Install method and source")
        status = {row[0]: row[1] for row in table}
        for cell in status.values():
            self.assertIn(cell, LABELS)
        self.assertEqual(set(status.values()), set(LABELS))
        # Claims stay small: no-key plugin and HTTPS plugin form were never run, so never "Verified".
        for name, cell in status.items():
            if "without a GitHub SSH key" in name or name.startswith("Claude Code plugin, `https"):
                with self.subTest(row=name):
                    self.assertIn(cell, ("Expected", "Untested"))
            if "Release archive" in name or "Live session after a GitHub install" in name:
                with self.subTest(row=name):
                    self.assertEqual(cell, "Untested")
        self.assertEqual(status["Gemini CLI live session after `npx skills add`"], "Failed")

    def test_compat_method_table_has_labels(self):
        body = section(self.compat, "### By install method")
        for row in rows(body, "Method"):
            with self.subTest(row=row[0]):
                self.assertIn(row[1], LABELS)

    def test_cache_scope_is_told(self):
        # Plugin source is skill folder, so only skill files land in plugin cache. Docs must say what gets copied.
        body = " ".join(section(self.install, "## Claude Code plugin").split())
        self.assertIn('"source": "./skills/caveman-comments"', body)
        self.assertIn("only `SKILL.md` and `references/style.md`", body)


if __name__ == "__main__":
    unittest.main()
