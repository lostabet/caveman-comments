# SPDX-License-Identifier: MIT
# for a file with no end to its name, just the tool that the `#!` line runs picks the tongue
import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from tests import test_hooks
import caveman
from cave import config, survey
from cave.lex import language_for
from cave.model import Refused

BOM = b"\xef\xbb\xbf"
NOTE = b"\n# initialize the counter\ntotal = 0\n"

SHELL = (
    "#!/bin/sh",
    "#!/bin/bash",
    "#!/usr/local/bin/bash",
    "#! /bin/sh",
    "#!\t/bin/sh -e",
    "#!sh",
    "#!/bin/sh\r",
    "#!/usr/bin/env sh",
    "#!/usr/bin/env bash",
    "#!/usr/bin/env bash\r",
    "#!/usr/bin/env -S bash -eu",
    "#!/usr/bin/env -i sh",
    "#!/usr/bin/env -S LC_ALL=C bash",
    "#!/usr/bin/env /opt/tools/bin/bash",
    "#!/opt/python3/bin/sh",
    "#!/bin/sh /usr/bin/python",
)
PYTHON = (
    "#!/usr/bin/python",
    "#!/usr/bin/python2",
    "#!/usr/bin/python3",
    "#!/usr/bin/python2.7",
    "#!/usr/local/bin/python3.12",
    "#!/usr/bin/pythonw",
    "#!/usr/bin/pythonw3",
    "#!/usr/bin/pythonw3.12",
    "#! /usr/bin/python3",
    "#!/usr/bin/python3 -I\r",
    "#!/usr/bin/env python",
    "#!/usr/bin/env -S python3 -u",
    "#!/usr/bin/env -S PYTHONUTF8=1 python3",
    "#!/usr/bin/env --ignore-environment python3",
    "#!/opt/sh/bin/python3",
    "#!/usr/bin/python3 -m sh",
)
NONE = (
    "#!/opt/sh/bin/ruby",
    "#!/usr/bin/perl -w sh",
    "#!/opt/python-tools/bin/ruby",
    "#!/opt/bash/run",
    "#!/usr/bin/ruby bash",
    "#!/usr/bin/ruby /bin/sh",
    "#!/usr/bin/env ruby -S sh",
    "#!/usr/bin/env -u sh ruby",
    "#!/usr/bin/env --unknown bash",
    "#!/usr/bin/env FROM=/bin/sh ruby",
    "#!/bin/zsh",
    "#!/bin/dash",
    "#!/bin/ash",
    "#!/bin/ksh",
    "#!/usr/bin/fish",
    "#!/bin/csh",
    "#!/bin/rbash",
    "#!/bin/bash5",
    "#!/bin/sh.exe",
    "#!/bin/Sh",
    "#!/bin/sh/",
    "#!/bin/busybox sh",
    "#!/usr/bin/pythonista",
    "#!/usr/bin/python-config",
    "#!/usr/bin/python3-config",
    "#!/usr/bin/python3.",
    "#!/usr/bin/python.3",
    "#!/usr/bin/python3.12.1",
    "#!/usr/bin/python3.13t",
    "#!/usr/bin/python٣",
    "#!/usr/bin/Python",
    "#!/usr/bin/pypy3",
    "#!/usr/bin/env",
    "#!/usr/bin/env -S",
    "#!",
    "# !/bin/sh",
    " #!/bin/sh",
)


class NameCase(unittest.TestCase):
    def test_shell(self):
        for line in SHELL:
            with self.subTest(line=line):
                self.assertEqual(language_for("bin/tool", line), "shell")

    def test_python(self):
        for line in PYTHON:
            with self.subTest(line=line):
                self.assertEqual(language_for("bin/tool", line), "python")

    def test_left(self):
        for line in NONE:
            with self.subTest(line=line):
                self.assertIsNone(language_for("bin/tool", line))

    def test_name_end_wins(self):
        for top in ("#!/bin/sh", "#!/usr/bin/python3", "#!/opt/sh/bin/ruby"):
            with self.subTest(top=top):
                self.assertEqual(language_for("tool.py", top), "python")
                self.assertEqual(language_for("tool.sh", top), "shell")
                self.assertEqual(language_for("tool.lua", top), "lua")
                self.assertIsNone(language_for("tool.rb", top))


class FileCase(unittest.TestCase):
    def test_bom_and_line_ends(self):
        for top, lang in (
            (b"#!/bin/sh", "shell"),
            (b"#!/usr/bin/env bash", "shell"),
            (b"#!/usr/bin/env -S python3 -u", "python"),
            (b"#! /bin/sh", "shell"),
        ):
            for lead in (b"", BOM):
                for data in (top + NOTE, (top + NOTE).replace(b"\n", b"\r\n")):
                    with self.subTest(data=lead + data):
                        self.assertEqual(survey.look("tool", lead + data, "practical").lang, lang)

    def test_other_tool_is_refused(self):
        for lead in (b"", BOM):
            with self.subTest(lead=lead):
                with self.assertRaisesRegex(Refused, "unknown language"):
                    survey.look("tool", lead + b"#!/opt/sh/bin/ruby" + NOTE, "practical")


class WalkCase(unittest.TestCase):
    TAKEN = {
        "plain-sh": b"#!/bin/sh" + NOTE,
        "env-bash": b"#!/usr/bin/env bash" + NOTE,
        "env-python": b"#!/usr/bin/env -S python3 -u" + NOTE,
        "gap": b"#! /bin/sh" + NOTE,
        "crlf": (b"#!/bin/sh" + NOTE).replace(b"\n", b"\r\n"),
        "bom": BOM + b"#!/usr/bin/python3.12" + NOTE,
        "typed.sh": b"#!/opt/sh/bin/ruby" + NOTE,
    }
    LEFT = {
        "ruby-sh-path": b"#!/opt/sh/bin/ruby" + NOTE,
        "perl-sh-word": b"#!/usr/bin/perl -w sh" + NOTE,
        "ruby-python-path": b"#!/opt/python-tools/bin/ruby" + NOTE,
        "typed.rb": b"#!/bin/sh" + NOTE,
    }

    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        top = os.path.realpath(hold.name)
        self.root = os.path.join(top, "root")
        os.makedirs(os.path.join(self.root, "bin"))
        patch = mock.patch.object(config, "VARIANT_PATH", os.path.join(top, "variant.json"))
        patch.start()
        self.addCleanup(patch.stop)
        for name, data in dict(self.TAKEN, **self.LEFT).items():
            with open(os.path.join(self.root, "bin", name), "wb") as handle:
                handle.write(data)

    def run_cli(self, *argv, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = caveman.main(["--root", self.root] + list(argv))
        self.assertEqual(got, code, err.getvalue())
        return out.getvalue()

    def test_walk_with_check(self):
        out = self.run_cli("check", self.root, code=1)
        for name in self.TAKEN:
            self.assertIn("bin/{}:2:".format(name), out)
        for name in self.LEFT:
            self.assertNotIn("bin/" + name, out)

    def test_walk_with_scan(self):
        seen = json.loads(self.run_cli("scan", self.root))
        self.assertEqual(sorted(f["file"] for f in seen["files"]), sorted("bin/" + n for n in self.TAKEN))
        self.assertEqual(seen["skipped"], [])

    def test_named_file_is_skipped(self):
        path = os.path.join(self.root, "bin", "ruby-sh-path")
        seen = json.loads(self.run_cli("scan", path))
        self.assertEqual(seen["files"], [])
        self.assertEqual([s["file"] for s in seen["skipped"]], ["bin/ruby-sh-path"])
        self.assertIn("unknown language", seen["skipped"][0]["why"])


class RubyHookCase(test_hooks.HookCase):
    def test_other_tool_gets_no_word(self):
        for number, top in enumerate((
            "#!/opt/sh/bin/ruby",
            "#!/usr/bin/perl -w sh",
            "#!/opt/python-tools/bin/ruby",
        )):
            with self.subTest(top=top):
                name = "bin/other{}".format(number)
                self.assertEqual(self.said(self.write(name, top + "\n# calculate the total\n")), "")

    def test_shell_still_gets_a_word(self):
        out = self.write("bin/tool", "#!/bin/sh\n# calculate the total\n")
        self.assertIn("bin/tool:2: `calculate`", self.said(out))


if __name__ == "__main__":
    unittest.main()
