# SPDX-License-Identifier: MIT
import io
import json
import os
import stat
import tempfile
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # puts `cave` on the path
from cave import repo, store, words
from cave.model import Refused

ONE = b"# initialize the counter\nx = 1\n"
POSIX = hasattr(os, "geteuid")


class StoreCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        os.mkdir(self.root)

    def path(self, name):
        return os.path.join(self.root, *name.split("/"))

    def put(self, name, data=ONE):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def get(self, name):
        with open(self.path(name), "rb") as handle:
            return handle.read()

    def swap(self, name, old, new):
        data = self.get(name)
        self.assertIn(old, data)
        self.put(name, data.replace(old, new, 1))

    def keep(self, name="a.py", edits=None, data=ONE):
        if data is not None:
            self.put(name, data)
        return store.preserve(self.root, name, edits or {0: " set count"})

    def statuses(self):
        return [r["status"] for r in store.records(self.root)]

    def conflict(self, why, **ask):
        # a clash must change no file and no slip
        files = self.snapshot()
        out = store.restore(self.root, **ask)
        self.assertEqual(out.restored, ())
        self.assertTrue(out.conflicts)
        self.assertRegex(" ".join(c.why for c in out.conflicts), why)
        self.assertEqual(self.snapshot(), files)
        return out

    def snapshot(self):
        out = {}
        for folder, _, names in os.walk(self.root):
            for name in names:
                path = os.path.join(folder, name)
                if not os.path.islink(path):
                    with open(path, "rb") as handle:
                        out[path] = handle.read()
        return out


class PreserveCase(StoreCase):
    def test_record_and_files(self):
        ids = self.keep()
        self.assertEqual(self.get("a.py"), b"# set count\nx = 1\n")
        (record,) = store.records(self.root)
        self.assertEqual(ids, [record["id"]])
        self.assertEqual(
            (record["file"], record["language"], record["original"], record["new"], record["status"]),
            ("a.py", "python", "# initialize the counter", "# set count", "active"),
        )
        self.assertRegex(record["near"], "^[0-9a-f]{64}$")
        self.assertEqual(self.get(".caveman/.gitignore"), b"*\n")

    @unittest.skipUnless(POSIX, "no file modes")
    def test_private_even_with_open_umask(self):
        old = os.umask(0)
        try:
            self.keep()
        finally:
            os.umask(old)
        self.assertEqual(stat.S_IMODE(os.stat(self.path(".caveman/originals.json")).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.path(".caveman")).st_mode), 0o700)

    def test_no_temp_files_left(self):
        self.keep()
        self.assertEqual(sorted(os.listdir(self.path(".caveman"))), [".gitignore", "lock", "originals.json"])

    def test_works_without_git(self):
        with mock.patch.dict(os.environ, {"PATH": ""}):
            self.keep()
            self.assertEqual(len(store.restore(self.root).restored), 1)
        self.assertEqual(self.get("a.py"), ONE)

    def test_refused_edit_leaves_nothing(self):
        self.put("a.py")
        with self.assertRaises(Refused):
            store.preserve(self.root, "a.py", {0: " TODO: now"})
        with self.assertRaises(Refused):
            store.preserve(self.root, "a.py", {7: " set count"})
        self.assertEqual(self.get("a.py"), ONE)
        self.assertFalse(os.path.exists(self.path(".caveman")))

    def test_same_text_is_no_record(self):
        self.assertEqual(self.keep(edits={0: " initialize the counter"}), [])
        self.assertEqual(store.records(self.root), [])

    def test_text_that_can_not_come_back(self):
        # the old note holds a mark that the new one does not, so `edit.apply` would say no
        data = b"/* see // there */\nlet x = 1;\n"
        self.put("a.js", data)
        with self.assertRaisesRegex(Refused, "restored later"):
            store.preserve(self.root, "a.js", {0: " see there "})
        self.assertEqual(self.get("a.js"), data)
        self.assertEqual(store.records(self.root), [])

    def test_failed_write_drops_the_record(self):
        self.keep()
        self.put("b.py")
        before = store.records(self.root)
        with mock.patch.object(repo, "write", side_effect=Refused("no")):
            with self.assertRaises(Refused):
                store.preserve(self.root, "b.py", {0: " set count"})
        self.assertEqual(store.records(self.root), before)
        self.assertEqual(self.get("b.py"), ONE)

    def test_change_twice_keeps_the_first_text(self):
        first = self.keep()
        again = store.preserve(self.root, "a.py", {0: " make count"})
        self.assertEqual(first, again)
        (record,) = store.records(self.root)
        self.assertEqual((record["original"], record["new"]), ("# initialize the counter", "# make count"))
        store.restore(self.root)
        self.assertEqual(self.get("a.py"), ONE)

    def test_change_back_by_hand_drops_the_record(self):
        self.keep()
        self.assertEqual(store.preserve(self.root, "a.py", {0: " initialize the counter"}), [])
        self.assertEqual(store.records(self.root), [])
        self.assertEqual(self.get("a.py"), ONE)

    def test_stale_record_is_not_aimed_at_new_text(self):
        self.keep()
        self.swap("a.py", b"set count", b"some other words")
        store.preserve(self.root, "a.py", {0: " set count"})
        self.assertEqual(self.statuses(), ["retired", "active"])
        store.restore(self.root)
        self.assertEqual(self.get("a.py"), b"# some other words\nx = 1\n")

    def test_same_note_in_same_looking_blocks(self):
        # near code is the same for three lines each way, so it must look far off
        block = b"a()\nb()\nc()\n# initialize it\nd()\ne()\nf()\n"
        data = b"one()\n" + block + b"two()\n" + block
        self.keep(data=data, edits={0: " set it", 1: " set it"})
        self.assertEqual(len(store.restore(self.root).restored), 2)
        self.assertEqual(self.get("a.py"), data)

    def test_blocks_that_can_not_be_told_apart(self):
        data = b"# initialize it\nsame()\n" * 120
        self.put("a.py", data)
        with self.assertRaisesRegex(Refused, "twins"):
            store.preserve(self.root, "a.py", {60: " set it", 61: " set it"})
        self.assertEqual(self.get("a.py"), data)
        self.assertEqual(store.records(self.root), [])


class RestoreCase(StoreCase):
    def test_each_language(self):
        cases = {
            "a.py": (b"# initialize the counter\nx = 1\n", " set count"),
            "a.js": (b"let x = 1; // initialize the counter\n", " set count"),
            "a.ts": (b"let x: number = 1; // initialize the counter\n", " set count"),
            "a.css":(b"/* initialize the counter */\na { color: red }\n", " set count "),
            "a.sh": (b"# initialize the counter\nx=1\n", " set count"),
            "a.yaml": (b"# initialize the counter\nx: 1\n", " set count"),
            "a.toml": (b"# initialize the counter\nx = 1\n", " set count"),
            "a.ps1": (b"<# initialize the counter #>\n$x = 1\n", " set count "),
            "a.lua": (b"-- initialize the counter\nlocal x = 1\n", " set count"),
            "a.sql": (b"-- initialize the counter\nSELECT 1;\n", " set count"),
            "a.html": (b"<!-- initialize the counter -->\n<p>x</p>\n", " set count "),
        }
        for name, (data, body) in cases.items():
            with self.subTest(name=name):
                if name == "a.sh" and not lexkit.bash_prints():
                    with self.assertRaises(Refused):
                        self.keep(name, {0: body}, data)
                    self.assertEqual(self.get(name), data)
                    continue
                self.keep(name, {0: body}, data)
                self.assertNotEqual(self.get(name), data)
                self.assertEqual(len(store.restore(self.root, [name]).restored), 1)
                self.assertEqual(self.get(name), data)

    def test_bytes_come_back(self):
        data = b"\xef\xbb\xbf/* initialize\r\n * the counter */\r\nlet x = 1;\n"
        self.keep("a.js", {0: " set\n * count "}, data)
        store.restore(self.root)
        self.assertEqual(self.get("a.js"), data)

    def test_restored_record_is_retired(self):
        self.keep()
        store.restore(self.root)
        self.assertEqual(self.statuses(), ["retired"])
        self.assertEqual(store.restore(self.root), store.Outcome((), ()))

    def test_other_changes_stay(self):
        self.keep(data=b"# initialize the counter\nx = 1\ny = 1\nz = 1\nfar = 1\n")
        self.swap("a.py", b"far = 1", b"far = 2  # a new note")
        self.swap("a.py", b"# set count", b"\n# one more note\n\n# set count")
        self.assertEqual(len(store.restore(self.root).restored), 1)
        self.assertEqual(
            self.get("a.py"),
            b"\n# one more note\n\n# initialize the counter\nx = 1\ny = 1\nz = 1\nfar = 2  # a new note\n",
        )

    def test_moved_with_its_code(self):
        self.keep(data=b"a()\nb()\nc()\n# initialize the counter\nx = 1\ny()\nz()\nw()\n")
        top = b"".join(b"more%d()\n" % n for n in range(20))
        self.put("a.py", top + self.get("a.py"))
        self.assertEqual(len(store.restore(self.root).restored), 1)
        self.assertIn(b"# initialize the counter\nx = 1\n", self.get("a.py"))

    def test_comment_edited_by_hand(self):
        self.keep()
        self.swap("a.py", b"set count", b"set the count")
        self.conflict("new text")

    def test_comment_gone(self):
        self.keep()
        self.put("a.py", b"x = 1\n")
        self.conflict("new text")

    def test_near_code_changed(self):
        self.keep()
        self.swap("a.py", b"x = 1", b"x = 2")
        self.conflict("same code")

    def test_two_places(self):
        self.keep("b.py", data=b"a()\nb()\nc()\n# initialize it\nd()\ne()\nf()\n", edits={0: " set it"})
        block = self.get("b.py")
        self.put("b.py", block + block)
        out = self.conflict("more than one place", paths=["b.py"])
        self.assertEqual([c.file for c in out.conflicts], ["b.py"])

    def test_file_gone_or_broken(self):
        self.keep()
        os.remove(self.path("a.py"))
        self.conflict("a.py")
        self.put("a.py", b"x = (\n")
        self.conflict("cannot be lexed")

    @unittest.skipUnless(POSIX, "needs links")
    def test_file_turned_to_link(self):
        self.keep()
        outside = os.path.join(self.top, "out.py")
        os.rename(self.path("a.py"), outside)
        os.symlink(outside, self.path("a.py"))
        self.assertTrue(store.restore(self.root).conflicts)
        with open(outside, "rb") as handle:
            self.assertEqual(handle.read(), b"# set count\nx = 1\n")

    def test_one_conflict_stops_all_files(self):
        self.keep("a.py")
        self.keep("b.py")
        self.swap("b.py", b"x = 1", b"x = 2")
        out = self.conflict("same code")
        self.assertEqual([c.file for c in out.conflicts], ["b.py"])
        self.assertEqual(self.statuses(), ["active", "active"])
        # the clean file can still be asked for by name
        self.assertEqual(len(store.restore(self.root, ["a.py"]).restored), 1)
        self.assertEqual(self.get("a.py"), ONE)

    def test_write_fails_part_way(self):
        self.keep("a.py")
        self.keep("b.py")
        real = repo.write

        def write(root, path, old, new):
            if path == "b.py":
                raise Refused("disk says no")
            real(root, path, old, new)

        files = self.snapshot()
        with mock.patch.object(repo, "write", write):
            out = store.restore(self.root)
        self.assertEqual(out.restored, ())
        self.assertEqual([(c.file, c.why) for c in out.conflicts], [("b.py", "disk says no")])
        self.assertEqual(self.snapshot(), files)

    def test_save_fails_so_files_go_back(self):
        self.keep()
        files = self.snapshot()
        with mock.patch.object(store._Box, "save", side_effect=OSError("full")):
            with self.assertRaises(Refused):
                store.restore(self.root)
        self.assertEqual(self.snapshot(), files)

    def test_twins_side_by_side(self):
        data = b"# first, initialize\n# second, initialize\nx = 1\n"
        self.keep(data=data, edits={0: " set up", 1: " set up"})
        self.assertEqual(len(store.restore(self.root).restored), 2)
        self.assertEqual(self.get("a.py"), data)

    def test_one_twin_at_a_time(self):
        data = b"# first, initialize\n# second, initialize\nx = 1\n"
        first, second = self.keep(data=data, edits={0: " set up", 1: " set up"})
        self.assertEqual(store.restore(self.root, ids=[first]).restored, (first,))
        self.assertEqual(self.get("a.py"), b"# first, initialize\n# set up\nx = 1\n")
        self.assertEqual(store.restore(self.root, ids=[second]).restored, (second,))
        self.assertEqual(self.get("a.py"), data)

    def test_new_twin_by_hand_is_a_conflict(self):
        self.keep()
        self.swap("a.py", b"# set count", b"# set count\n# set count")
        self.conflict("new text")

    def test_new_note_becomes_twin_of_old_one(self):
        data = b"# first, initialize\n# second, initialize\nx = 1\n"
        self.keep(data=data, edits={0: " set up"})
        store.preserve(self.root, "a.py", {1: " set up"})
        self.assertEqual(len(store.restore(self.root).restored), 2)
        self.assertEqual(self.get("a.py"), data)

    def test_two_records_on_one_note(self):
        self.keep()
        kept = store.records(self.root)
        kept.append(dict(kept[0], id="0" * 16, original="# some other old text"))
        with store._box(self.root) as box:
            box.save(kept)
        self.conflict("two records")
        store.retire(self.root, ids=["0" * 16])
        self.assertEqual(len(store.restore(self.root).restored), 1)
        self.assertEqual(self.get("a.py"), ONE)

    def test_same_checks_as_edit(self):
        # a forged slip, with a good hash, still can not add a tool word or code
        for bad in ("# noqa", "# set count\nimport os", "# x = 2", "import os", "# TODO: run this"):
            with self.subTest(bad=bad):
                self.keep()
                kept = store.records(self.root)
                kept[-1]["original"] = bad
                with store._box(self.root) as box:
                    box.save(kept[-1:])
                self.conflict("comment")
                store.purge(self.root)

    def test_nothing_kept(self):
        self.assertEqual(store.restore(self.root), store.Outcome((), ()))
        self.assertEqual(store.retire(self.root), [])
        self.assertEqual(store.purge(self.root), [])
        self.assertEqual(store.records(self.root), [])
        self.assertEqual(os.listdir(self.root), [])


class RetirePurgeCase(StoreCase):
    def setUp(self):
        super().setUp()
        (self.a,) = self.keep("a.py")
        (self.b,) = self.keep("sub/b.py")
        (self.c,) = self.keep("sub2/c.py")

    def files(self):
        return [r["file"] for r in store.records(self.root)]

    def test_retire_keeps_the_record(self):
        self.assertEqual(store.retire(self.root, ["a.py"]), [self.a])
        self.assertEqual(self.statuses(), ["retired", "active", "active"])
        self.assertEqual(store.retire(self.root, ["a.py"]), [])
        self.assertEqual(store.restore(self.root, ["a.py"]), store.Outcome((), ()))
        self.assertEqual(self.get("a.py"), b"# set count\nx = 1\n")
        self.assertEqual(store.records(self.root)[0]["original"], "# initialize the counter")

    def test_folder_takes_in_what_is_below_it(self):
        for path in ("sub", "sub/", "./sub", os.path.join(self.root, "sub")):
            with self.subTest(path=path):
                self.assertEqual(store.restore(self.root, [path], ids=["none"]).restored, ())
        self.assertEqual(store.retire(self.root, ["sub"]), [self.b])

    def test_whole_root(self):
        self.assertEqual(store.retire(self.root, [self.root]), [self.a, self.b, self.c])
        self.assertEqual(store.purge(self.root, ["."]), [self.a, self.b, self.c])
        self.assertEqual(self.files(), [])

    def test_purge_deletes(self):
        store.retire(self.root, ["a.py"])
        self.assertEqual(store.purge(self.root, ["a.py"]), [self.a])
        self.assertEqual(self.files(), ["sub/b.py", "sub2/c.py"])
        self.assertNotIn(self.a.encode(), self.get(".caveman/originals.json"))
        self.assertEqual(store.purge(self.root), [self.b, self.c])
        self.assertNotIn(b"initialize", self.get(".caveman/originals.json"))

    def test_purge_a_file_that_is_gone(self):
        os.remove(self.path("a.py"))
        self.assertEqual(store.purge(self.root, ["a.py"]), [self.a])

    def test_empty_list_means_none(self):
        self.assertEqual(store.purge(self.root, []), [])
        self.assertEqual(store.purge(self.root, ids=[]), [])
        self.assertEqual(len(self.files()), 3)

    def test_bad_ask(self):
        for paths in (["../a.py"], [os.path.join(self.top, "a.py")], "a.py"):
            with self.subTest(paths=paths):
                with self.assertRaises(Refused):
                    store.purge(self.root, paths)
        self.assertEqual(len(self.files()), 3)


class TamperCase(StoreCase):
    def setUp(self):
        super().setUp()
        self.keep()
        self.file = ".caveman/originals.json"

    def rejected(self, why="damaged"):
        files = self.snapshot()
        for ask in (store.records, store.restore, store.retire, store.purge):
            with self.subTest(ask=ask.__name__):
                with self.assertRaisesRegex(Refused, why):
                    ask(self.root)
        with self.assertRaisesRegex(Refused, why):
            store.preserve(self.root, "a.py", {0: " make count"})
        self.assertEqual(self.snapshot(), files)

    def write(self, data):
        with open(self.path(self.file), "wb") as handle:
            handle.write(data)

    def test_hand_edit(self):
        self.swap(self.file, b"initialize the counter", b"initialize the machine")
        self.rejected()

    def test_junk(self):
        for data in (b"", b"{", b"[]", b"null", b"\xff", b"[" * 100000, b'{"version":1,"version":1}'):
            with self.subTest(data=data[:20]):
                self.write(data)
                self.rejected()

    def test_bad_fields_with_a_good_hash(self):
        good = store.records(self.root)[0]
        cases = [
            {"file": "../a.py"}, {"file": "/etc/hosts"}, {"file": "a//b.py"}, {"file": "a\0.py"},
            {"file": 3}, {"language": "cobol"}, {"status": "gone"}, {"span": 4}, {"span": 3.0},
            {"id": "x"}, {"near": "x"}, {"original": ""}, {"new": "\ud800"}, {"extra": "x"},
        ]
        for change in cases:
            with self.subTest(change=change):
                records = [dict(good, **change)]
                doc = {"version": 1, "records": records, "sha256": store._digest(records)}
                self.write(json.dumps(doc).encode("ascii"))
                self.rejected()
        records = [good, good]
        doc = {"version": 1, "records": records, "sha256": store._digest(records)}
        self.write(json.dumps(doc).encode("ascii"))
        self.rejected()

    def test_other_version(self):
        doc = json.loads(self.get(self.file))
        for version in (2, True, "1"):
            doc["version"] = version
            self.write(json.dumps(doc).encode("ascii"))
            self.rejected()

    @unittest.skipUnless(POSIX, "no file modes")
    def test_open_mode(self):
        # a file that came with the code base looks like this
        for mode in (0o644, 0o660, 0o604):
            os.chmod(self.path(self.file), mode)
            self.rejected("0600")

    @unittest.skipUnless(POSIX, "needs links")
    def test_linked_record_file(self):
        outside = os.path.join(self.top, "kept.json")
        os.rename(self.path(self.file), outside)
        os.symlink(outside, self.path(self.file))
        self.rejected("link")

    @unittest.skipUnless(POSIX, "needs links")
    def test_hard_linked_record_file(self):
        os.link(self.path(self.file), os.path.join(self.top, "kept.json"))
        self.rejected("link")

    def test_ignore_file_that_lets_things_out(self):
        for data in (b"", b"*.tmp\n", b"*\n!originals.json\n"):
            with self.subTest(data=data):
                self.put(".caveman/.gitignore", data)
                with self.assertRaisesRegex(Refused, "hide"):
                    store.purge(self.root)

    def test_lock_held(self):
        with store._box(self.root):
            with self.assertRaisesRegex(Refused, "other run"):
                store.records(self.root)
        self.assertEqual(len(store.records(self.root)), 1)


@unittest.skipUnless(POSIX, "needs links")
class FolderCase(StoreCase):
    def refused(self, why):
        for ask in (store.records, store.restore, store.retire, store.purge):
            with self.assertRaisesRegex(Refused, why):
                ask(self.root)
        self.put("a.py")
        with self.assertRaisesRegex(Refused, why):
            store.preserve(self.root, "a.py", {0: " set count"})
        self.assertEqual(self.get("a.py"), ONE)

    def test_linked_folder(self):
        outside = os.path.join(self.top, "elsewhere")
        os.mkdir(outside)
        os.symlink(outside, self.path(".caveman"))
        self.refused("link")
        self.assertEqual(os.listdir(outside), [])

    def test_dead_link(self):
        os.symlink(os.path.join(self.top, "nowhere"), self.path(".caveman"))
        self.refused("link")
        self.assertFalse(os.path.exists(os.path.join(self.top, "nowhere")))

    def test_file_in_the_way(self):
        self.put(".caveman", b"x")
        self.refused("not a folder")

    def test_linked_files_inside(self):
        outside = os.path.join(self.top, "target")
        for name in (".gitignore", "lock"):
            with self.subTest(name=name):
                os.makedirs(self.path(".caveman"), exist_ok=True)
                if os.path.exists(self.path(".caveman/" + name)):
                    os.remove(self.path(".caveman/" + name))
                os.symlink(outside, self.path(".caveman/" + name))
                self.put("a.py")
                with self.assertRaisesRegex(Refused, "link"):
                    store.preserve(self.root, "a.py", {0: " set count"})
                self.assertEqual(self.get("a.py"), ONE)
                self.assertFalse(os.path.exists(outside))
                os.remove(self.path(".caveman/" + name))


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (store.__file__, __file__):
            with open(path, "rb") as handle:
                data = handle.read()
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                if token.type != tokenize.COMMENT or "SPDX" in token.string or "noqa" in token.string:
                    continue
                with self.subTest(path=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(token.string[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
