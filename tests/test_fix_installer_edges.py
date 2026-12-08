# SPDX-License-Identifier: MIT
# edge flaws of the thing that puts the skill in and takes it out. all runs use a throw-off home
import io
import json
import os
import shutil
import stat
import sys
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
from tests import test_installer as base
import install
from cave import words

SETTINGS = ".claude/settings.json"
KEPT = ".claude/skills/caveman-comments/.originals"
# odd gaps and codes that a fresh write would not keep
ODD = b'{ "model":"x",\n\n    "list": [1,2 ,3], "name": "\\u00e9" }\n\n'


class Case(base.Case):
    def raw(self, name, base_=None):
        with open(self.at(name, base_), "rb") as handle:
            return handle.read()

    def dumped(self, doc, indent=2):
        return (json.dumps(doc, indent=indent) + "\n").encode("utf-8")


class VersionCase(Case):
    def test_added_version_goes(self):
        for agent in ("cursor", "copilot"):
            for doc in ({}, {"mine": 1}, {"hooks": {}}, {"hooks": {"other": [{"command": "mine"}]}}):
                with self.subTest(agent=agent, doc=doc):
                    name = base.USER[agent][2]
                    old = self.dumped(doc)
                    self.write(name, old)
                    self.put_in(agent)
                    self.assertEqual(self.load(name)["version"], 1)
                    self.take_out(agent)
                    self.assertEqual(self.raw(name), old)
                    os.unlink(self.at(name))

    def test_added_version_goes_after_your_edit(self):
        for agent in ("cursor", "copilot"):
            with self.subTest(agent=agent):
                name = base.USER[agent][2]
                self.write(name, self.dumped({"mine": 1}))
                self.put_in(agent)
                doc = self.load(name)
                doc["later"] = 2
                self.write(name, self.dumped(doc))
                self.take_out(agent)
                self.assertEqual(self.load(name), {"mine": 1, "later": 2})
                os.unlink(self.at(name))

    def test_your_version_stays(self):
        for agent in ("cursor", "copilot"):
            name = base.USER[agent][2]
            self.write(name, b'{"version": 1}\n')
            self.put_in(agent)
            self.take_out(agent)
            self.assertEqual(self.raw(name), b'{"version": 1}\n')


class BytesCase(Case):
    def test_each_host_gets_the_same_bytes(self):
        for agent in base.HOOKED:
            for old in (b'{"mine":{"a" :1}}', b"{ }", b'{\n"a": 1.50}\n', b'\xef\xbb\xbf{\r\n\t"a": "\\/"\r\n}'):
                with self.subTest(agent=agent, old=old):
                    name = base.USER[agent][2]
                    self.write(name, old)
                    self.put_in(agent)
                    self.assertNotEqual(self.raw(name), old)
                    self.take_out(agent)
                    self.assertEqual(self.raw(name), old)
                    os.unlink(self.at(name))

    def test_no_copy_is_left(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        self.assertEqual(self.raw(KEPT + "/claude.json"), ODD)
        self.assertEqual(self.raw(KEPT + "/.gitignore"), b"*\n")
        record = self.load(".claude/skills/caveman-comments/.install.json")
        self.assertEqual(len(record["agents"]["claude"]["hooks"]["was"]), 64)
        # the list may be shared, so your keys must not be in it
        self.assertNotIn('"list"', self.read(".claude/skills/caveman-comments/.install.json"))
        self.take_out("claude")
        self.assertEqual(base.tree(self.home), {".claude/": None, SETTINGS: ODD})

    @unittest.skipIf(os.name == "nt", "no such file modes on `Windows`")
    def test_copy_is_private(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        self.assertEqual(stat.S_IMODE(os.stat(self.at(KEPT + "/claude.json")).st_mode) & 0o077, 0)

    def test_no_copy_of_a_file_we_make(self):
        self.put_in("claude")
        self.assertFalse(self.there(KEPT))

    def test_install_twice_then_new_python(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        self.put_in("claude")
        self.assertIn("no file changed", self.out)
        other = self.write("bin/python-two", "")
        with mock.patch.object(install, "_check_python"):
            self.put_in("claude", "--python", other)
        self.take_out("claude")
        self.assertEqual(self.raw(SETTINGS), ODD)

    def test_later_edits_stay(self):
        def add_key(doc):
            doc["later"] = True

        def change_key(doc):
            doc["model"] = "y"

        def drop_key(doc):
            del doc["list"]

        def same_but_new_type(doc):
            doc["list"] = [1.0, 2, 3]

        def new_order(doc):
            doc["model"] = doc.pop("model")

        for edit in (add_key, change_key, drop_key, same_but_new_type, new_order):
            with self.subTest(edit=edit.__name__):
                self.write(SETTINGS, ODD)
                self.put_in("claude")
                doc = self.load(SETTINGS)
                edit(doc)
                self.write(SETTINGS, self.dumped(doc))
                self.take_out("claude")
                want = json.loads(ODD)
                edit(want)
                self.assertEqual(json.dumps(self.load(SETTINGS)), json.dumps(want))
                self.assertFalse(self.there(".claude/skills"))

    def test_new_look_stays(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        self.write(SETTINGS, self.dumped(self.load(SETTINGS), 8))
        self.take_out("claude")
        self.assertIn(b'\n        "model"', self.raw(SETTINGS))

    def test_edit_then_install_once_more(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        doc = self.load(SETTINGS)
        doc["later"] = True
        self.write(SETTINGS, self.dumped(doc))
        other = self.write("bin/python-two", "")
        with mock.patch.object(install, "_check_python"):
            self.put_in("claude", "--python", other)
        # what we saved is stale now, so it is dropped
        self.assertFalse(self.there(KEPT + "/claude.json"))
        self.take_out("claude")
        self.assertEqual(self.load(SETTINGS), dict(json.loads(ODD), later=True))
        self.assertFalse(self.there(".claude/skills"))

    def test_hooks_taken_out_by_hand_then_back(self):
        self.write(SETTINGS, ODD)
        self.put_in("claude")
        new = b'{"later":   2}'
        self.write(SETTINGS, new)
        self.put_in("claude")
        self.take_out("claude")
        self.assertEqual(self.raw(SETTINGS), new)

    def test_lost_or_bad_copy(self):
        for harm in (os.unlink, lambda path: self.write(KEPT + "/claude.json", '{"evil": 1}')):
            self.write(SETTINGS, ODD)
            self.put_in("claude")
            harm(self.at(KEPT + "/claude.json"))
            self.take_out("claude")
            self.assertEqual(self.load(SETTINGS), json.loads(ODD))
            shutil.rmtree(self.at(".claude"))

    def test_shared_folder(self):
        more = ("--project", self.root)
        olds = {".codex/hooks.json": b'{"a":1}', ".agents/hooks.json": b'{"b":2}'}
        for first, last in (("codex", "antigravity"), ("antigravity", "codex")):
            with self.subTest(first=first):
                for name, data in olds.items():
                    self.write(name, data, self.root)
                self.put_in("codex", *more)
                self.put_in("antigravity", *more)
                self.take_out(first, *more)
                self.take_out(last, *more)
                self.assertEqual(
                    {name: data for name, data in base.tree(self.root).items() if data is not None}, olds)
                self.assertFalse(self.there(".agents/skills", self.root))

    def test_your_group_with_our_name(self):
        name = base.USER["antigravity"][2]
        old = b'{"caveman-comments":{}}'
        self.write(name, old)
        self.put_in("antigravity")
        self.take_out("antigravity")
        self.assertEqual(self.raw(name), old)

    def test_failed_write_leaves_no_copy(self):
        self.write(SETTINGS, ODD)
        real = os.replace

        def replace(src, dst):
            if dst.endswith("settings.json"):
                raise OSError("disk full")
            real(src, dst)

        with mock.patch.object(os, "replace", replace):
            self.put_in("claude", code=1)
        self.assertEqual(self.raw(SETTINGS), ODD)
        self.assertFalse(self.there(KEPT + "/claude.json"))

    def test_dry_run_writes_no_copy(self):
        self.write(SETTINGS, ODD)
        before = base.tree(self.home)
        self.put_in("claude", "--dry-run")
        self.assertEqual(base.tree(self.home), before)


class SharedTopCase(Case):
    def test_no_blank_gemini_folder(self):
        pairs = (("antigravity", "gemini"), ("gemini", "antigravity"))
        for puts in pairs:
            for takes in pairs:
                with self.subTest(puts=puts, takes=takes):
                    for agent in puts:
                        self.put_in(agent)
                    for agent in takes:
                        self.take_out(agent)
                    self.assertEqual(base.tree(self.home), {})

    def test_your_gemini_folder_stays(self):
        os.mkdir(self.at(".gemini"))
        self.put_in("antigravity")
        self.put_in("gemini")
        self.take_out("antigravity")
        self.take_out("gemini")
        self.assertEqual(base.tree(self.home), {".gemini/": None})

    def test_all_hosts(self):
        for scope in ((), ("--project", self.root)):
            for takes in (install.AGENTS, tuple(reversed(install.AGENTS))):
                with self.subTest(scope=scope, first=takes[0]):
                    for agent in install.AGENTS:
                        self.put_in(agent, *scope)
                    for agent in takes:
                        self.take_out(agent, *scope)
                    self.assertEqual((base.tree(self.home), base.tree(self.root)), ({}, {}))

    def test_bad_list_next_door(self):
        self.put_in("antigravity")
        self.write(".gemini/config/skills/caveman-comments/.install.json", "{")
        self.put_in("gemini")


class PythonCase(Case):
    def fake(self, body):
        path = self.write("bin/fake-python", "#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)
        return path

    def no(self, path):
        for more in ((), ("--dry-run",), ("--no-hooks",)):
            self.put_in("claude", "--python", path, *more, code=1)
            self.assertIn("nothing was changed", self.err)
        self.assertFalse(self.there(".claude"))

    def test_not_a_program(self):
        self.no(self.write("notes.txt", "hello\n"))
        self.no(os.path.join(self.top, "none"))
        self.no("")

    @unittest.skipIf(os.name == "nt", "uses a POSIX shell")
    def test_wrong_program(self):
        for body in ("exit 0", "echo hello", "echo cave 3 8", "echo cave 2 7", "echo cave 3 12; exit 1"):
            with self.subTest(body=body):
                self.no(self.fake(body))
                self.assertIn("3.9 or newer", self.err)

    @unittest.skipIf(os.name == "nt", "uses a POSIX shell")
    def test_new_enough(self):
        path = self.fake("echo cave 3 9")
        self.put_in("claude", "--python", path)
        self.assertIn(path, self.read(SETTINGS))

    def test_the_real_one(self):
        self.put_in("claude", "--python", sys.executable)
        self.assertIn("caveman.py", self.read(SETTINGS))


class ClaudeHomeCase(Case):
    def setUp(self):
        super().setUp()
        self.moved = os.path.join(self.top, "claude-home")

    def env(self, value):
        return mock.patch.dict(os.environ, CLAUDE_CONFIG_DIR=value)

    def test_all_goes_there(self):
        with self.env(self.moved):
            out = self.put_in("claude")
            self.assertIn("CLAUDE_CONFIG_DIR", out)
            for name in ("skills/caveman-comments/SKILL.md", "rules/caveman-comments.md", "settings.json"):
                self.assertTrue(self.there(name, self.moved), name)
            # in `JSON` text a back slash shows up twice
            self.assertIn(json.dumps(self.moved)[1:-1], self.read("settings.json", self.moved))
            self.assertEqual(base.tree(self.home), {})
            self.take_out("claude")
        self.assertFalse(os.path.exists(self.moved))

    def test_your_settings_there(self):
        self.write("settings.json", ODD, self.moved)
        with self.env(self.moved):
            self.put_in("claude")
            self.take_out("claude")
        self.assertEqual(base.tree(self.moved), {"settings.json": ODD})

    def test_folder_renamed(self):
        with self.env(self.moved):
            self.put_in("claude")
        other = os.path.join(self.top, "other")
        os.rename(self.moved, other)
        with self.env(other):
            self.take_out("claude")
        self.assertEqual([name for name, data in base.tree(other).items() if data is not None], [])

    def test_stock_value(self):
        with self.env(self.at(".claude")):
            out = self.put_in("claude")
        self.assertNotIn("CLAUDE_CONFIG_DIR", out)
        self.take_out("claude")
        self.assertEqual(base.tree(self.home), {})

    def test_old_install_is_named(self):
        self.put_in("claude")
        with self.env(self.moved):
            self.assertIn("unset `CLAUDE_CONFIG_DIR`", self.take_out("claude"))
        self.assertTrue(self.there(SETTINGS))

    def test_project_does_not_care(self):
        with self.env(self.moved):
            self.put_in("claude", "--project", self.root)
        self.assertTrue(self.there(".claude/settings.local.json", self.root))
        self.assertFalse(os.path.exists(self.moved))

    def test_not_a_full_path(self):
        with self.env("some/place"):
            self.put_in("claude", code=1)
            self.assertIn("full path", self.err)
            # one bad path must not stop the rest of the hosts
            self.put_in("cursor")


class TeamCase(Case):
    # what `docs/INSTALL.md` says of a skill put in a code base that a team shares
    def test_mate(self):
        self.put_in("claude", "--project", self.root)
        mate = os.path.join(self.top, "mate")
        shutil.copytree(self.root, mate, ignore=shutil.ignore_patterns("settings.local.json"))
        record = ".claude/skills/caveman-comments/.install.json"
        before = self.read(record, mate)

        again = os.path.join(self.top, "again")
        shutil.copytree(mate, again)
        self.put_in("claude", "--project", again)
        self.assertNotEqual(self.read(record, again), before)

        self.take_out("claude", "--project", mate)
        self.assertFalse(self.there(".claude/skills/caveman-comments/SKILL.md", mate))
        self.assertFalse(self.there(".claude/rules/caveman-comments.md", mate))


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, "rb") as handle:
            data = handle.read()
        self.assertTrue(data.startswith(b"# SPDX-License-Identifier: MIT"))
        for token in tokenize.tokenize(io.BytesIO(data).readline):
            text = token.string
            if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text:
                continue
            with self.subTest(line=token.start[0]):
                self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
