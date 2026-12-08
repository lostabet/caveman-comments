# SPDX-License-Identifier: MIT
# `restore`, `retire` and `purge` must say no to a name that points at naught
import io
import os
import shutil
import tokenize
import unittest
from unittest import mock

from tests.test_cli import NEW, SRC, CliCase
from cave import store, words

VERBS = ("restore", "retire", "purge")
KEYS = {"restore": "restored", "retire": "retired", "purge": "purged"}
NO_ID = "0123456789abcdef"


class TargetCase(CliCase):
    def setUp(self):
        super().setUp()
        self.variant(existing="preserve")
        self.put("a.py")
        self.put("sub/b.py")
        done = self.asked("apply", self.edits(self.entry(), self.entry("sub/b.py")))
        self.a, self.b = (one["ids"][0] for one in done["applied"])

    def says_no(self, *argv, named):
        # code 2, each bad name told, no list shown, and all left as it was
        before = self.snapshot()
        code, out, err = self.run_cli(*argv)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(out, "")
        for name in named:
            self.assertIn(name, err)
        self.assertIn("no file or record was changed", err)
        self.assertEqual(self.snapshot(), before)
        return err

    def does(self, verb, *argv):
        return self.asked(verb, *argv)[KEYS[verb]]

    def status_of(self):
        return {record["id"]: record["status"] for record in store.records(self.root)}


class BadNameCase(TargetCase):
    def test_typo_path(self):
        for verb in VERBS:
            for name in ("a.pyy", "sub/c.py", "su", "nope/", "a.py/x"):
                with self.subTest(verb=verb, name=name):
                    self.says_no(verb, name, named=[name + ": no record and no such path"])

    def test_typo_full_path(self):
        for verb in VERBS:
            with self.subTest(verb=verb):
                self.says_no(verb, self.path("a.pyy"), named=["a.pyy"])

    def test_unknown_id(self):
        for verb in VERBS:
            for key in (NO_ID, self.a[:-1], self.a.upper() + "x", ""):
                with self.subTest(verb=verb, key=key):
                    self.says_no(verb, "--id=" + key, named=["--id " + key + ": no record has this id"])

    def test_one_bad_one_stops_all(self):
        for verb in VERBS:
            for argv, named in (
                (("a.py", "typo.py"), ["typo.py"]),
                (("typo.py", "sub"), ["typo.py"]),
                (("--id", self.a, "--id", NO_ID), [NO_ID]),
                (("a.py", "--id", NO_ID), [NO_ID]),
                (("typo.py", "--id", self.a), ["typo.py"]),
                (("one.py", "two.py", "--id", NO_ID), ["one.py", "two.py", NO_ID]),
            ):
                with self.subTest(verb=verb, argv=argv):
                    self.says_no(verb, *argv, named=named)

    def test_told_once(self):
        err = self.says_no("purge", "typo.py", "typo.py", "--id", NO_ID, "--id", NO_ID, named=[])
        self.assertEqual((err.count("typo.py"), err.count(NO_ID)), (1, 1))

    def test_disabled_project(self):
        self.project(enabled=False)
        for verb in VERBS:
            with self.subTest(verb=verb):
                self.says_no(verb, "typo.py", named=["typo.py"])
                self.says_no(verb, "--id", NO_ID, named=[NO_ID])
        # a good name still works when off
        self.assertEqual(self.does("restore", "a.py"), [self.a])
        self.assertEqual(self.get("a.py"), SRC)

    def test_store_is_not_called(self):
        for verb in VERBS:
            with self.subTest(verb=verb), mock.patch.object(store, verb) as call:
                self.says_no(verb, "a.py", "typo.py", named=["typo.py"])
                call.assert_not_called()

    def test_old_refusals_stay(self):
        for verb in VERBS:
            for name, why in (("../root/a.py", "`..`"), ("sub/../a.py", "`..`"), (self.top, "outside")):
                with self.subTest(verb=verb, name=name):
                    before = self.snapshot()
                    code, out, err = self.run_cli(verb, name)
                    self.assertEqual((code, out), (2, ""))
                    self.assertIn(why, err)
                    self.assertEqual(self.snapshot(), before)

    def test_damaged_records(self):
        with open(self.path(".caveman/originals.json"), "a") as handle:
            handle.write("junk")
        for verb in VERBS:
            with self.subTest(verb=verb):
                code, _, err = self.run_cli(verb, "a.py")
                self.assertEqual(code, 2)
                self.assertIn("damaged", err)


class GoodNameCase(TargetCase):
    def test_gone_file_with_records(self):
        os.remove(self.path("a.py"))
        self.assertEqual(self.does("retire", "a.py"), [self.a])
        self.assertEqual(self.does("purge", "a.py"), [self.a])
        self.assertEqual(self.status_of(), {self.b: "active"})
        # with the slip gone, the name now points at naught
        self.says_no("purge", "a.py", named=["a.py"])

    def test_gone_file_by_id(self):
        os.remove(self.path("a.py"))
        self.assertEqual(self.does("purge", "--id", self.a), [self.a])

    def test_gone_file_restore_is_a_clash(self):
        os.remove(self.path("a.py"))
        doc = self.asked("restore", "a.py", code=1)
        self.assertEqual([one["id"] for one in doc["conflicts"]], [self.a])

    def test_moved_file(self):
        os.rename(self.path("a.py"), self.path("c.py"))
        # the new name is there but has no slips; the old name has slips
        self.assertEqual(self.does("retire", "c.py"), [])
        self.assertEqual(self.does("retire", "a.py"), [self.a])
        self.assertEqual(self.does("purge", "a.py"), [self.a])

    def test_gone_folder_with_records(self):
        shutil.rmtree(self.path("sub"))
        self.assertEqual(self.does("retire", "sub"), [self.b])
        # the slip is now `retired`, and each form of the name still finds it
        for name in ("sub/", "./sub/b.py"):
            with self.subTest(name=name):
                self.assertEqual(self.does("retire", name), [])
        self.assertEqual(self.does("purge", self.path("sub")), [self.b])

    def test_folder(self):
        os.mkdir(self.path("empty"))
        for verb in VERBS:
            with self.subTest(verb=verb):
                self.assertEqual(self.does(verb, "empty"), [])
        self.assertEqual(self.does("restore", "sub/"), [self.b])
        self.assertEqual((self.get("a.py"), self.get("sub/b.py")), (NEW, SRC))
        self.assertEqual(sorted(self.does("purge", ".")), sorted([self.a, self.b]))

    def test_path_with_no_records(self):
        self.put("c.py")
        before = self.snapshot()
        for verb in VERBS:
            with self.subTest(verb=verb):
                self.assertEqual(self.does(verb, "c.py"), [])
        self.assertEqual(self.snapshot(), before)

    def test_restore_once_more(self):
        self.assertEqual(self.does("restore", "a.py"), [self.a])
        self.assertEqual(self.does("restore", "a.py"), [])
        self.assertEqual(self.does("restore", "--id", self.a), [])
        self.assertEqual(self.does("retire", "--id", self.a), [])
        self.assertEqual(self.does("purge", "--id", self.a), [self.a])

    def test_no_names(self):
        self.assertEqual(sorted(self.does("retire")), sorted([self.a, self.b]))
        self.assertEqual(self.does("restore"), [])
        self.assertEqual(sorted(self.does("purge")), sorted([self.a, self.b]))
        for verb in VERBS:
            with self.subTest(verb=verb):
                self.assertEqual(self.does(verb), [])

    def test_paths_read_from_root(self):
        # the shell sits some place else, where `a.py` is not
        there = os.getcwd()
        os.chdir(self.top)
        self.addCleanup(os.chdir, there)
        self.assertEqual(self.does("retire", "a.py"), [self.a])
        os.remove(self.path("sub/b.py"))
        self.assertEqual(self.does("purge", "sub/b.py"), [self.b])
        # a file by the shell does not count
        self.put("../loose.py")
        self.says_no("purge", "loose.py", named=["loose.py"])

    def test_paths_read_from_shell_with_no_root(self):
        there = os.getcwd()
        os.chdir(self.path("sub"))
        self.addCleanup(os.chdir, there)
        code, _, err = self.run_cli("retire", "a.py", root=False)
        self.assertEqual(code, 2, err)
        code, _, err = self.run_cli("retire", "b.py", root=False)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status_of(), {self.a: "active", self.b: "retired"})


class NoBoxCase(CliCase):
    # no `.caveman` box at all, and none must be made
    def setUp(self):
        super().setUp()
        self.put("a.py")

    def test_bad_names(self):
        for verb in VERBS:
            for argv in (("typo.py",), ("--id", NO_ID), ("a.py", "typo.py")):
                with self.subTest(verb=verb, argv=argv):
                    code, out, err = self.run_cli(verb, *argv)
                    self.assertEqual((code, out), (2, ""), err)
                    self.assertIn("no file or record was changed", err)
        self.assertFalse(os.path.exists(self.path(".caveman")))

    def test_good_names(self):
        for verb in VERBS:
            for argv in ((), ("a.py",), (".",)):
                with self.subTest(verb=verb, argv=argv):
                    self.assertEqual(self.asked(verb, *argv)[KEYS[verb]], [])
        self.assertFalse(os.path.exists(self.path(".caveman")))
        self.assertEqual(self.get("a.py"), SRC)


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, "rb") as handle:
            data = handle.read()
        for token in tokenize.tokenize(io.BytesIO(data).readline):
            if token.type != tokenize.COMMENT or "SPDX" in token.string:
                continue
            with self.subTest(line=token.start[0]):
                self.assertEqual(words.check(token.string[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
