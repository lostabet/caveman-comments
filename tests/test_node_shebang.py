# SPDX-License-Identifier: MIT
# files with no end to their name that `node` runs are read as `JavaScript`
import contextlib
import hashlib
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests import lexkit, test_hooks
import caveman
from cave import config, edit, survey
from cave.lex import comments, language_for
from cave.model import Refused

TOP = "#!/usr/bin/env node"
SRC = b"#!/usr/bin/env node\n// initialize the counter\nlet total = 0\n"
NEW = b"#!/usr/bin/env node\n// set the count\nlet total = 0\n"
BOM = b"\xef\xbb\xbf"
FORMS = {"lf": SRC, "crlf": SRC.replace(b"\n", b"\r\n")}
FORMS.update({"bom-" + name: BOM + data for name, data in list(FORMS.items())})


def swapped(data):
    return data.replace(b"initialize the counter", b"set the count")


class NameCase(unittest.TestCase):
    def test_taken(self):
        for line in (
            "#!/usr/bin/env node",
            "#!/usr/bin/env nodejs",
            "#!/usr/bin/node",
            "#!/usr/local/bin/nodejs",
            "#! /usr/bin/node",
            "#!\t/usr/bin/env\tnode",
            "#!node",
            "#!/usr/bin/node --no-warnings",
            "#!/usr/bin/env node\r",
            "#!/usr/bin/env -S node --no-warnings",
            "#!/usr/bin/env -S nodejs --title bash",
            "#!/usr/bin/env -S NODE_ENV=production node",
            "#!/usr/bin/env -i node",
            "#!/usr/bin/env /opt/tools/bin/node",
            "#!/opt/sh/bin/node",
            "#!/opt/python3/bin/node",
        ):
            with self.subTest(line=line):
                self.assertEqual(language_for("bin/tool", line), "javascript")

    def test_left(self):
        for line in (
            "#!/usr/bin/env ts-node",
            "#!/usr/bin/ts-node",
            "#!/usr/bin/env -S ts-node --esm",
            "#!/usr/bin/env nodemon",
            "#!/usr/bin/env node18",
            "#!/usr/bin/env Node",
            "#!/usr/bin/env node.exe",
            "#!/opt/node/bin/deno",
            "#!/opt/node/run",
            "#!/usr/bin/node/",
            "#!/usr/bin/env deno run node",
            "#!/usr/bin/env -u node deno",
            "#!/usr/bin/env --unknown node",
            "#!/usr/bin/env",
            "#!",
            "// #!/usr/bin/env node",
            " #!/usr/bin/env node",
            "node",
            "",
        ):
            with self.subTest(line=line):
                self.assertIsNone(language_for("bin/tool", line))

    def test_old_kinds_stay(self):
        self.assertEqual(language_for("run", "#!/bin/sh"), "shell")
        self.assertEqual(language_for("run", "#!/usr/bin/env -S bash -e"), "shell")
        self.assertEqual(language_for("run", "#!/usr/bin/env python3"), "python")

    def test_name_end_wins(self):
        self.assertIsNone(language_for("tool.rb", TOP))
        self.assertIsNone(language_for("tool.v2", TOP))
        self.assertEqual(language_for("tool.py", TOP), "python")
        self.assertEqual(language_for("tool.ts", TOP), "typescript")


class LexNodeCase(lexkit.LexCase):
    def test_top_line_is_no_note(self):
        for top in ("#!/usr/bin/env node", "#!/usr/bin/env -S node --title=//x"):
            for end in ("\n", "\r\n"):
                for lead in ("", "﻿"):
                    with self.subTest(top=top, end=end, lead=lead):
                        self.check("javascript", lead + top + end + "// a" + end, ["// a"])


class ApplyCase(unittest.TestCase):
    def tried(self):
        for name, data in FORMS.items():
            with self.subTest(form=name):
                self.assertEqual(edit.apply(data, "javascript", {0: " set the count"}), swapped(data))
                # there is just the one note, so no spot points at the top line
                with self.assertRaises(Refused):
                    edit.apply(data, "javascript", {1: " set the count"})
                for body in (" set\n// the count", " a /* b", " eslint-disable"):
                    with self.assertRaises(Refused):
                        edit.apply(data, "javascript", {0: body})
        with self.assertRaises(Refused):
            edit.apply(SRC + b"let a = 'no end\n", "javascript", {0: " set the count"})

    def test_with_no_node(self):
        with mock.patch.object(edit.shutil, "which", return_value=None):
            with mock.patch.object(edit.subprocess, "run") as run:
                self.tried()
        run.assert_not_called()

    @unittest.skipUnless(shutil.which("node"), "no `node` here")
    def test_with_node(self):
        self.tried()

    def test_node_says_no(self):
        # a stand in for `node` that reads the old file but not the new one
        tool = os.path.abspath("node")
        with mock.patch.object(edit.shutil, "which", return_value=tool):
            with mock.patch.object(edit, "_passes", side_effect=[True, False]):
                with self.assertRaisesRegex(Refused, "node reads the old file"):
                    edit.apply(SRC, "javascript", {0: " set the count"})


class CliCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        os.makedirs(os.path.join(self.root, "bin"))
        variant = os.path.join(self.top, "variant.json")
        patch = mock.patch.object(config, "VARIANT_PATH", variant)
        patch.start()
        self.addCleanup(patch.stop)
        with open(variant, "w", encoding="ascii") as handle:
            json.dump({"existing": "convert"}, handle)

    def put(self, name, data):
        with open(os.path.join(self.root, "bin", name), "wb") as handle:
            handle.write(data)

    def get(self, name):
        with open(os.path.join(self.root, "bin", name), "rb") as handle:
            return handle.read()

    def run_cli(self, *argv, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = caveman.main(["--root", self.root] + list(argv))
        self.assertEqual(got, code, err.getvalue())
        return out.getvalue()

    def test_walk_with_check(self):
        for name, data in FORMS.items():
            self.put(name, data)
        self.put("typed", SRC.replace(b"env node", b"env ts-node"))
        self.put("odd.xyz", SRC)
        self.put("plain", b"// initialize the counter\n")
        out = self.run_cli("check", self.root, code=1)
        for name in FORMS:
            self.assertIn("bin/{}:2:".format(name), out)
        for name in ("typed", "odd.xyz", "plain"):
            self.assertNotIn("bin/" + name, out)

    def test_walk_sees_a_bom(self):
        full = os.path.join(self.root, "bin", "tool")
        self.put("tool", BOM + SRC)
        self.assertTrue(survey.is_source(full, "tool"))

    def test_scan_then_apply(self):
        for name, data in FORMS.items():
            self.put(name, data)
        seen = json.loads(self.run_cli("scan", self.root))
        self.assertEqual(sorted(f["file"] for f in seen["files"]), sorted("bin/" + n for n in FORMS))
        entries = []
        for found in seen["files"]:
            self.assertEqual(found["language"], "javascript")
            self.assertEqual([(c["index"], c["line"]) for c in found["comments"]], [(0, 2)])
            data = self.get(found["file"][4:])
            self.assertEqual(found["sha256"], hashlib.sha256(data).hexdigest())
            entries.append({
                "file": found["file"],
                "sha256": found["sha256"],
                "edits": [{"index": 0, "body": " set the count"}],
            })
        edits = os.path.join(self.top, "edits.json")
        with open(edits, "w", encoding="ascii") as handle:
            json.dump({"files": entries}, handle)
        self.run_cli("apply", edits)
        for name, data in FORMS.items():
            with self.subTest(form=name):
                self.assertEqual(self.get(name), swapped(data))
        self.assertEqual(self.get("lf"), NEW)
        self.run_cli("check", self.root)

    def test_lex_doubt_is_skipped(self):
        self.put("view", b"#!/usr/bin/env node\nconst a = <b>hi</b>\n")
        seen = json.loads(self.run_cli("scan", self.root))
        self.assertEqual(seen["files"], [])
        self.assertEqual([s["file"] for s in seen["skipped"]], ["bin/view"])

    def test_top_line_alone(self):
        self.put("bare", b"#!/usr/bin/env node\n")
        seen = json.loads(self.run_cli("scan", self.root))
        # a file with no note to change is not on the list, and it is not a skip
        self.assertEqual((seen["files"], seen["skipped"]), ([], []))
        self.assertEqual(comments("#!/usr/bin/env node\n", "javascript"), [])


class NodeHookCase(test_hooks.HookCase):
    def test_new_bad_note_is_told(self):
        for name, data in FORMS.items():
            with self.subTest(form=name):
                text = data.decode("utf-8").replace("initialize", "calculate")
                self.assertIn("bin/{}:2: `calculate`".format(name), self.said(self.write("bin/" + name, text)))


if __name__ == "__main__":
    unittest.main()
