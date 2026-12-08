# SPDX-License-Identifier: MIT
# the one door: each verb, each of the six sets of rules, and the ways it says no
import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import caveman
from cave import config, repo, store, survey, words
from cave.model import Refused

SKILL = os.path.join(os.path.dirname(__file__), "..", "skill", "caveman-comments")
# one note with long words, one that must be kept, and some code
SRC = b"# SPDX-License-Identifier: MIT\n# initialize the counter\ntotal = 0\n"
NEW = b"# SPDX-License-Identifier: MIT\n# set the count\ntotal = 0\n"
SIX = [(mode, existing) for mode in ("practical", "strict") for existing in ("leave", "convert", "preserve")]


class CliCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        os.mkdir(self.root)
        patch = mock.patch.object(config, "VARIANT_PATH", os.path.join(self.top, "variant.json"))
        patch.start()
        self.addCleanup(patch.stop)

    def path(self, name):
        return os.path.join(self.root, *name.split("/"))

    def put(self, name, data=SRC):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def get(self, name):
        with open(self.path(name), "rb") as handle:
            return handle.read()

    def variant(self, **keys):
        self.put("../variant.json", json.dumps(keys).encode())

    def project(self, **keys):
        self.put(".caveman.json", json.dumps(keys).encode())

    def run_cli(self, *argv, root=True):
        out, err = io.StringIO(), io.StringIO()
        argv = (["--root", self.root] if root else []) + list(argv)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = caveman.main(argv)
        return code, out.getvalue(), err.getvalue()

    def asked(self, *argv, code=0):
        got, out, err = self.run_cli(*argv)
        self.assertEqual(got, code, err)
        return json.loads(out)

    def entry(self, name="a.py", body=" set the count", index=1):
        return {
            "file": name,
            "sha256": hashlib.sha256(self.get(name)).hexdigest(),
            "edits": [{"index": index, "body": body}],
        }

    def edits(self, *entries, raw=None):
        path = os.path.join(self.top, "edits.json")
        with open(path, "wb") as handle:
            handle.write(raw if raw is not None else json.dumps({"files": list(entries)}).encode())
        return path

    def refused(self, why, *entries, raw=None):
        # a no must leave all files and slips as they were
        edits = self.edits(*entries, raw=raw)
        before = self.snapshot()
        code, out, err = self.run_cli("apply", edits)
        self.assertNotEqual(code, 0, out)
        self.assertRegex(err, why)
        self.assertEqual(self.snapshot(), before)
        return code

    def snapshot(self):
        out = {}
        for folder, _, names in os.walk(self.root):
            for name in names:
                path = os.path.join(folder, name)
                if not os.path.islink(path) and name != "lock":
                    with open(path, "rb") as handle:
                        out[path] = handle.read()
        return out


class VariantCase(CliCase):
    def test_default(self):
        doc = self.asked("status")
        self.assertEqual(
            doc["rules"],
            {"enabled": None, "mode": "practical", "existing": "leave", "enforcement": "warn"},
        )
        self.assertEqual(set(doc["source"].values()), {"default"})

    def test_all_six(self):
        for mode, existing in SIX:
            with self.subTest(mode=mode, existing=existing):
                shutil.rmtree(self.root)
                os.mkdir(self.root)
                self.variant(mode=mode, existing=existing)
                self.put("a.py")
                rules = self.asked("scan", "a.py")["rules"]
                self.assertEqual((rules["mode"], rules["existing"]), (mode, existing))
                edits = self.edits(self.entry())
                code, _, err = self.run_cli("apply", edits)
                if existing == "leave":
                    self.assertEqual(code, 1)
                    self.assertIn("leave", err)
                    self.assertEqual(self.get("a.py"), SRC)
                    self.assertFalse(os.path.exists(self.path(".caveman")))
                    continue
                self.assertEqual(code, 0, err)
                self.assertEqual(self.get("a.py"), NEW)
                kept = store.records(self.root)
                self.assertEqual(len(kept), 1 if existing == "preserve" else 0)

    def test_mode_picks_the_words(self):
        # `config` is a term: good in one mode, bad in the next one
        self.put("a.py", b"# read the config\nx = 1\n")
        self.assertEqual(self.run_cli("check", "a.py")[0], 0)
        self.variant(mode="strict")
        code, out, _ = self.run_cli("check", "a.py")
        self.assertEqual(code, 1)
        self.assertIn("`config`", out)

    def test_root_file_beats_variant(self):
        self.variant(mode="strict", existing="convert", enforcement="off")
        self.project(existing="leave")
        doc = self.asked("status")
        self.assertEqual(doc["rules"]["existing"], "leave")
        self.assertEqual(doc["rules"]["mode"], "strict")
        self.assertEqual(doc["source"], {"mode": "variant", "existing": "project", "enforcement": "variant"})

    def test_off(self):
        self.variant(existing="preserve")
        self.put("a.py")
        self.assertEqual(self.run_cli("apply", self.edits(self.entry()))[0], 0)
        self.project(enabled=False)
        self.assertEqual(self.asked("scan", "a.py")["files"], [])
        self.assertEqual(self.run_cli("check", "a.py")[0], 0)
        self.refused("off for this code base", self.entry(body=" set it"))
        # you can still get it back
        self.assertEqual(len(self.asked("restore")["restored"]), 1)
        self.assertEqual(self.get("a.py"), SRC)

    def test_bad_rule_files(self):
        self.put("a.py")
        for data in (
            b"{", b"[]", b'{"mode": "loud"}', b'{"existing": null}', b'{"enabled": 1}',
            b'{"exist": "leave"}', b'{"mode": "strict", "mode": "strict"}', b"\xff",
            b'{"mode": ["strict"]}', b" " * 70000,
        ):
            with self.subTest(data=data[:40]):
                self.put(".caveman.json", data)
                code, _, err = self.run_cli("scan", "a.py")
                self.assertEqual(code, 2)
                self.assertIn(".caveman.json", err)
        os.remove(self.path(".caveman.json"))
        self.variant(enabled=True)
        self.assertEqual(self.run_cli("status")[0], 2)

    @unittest.skipUnless(hasattr(os, "symlink"), "no links")
    def test_linked_root_file(self):
        self.put("../far.json", b'{"existing": "convert"}')
        os.symlink(os.path.join(self.top, "far.json"), self.path(".caveman.json"))
        with self.assertRaises(Refused):
            config.load(self.root)


class ScanCase(CliCase):
    def test_shape(self):
        self.put("src/a.py")
        doc = self.asked("scan", "src")
        (file,) = doc["files"]
        self.assertEqual(file["file"], "src/a.py")
        self.assertEqual(file["language"], "python")
        self.assertEqual(file["sha256"], hashlib.sha256(SRC).hexdigest())
        # the kept line is not in the list, but spots still count it
        (note,) = file["comments"]
        self.assertEqual((note["index"], note["line"], note["kind"]), (1, 2, "line"))
        self.assertEqual(note["body"], " initialize the counter")
        self.assertIn("initialize", [word for word, _ in note["violations"]])
        self.assertEqual(doc["skipped"], [])

    def test_walk(self):
        self.put("a.py")
        self.put("sub/b.js", b"// hi there\nlet x = 1;\n")
        self.put("run", b"#!/bin/sh\n# say hi\necho hi\n")
        self.put("notes.txt", b"# not code\n")
        self.put("data", b"# not code\n")
        self.put("node_modules/c.py")
        self.put("build/d.py")
        doc = self.asked("scan", ".")
        self.assertEqual(sorted(f["file"] for f in doc["files"]), ["a.py", "run", "sub/b.js"])
        self.assertEqual(doc["skipped"], [])

    def test_lex_error_is_said(self):
        self.put("bad.py", b"# fine\ndef (:\n")
        self.put("good.py")
        doc = self.asked("scan", ".")
        self.assertEqual([f["file"] for f in doc["files"]], ["good.py"])
        (skip,) = doc["skipped"]
        self.assertEqual(skip["file"], "bad.py")
        self.assertIn("cannot be lexed", skip["why"])
        code, _, err = self.run_cli("check", "bad.py")
        self.assertEqual(code, 0)
        self.assertIn("skipped bad.py", err)
        self.assertIn("cannot be lexed", err)

    def test_asked_for_but_no(self):
        self.put("a.rs", b"// x\n")
        self.put("vendor/a.py")
        self.put("made.py", b"# @generated\n# do the thing\nx = 1\n")
        self.variant()
        for name in ("a.rs", "vendor/a.py", "vendor", "made.py", "gone.py", "../variant.json", self.top):
            with self.subTest(name=name):
                # a path that is not there is the one case that fails the run
                doc = self.asked("scan", name, code=2 if name == "gone.py" else 0)
                self.assertEqual(doc["files"], [])
                self.assertEqual(len(doc["skipped"]), 1)

    @unittest.skipUnless(hasattr(os, "symlink"), "no links")
    def test_links(self):
        self.put("../out/a.py")
        os.symlink(os.path.join(self.top, "out"), self.path("far"))
        os.symlink(os.path.join(self.top, "out", "a.py"), self.path("l.py"))
        doc = self.asked("scan", ".")
        self.assertEqual(doc["files"], [])
        self.assertEqual([s["file"] for s in doc["skipped"]], ["l.py"])
        doc = self.asked("scan", "far")
        self.assertEqual(doc["files"], [])
        self.assertIn("link", doc["skipped"][0]["why"])

    def test_find_the_root_from_below(self):
        self.put("sub/a.py")
        self.project(mode="strict")
        old = os.getcwd()
        os.chdir(self.path("sub"))
        try:
            code, out, err = self.run_cli("scan", "a.py", root=False)
        finally:
            os.chdir(old)
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual(doc["rules"]["mode"], "strict")
        self.assertEqual(doc["files"][0]["file"], "sub/a.py")

    def test_root_flag_past_the_verb(self):
        self.put("a.py")
        code, out, _ = self.run_cli("scan", "--root", self.root, "a.py", root=False)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["files"][0]["file"], "a.py")


class CheckCase(CliCase):
    def test_bad_words(self):
        self.put("a.py")
        code, out, err = self.run_cli("check", "a.py")
        self.assertEqual(code, 1)
        self.assertIn("a.py:2: comment 1: `initialize`: two or more syllables", out)
        self.assertIn("1 files checked", err)

    def test_clean(self):
        self.put("a.py", NEW)
        code, out, _ = self.run_cli("check", ".")
        self.assertEqual((code, out), (0, ""))

    def test_names_in_the_file(self):
        self.put("a.py", b"# bump counter\ncounter = 1\n")
        self.assertEqual(self.run_cli("check", "a.py")[0], 0)
        self.variant(mode="strict")
        self.assertEqual(self.run_cli("check", "a.py")[0], 1)

    def test_term_file(self):
        self.put("a.py", b"# ask the gizmo\nx = 1\n")
        self.assertEqual(self.run_cli("check", "a.py")[0], 1)
        self.put(".caveman-terms", b"gizmo\n")
        self.assertEqual(self.run_cli("check", "a.py")[0], 0)
        self.put(".caveman-terms", b"\xff")
        self.assertEqual(self.run_cli("check", "a.py")[0], 2)

    def test_names_by_tongue(self):
        cases = (
            ("javascript", 'let counter = "remember";', {"let", "counter"}),
            ("shell", 'counter=1\necho remember $value\nsetup() { :; }\n', {"counter", "value", "setup"}),
            ("yaml", "counter: remember this\n", {"counter"}),
            ("toml", "[server]\ncounter = 'remember'\n", {"server", "counter"}),
            ("python", "counter = 'remember'\nreturn_value = None\n", {"counter", "return_value"}),
            ("html", "<p>remember</p>", set()),
        )
        for lang, src, want in cases:
            with self.subTest(lang=lang):
                self.assertEqual(survey.names(src, [], lang), want)


class ApplyCase(CliCase):
    def setUp(self):
        super().setUp()
        self.variant(existing="convert")
        self.put("a.py")

    def test_dry_run(self):
        for existing in ("convert", "preserve"):
            with self.subTest(existing=existing):
                self.variant(existing=existing)
                before = self.snapshot()
                code, out, err = self.run_cli("apply", self.edits(self.entry()), "--dry-run")
                self.assertEqual(code, 0, err)
                self.assertIn("--- a/a.py", out)
                self.assertIn("\n-# initialize the counter\n+# set the count\n", out)
                self.assertIn("1 comments in 1 files would change", err)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse(os.path.exists(self.path(".caveman")))

    def test_dry_run_hides_no_trick(self):
        self.put("a.py", b"# initialize the counter\nx = '\x1b[2J'\n")
        code, out, _ = self.run_cli("apply", self.edits(self.entry(index=0)), "--dry-run")
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b", out)
        self.assertIn("\\u001b", out)

    def test_report(self):
        doc = self.asked("apply", self.edits(self.entry()))
        self.assertEqual(doc["applied"], [{"file": "a.py", "comments": 1}])
        self.assertEqual((doc["failed"], doc["not_tried"]), ([], []))

    def test_stale_scan(self):
        entry = self.entry()
        self.put("a.py", b"# new first line\n" + SRC)
        self.refused("changed since `scan`", entry)

    def test_one_bad_file_stops_all(self):
        self.put("b.py")
        self.refused("two or more syllables", self.entry(), self.entry("b.py", " initialize it"))

    def test_refusals(self):
        self.refused("protected", self.entry(index=0, body=" mine now"))
        self.refused("no comment with index", self.entry(index=7))
        self.refused("line breaks", self.entry(body=" a\nb"))
        self.put("c.js", b"/* old */\nlet x;\n")
        self.refused("comment mark", self.entry("c.js", " a */ run() /* ", 0))
        self.refused("outside the root", dict(self.entry(), file=os.path.join(self.top, "variant.json")))
        self.refused("not allowed", dict(self.entry(), file="../variant.json"))

    def test_read_only(self):
        os.chmod(self.path("a.py"), 0o444)
        self.refused("read only", self.entry())

    def test_bad_edit_files(self):
        good = self.entry()
        for why, raw in (
            ("cannot read the edits", b"{"),
            ("cannot read the edits", b'{"files": [], "files": []}'),
            ("just these keys", b"[]"),
            ("just these keys", json.dumps({"files": [dict(good, run="x")]}).encode()),
            ("must be a list", b'{"files": 1}'),
            ("listed twice", json.dumps({"files": [good, dict(good, file="./a.py")]}).encode()),
            ("listed twice", json.dumps({"files": [dict(good, edits=good["edits"] * 2)]}).encode()),
            ("whole number", json.dumps({"files": [dict(good, edits=[{"index": True, "body": ""}])]}).encode()),
            ("must be text", json.dumps({"files": [dict(good, sha256=1)]}).encode()),
        ):
            with self.subTest(raw=raw[:60]):
                self.assertEqual(self.refused(why, raw=raw), 2)
        self.assertEqual(self.run_cli("apply", os.path.join(self.top, "none.json"))[0], 2)

    def test_from_stdin(self):
        data = json.dumps({"files": [self.entry()]}).encode()
        with mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(data))):
            self.asked("apply", "-")
        self.assertEqual(self.get("a.py"), NEW)

    def test_late_fail_is_told(self):
        for name in ("b.py", "c.py"):
            self.put(name)
        real = repo.write

        def write(root, name, old, new):
            if name == "b.py":
                raise Refused("b.py: changed since it was read")
            real(root, name, old, new)

        edits = self.edits(self.entry(), self.entry("b.py"), self.entry("c.py"))
        with mock.patch.object(repo, "write", write):
            doc = self.asked("apply", edits, code=1)
        self.assertEqual([d["file"] for d in doc["applied"]], ["a.py"])
        self.assertEqual([d["file"] for d in doc["failed"]], ["b.py"])
        self.assertEqual(doc["not_tried"], ["c.py"])
        self.assertEqual(self.get("c.py"), SRC)


class KeepCase(CliCase):
    def setUp(self):
        super().setUp()
        self.variant(existing="preserve")
        self.put("a.py")
        self.put("sub/b.py")
        self.done = self.asked("apply", self.edits(self.entry(), self.entry("sub/b.py")))
        self.ids = [d["ids"][0] for d in self.done["applied"]]

    def test_status(self):
        records = self.asked("status")["records"]
        self.assertEqual((records["active"], records["retired"]), (2, 0))
        self.assertEqual(records["files"]["sub/b.py"], {"active": 1, "retired": 0})

    def test_restore_all(self):
        # the old text still comes back if the rules are now `leave`
        self.variant()
        doc = self.asked("restore")
        self.assertEqual(sorted(doc["restored"]), sorted(self.ids))
        self.assertEqual((self.get("a.py"), self.get("sub/b.py")), (SRC, SRC))

    def test_restore_by_path_and_id(self):
        self.assertEqual(self.asked("restore", "sub")["restored"], [self.ids[1]])
        self.assertEqual(self.get("a.py"), NEW)
        self.assertEqual(self.asked("restore", "--id", self.ids[0])["restored"], [self.ids[0]])
        self.assertEqual(self.get("a.py"), SRC)

    def test_clash(self):
        self.put("a.py", NEW.replace(b"set the count", b"by hand"))
        doc = self.asked("restore", code=1)
        self.assertEqual(doc["restored"], [])
        self.assertEqual(doc["conflicts"][0]["file"], "a.py")
        self.assertEqual(self.get("sub/b.py"), NEW)

    def test_retire_then_purge(self):
        self.assertEqual(self.asked("retire", "a.py")["retired"], [self.ids[0]])
        self.assertEqual(self.asked("restore", "a.py")["restored"], [])
        self.assertEqual(self.asked("purge", "a.py")["purged"], [self.ids[0]])
        self.assertEqual(self.asked("status")["records"]["files"], {"sub/b.py": {"active": 1, "retired": 0}})
        self.assertEqual(self.asked("purge")["purged"], [self.ids[1]])

    def test_path_out_of_bounds(self):
        for verb in ("restore", "retire", "purge"):
            with self.subTest(verb=verb):
                self.assertEqual(self.run_cli(verb, self.top)[0], 2)
        self.assertEqual(len(store.records(self.root)), 2)

    def test_damaged_slips(self):
        with open(self.path(".caveman/originals.json"), "a") as handle:
            handle.write("junk")
        self.assertIn("error", self.asked("status", code=2)["records"])
        self.assertEqual(self.run_cli("restore")[0], 2)
        self.put("c.py")
        self.refused("damaged", self.entry("c.py"))


class PreviewCase(CliCase):
    def test_says_no_where_keep_would(self):
        self.put("a.py", b"# old\nx = 1\n")
        with mock.patch.object(store._View, "anchor", return_value=False):
            with self.assertRaisesRegex(Refused, "twins"):
                store.preview(self.root, "a.py", {0: " new"})
        self.assertFalse(os.path.exists(self.path(".caveman")))

    def test_expect(self):
        self.put("a.py", b"# old\nx = 1\n")
        for call in (store.preview, store.preserve):
            with self.assertRaisesRegex(Refused, "changed since"):
                call(self.root, "a.py", {0: " new"}, expect=b"# was\nx = 1\n")
        self.assertEqual(self.get("a.py"), b"# old\nx = 1\n")


class InstalledCase(CliCase):
    def test_run_as_a_script(self):
        # the skill in a new place with its own `variant.json`, run just as a bot would
        there = os.path.join(self.top, "skill")
        shutil.copytree(os.path.join(SKILL, "scripts"), os.path.join(there, "scripts"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(os.path.join(SKILL, "data"), os.path.join(there, "data"))
        with open(os.path.join(there, "variant.json"), "w") as handle:
            json.dump({"mode": "strict", "existing": "convert"}, handle)
        self.put("a.py")

        def go(*argv):
            return subprocess.run(
                [sys.executable, "-B", os.path.join(there, "scripts", "caveman.py"), *argv],
                cwd=self.root, capture_output=True, timeout=60,
            )

        done = go("status")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["rules"]["mode"], "strict")
        self.assertEqual(go("check", "a.py").returncode, 1)
        done = go("apply", self.edits(self.entry()))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.get("a.py"), NEW)
        self.assertEqual(go("check", "a.py").returncode, 0)
        self.assertEqual(go("nope").returncode, 2)


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (caveman.__file__, config.__file__, survey.__file__, __file__):
            with open(path, "rb") as handle:
                data = handle.read()
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                text = token.string
                if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text or text.startswith("#!"):
                    continue
                with self.subTest(path=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
