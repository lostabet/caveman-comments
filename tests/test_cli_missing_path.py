# SPDX-License-Identifier: MIT
# a path you typed that is not there must not look like a clean run
import io
import json
import os
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import caveman
from cave import repo, words
from tests import test_cli

GONE = "this path does not exist"


class MissingCase(unittest.TestCase):
    # lend the set up of `CliCase`, but do not run its tests a new time
    setUp = test_cli.CliCase.setUp
    path = test_cli.CliCase.path
    put = test_cli.CliCase.put
    project = test_cli.CliCase.project
    run_cli = test_cli.CliCase.run_cli

    def link(self, target, name):
        try:
            os.symlink(target, self.path(name))
        except (AttributeError, NotImplementedError, OSError):
            self.skipTest("no links")

    def both(self, *paths, code, root=True):
        # run `check` and `scan` on the same paths
        got, out, err = self.run_cli("check", *paths, root=root)
        self.assertEqual(got, code, err)
        got, text, noise = self.run_cli("scan", *paths, root=root)
        self.assertEqual(got, code, noise)
        doc = json.loads(text)
        self.assertEqual(set(doc), {"rules", "files", "skipped"})
        for skip in doc["skipped"]:
            self.assertEqual(set(skip), {"file", "why"})
        return out, err, doc, noise

    def gone(self, name, err, doc, noise):
        line = "caveman: skipped {}: {}\n".format(name, GONE)
        self.assertEqual(err.count(line), 1, err)
        self.assertEqual(noise.count(line), 1, noise)
        self.assertEqual(doc["skipped"].count({"file": name, "why": GONE}), 1)

    def test_missing_file(self):
        _, err, doc, noise = self.both("gone.py", code=2)
        self.gone("gone.py", err, doc, noise)
        self.assertEqual(doc["files"], [])

    def test_missing_folder(self):
        for name in ("lost", "lost/", "lost/deep/a.py"):
            with self.subTest(name=name):
                _, err, doc, noise = self.both(name, code=2)
                self.gone(name, err, doc, noise)

    def test_file_used_as_folder(self):
        self.put("a.py", test_cli.NEW)
        _, err, doc, noise = self.both("a.py/b.py", code=2)
        self.gone("a.py/b.py", err, doc, noise)

    def test_unknown_kind_and_skip_folder(self):
        # no such file is no such file, what its name may be
        for name in ("gone.rs", "vendor/gone.py", "../gone.py"):
            with self.subTest(name=name):
                _, err, doc, noise = self.both(name, code=2)
                self.gone(name, err, doc, noise)

    def test_mixed_with_bad_words(self):
        self.put("a.py")
        self.put("sub/b.py")
        out, err, doc, noise = self.both("gone.py", "a.py", "lost", "sub", code=2)
        self.gone("gone.py", err, doc, noise)
        self.gone("lost", err, doc, noise)
        self.assertIn("a.py:2: comment 1: `initialize`", out)
        self.assertIn("sub/b.py:2: comment 1: `initialize`", out)
        self.assertIn("2 files checked, 2 skipped", err)
        self.assertEqual([f["file"] for f in doc["files"]], ["a.py", "sub/b.py"])
        self.assertEqual([s["file"] for s in doc["skipped"]], ["gone.py", "lost"])

    def test_named_twice(self):
        _, err, doc, noise = self.both("gone.py", "gone.py", code=2)
        self.gone("gone.py", err, doc, noise)

    def test_odd_chars_are_not_shown_raw(self):
        code, _, err = self.run_cli("check", "gone\x1b[2J.py")
        self.assertEqual(code, 2)
        self.assertNotIn("\x1b", err)

    def test_dangling_link(self):
        # the link is there, so it is skipped as all links are
        self.link(self.path("nowhere.py"), "l.py")
        _, err, doc, noise = self.both("l.py", code=0)
        self.assertEqual(doc["files"], [])
        (skip,) = doc["skipped"]
        self.assertEqual(skip["file"], "l.py")
        self.assertIn("link", skip["why"])
        self.assertIn("skipped l.py", err)
        self.assertNotIn(GONE, err + noise)

    def test_past_a_dangling_link(self):
        self.link(self.path("nowhere"), "far")
        _, err, doc, noise = self.both("far/a.py", code=2)
        self.gone("far/a.py", err, doc, noise)

    def test_root_paths(self):
        # with `--root`, a path is read from the root and not from where you are
        self.put("sub/a.py", test_cli.NEW)
        here = os.path.join(self.top, "else")
        os.mkdir(here)
        with open(os.path.join(here, "only_here.py"), "wb") as handle:
            handle.write(test_cli.NEW)
        old = os.getcwd()
        os.chdir(here)
        try:
            _, err, doc, _ = self.both("sub/a.py", self.path("sub/a.py"), code=0)
            self.assertNotIn(GONE, err)
            self.assertEqual(doc["skipped"], [])
            _, err, doc, noise = self.both("only_here.py", code=2)
            self.gone("only_here.py", err, doc, noise)
        finally:
            os.chdir(old)

    def test_no_root_flag(self):
        self.put("sub/a.py", test_cli.NEW)
        self.project()
        old = os.getcwd()
        os.chdir(self.path("sub"))
        try:
            self.both("a.py", code=0, root=False)
            _, err, doc, noise = self.both("sub/a.py", code=2, root=False)
            self.gone("sub/a.py", err, doc, noise)
        finally:
            os.chdir(old)

    def test_there_but_skipped(self):
        self.put("bad.py", b"def (:\n")
        self.put("made.py", b"# @generated\n# do the thing\nx = 1\n")
        self.put("big.py", b"#" * (repo.LIMIT + 1))
        self.put("a.rs", b"// x\n")
        self.put("vendor/a.py")
        for name in ("bad.py", "made.py", "big.py", "a.rs", "vendor/a.py", "vendor", self.top):
            with self.subTest(name=name):
                _, err, doc, noise = self.both(name, code=0)
                self.assertEqual(len(doc["skipped"]), 1)
                self.assertNotIn(GONE, err)
                self.assertEqual(noise, "")

    def test_lost_in_a_walk(self):
        # a file that is gone once the walk has seen it is just skipped
        self.put("a.py")
        with mock.patch.object(os, "walk", return_value=[(self.root, [], ["gone.py"])]):
            _, err, doc, noise = self.both(".", code=0)
        self.assertEqual([s["file"] for s in doc["skipped"]], ["gone.py"])
        self.assertNotIn(GONE, err + noise)

    def test_other_stat_faults(self):
        # no right to look is not the same as not there
        for error, want in (
            (PermissionError(13, "no"), False),
            (FileNotFoundError(2, "no"), True),
            (NotADirectoryError(20, "no"), True),
        ):
            with self.subTest(error=error):
                with mock.patch.object(os, "lstat", side_effect=error):
                    self.assertIs(caveman._is_missing("x"), want)
        # the code `Windows` gives for a name such as `*.py`
        error = OSError(22, "no")
        error.winerror = 123
        with mock.patch.object(os, "lstat", side_effect=error):
            self.assertIs(caveman._is_missing("x"), True)

    def test_off(self):
        self.project(enabled=False)
        _, err, doc, noise = self.both("gone.py", code=0)
        self.assertEqual(doc["skipped"], [])
        self.assertNotIn(GONE, err + noise)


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
