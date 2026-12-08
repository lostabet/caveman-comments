# SPDX-License-Identifier: MIT
# new text in a shell note must leave the code, as `bash` prints it, byte for byte the same
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401
from cave import edit, words
from cave.lex import comments
from cave.model import Comment, Refused

WHY = "alter the code as bash reads it"


def _prints():
    # true if the `bash` here can print code back
    tool = shutil.which("bash", path=edit._safe_path())
    return bool(tool) and edit._printed(tool, edit._PRINT, b"echo a\n", edit._safe_path()) is not None


PRINTS = _prints()


def fake(data, word):
    # a bad `lex` that calls `word` or its stand a note, as `RealToolCase.fake` does
    def find(src, lang):
        for text in (word, word.swapcase()):
            at = src.find(text)
            if at >= 0:
                return [Comment(at, at + len(text), at, at + len(text), "line")]
        return []

    with mock.patch.object(edit, "comments", find):
        with mock.patch.object(edit.protect, "reason", return_value=None):
            return edit.apply(data, "shell", {0: word.swapcase()})


@unittest.skipUnless(PRINTS, "no bash that can print code")
class StringTextCase(unittest.TestCase):
    # text that looks like a note but is not: just this rule can catch it
    def test_refused(self):
        for name, data in (
            ("single", b"echo 'abc'\n"),
            ("double", b'echo "# abc"\n'),
            ("lines", b"x='\n# abc\n'\n"),
            ("heredoc", b"cat <<E\n# abc\nE\n"),
            ("raw heredoc", b"cat <<'E'\n# abc\nE\n"),
            ("in a func", b"f() {\n  cat <<-E\n\t# abc\n\tE\n}\n"),
            ("in a sub shell", b'x=$(echo "# abc")\n'),
            ("back ticks", b"x=`echo '# abc'`\n"),
            ("array", b"a=(one '# abc')\n"),
            ("plain word", b"echo a#abc\n"),
            ("shebang first", b"#!/bin/bash\necho '# abc'\n"),
            ("crlf", b"echo '# abc'\r\n"),
            ("count", b"(( 1 # abc\n ))\n"),
        ):
            with self.subTest(name=name):
                with self.assertRaisesRegex(Refused, WHY):
                    fake(data, "abc")
        # a BOM now gets a no on sight
        with self.assertRaisesRegex(Refused, "BOM"):
            fake(b"\xef\xbb\xbfecho '# abc'\n", "abc")

    def test_the_old_check_would_let_it_by(self):
        with mock.patch.object(edit, "_same_print"):
            self.assertEqual(fake(b"echo 'abc'\n", "abc"), b"echo 'ABC'\n")

    def test_extglob(self):
        # `bash -n` fails on these, so it has naught to say
        for data in (
            b"shopt -s extglob\necho @(x|abc)\n",
            b"echo !(abc)\nls +(x)\n",
            b"#!/bin/bash -O extglob\ncase $1 in @(x|y)) echo '# abc' ;; esac\n",
        ):
            with self.subTest(data=data):
                with self.assertRaisesRegex(Refused, WHY):
                    fake(data, "abc")

    def test_note_to_one_way_but_not_the_other(self):
        # a sub shell with a note to plain `bash`, but a glob with `extglob` on
        data = b"shopt -s extglob\n!(echo x # abc\n)\n"
        with self.assertRaisesRegex(Refused, WHY):
            fake(data, "abc")


class NoteCase(unittest.TestCase):
    # true notes can still be changed, where `bash` can print the code
    def edits(self, src):
        found = comments(src, "shell")
        edits = {i: c.body(src).replace("old", "new")
                 for i, c in enumerate(found) if "old" in c.body(src)}
        self.assertTrue(edits)
        return edits

    def good(self, src):
        if not PRINTS:
            with self.assertRaises(Refused):
                edit.apply(src.encode(), "shell", self.edits(src))
            return
        out = edit.apply(src.encode(), "shell", self.edits(src))
        self.assertEqual(out, src.replace("old", "new").encode())

    def test_refused_places(self):
        # `bash` takes `then\r` as a word, so it can not read this. the one on `Windows` lets it by.
        crlf = ("if true; then\r\n  # old one\r\n  echo a\r\nfi\r\n", "cannot print the old file|cannot be checked")
        for src, why in (() if os.name == "nt" else (crlf,)) + (
            ("﻿# old one\necho a\n", "BOM"),
        ):
            with self.subTest(src=src):
                with self.assertRaisesRegex(Refused, why):
                    edit.apply(src.encode(), "shell", self.edits(src))

    def test_each_place(self):
        for name, src in (
            ("lone", "# old one\necho a\n"),
            ("tail", "echo a # old one\nb=2 # old two\n"),
            ("no end of line", "echo a # old one"),
            ("shebang", "#!/bin/bash\n# old one\necho a\n"),
            ("env shebang", "#!/usr/bin/env bash\n\n# old one\n\n\necho a\n"),
            ("posix shebang", "#!/bin/sh\n# old one\necho a\n"),
            ("if", "if true; then # old one\n  # old two\n  echo a # old six\nfi # old ten\n"),
            ("loop", "for i in 1 2; do\n  # old one\n  echo $i\ndone\n"),
            ("case", "case $1 in # old one\n  # old two\n  a) echo a ;; # old six\n"
                     "  # old ten\n  *) : ;;\nesac\n"),
            ("func", "f() { # old one\n  # old two\n  echo a\n} # old six\n"),
            ("array", "a=( # old one\n  x # old two\n  # old six\n  y\n)\n"),
            ("join", "echo a &&\n  # old one\n  echo b |\n  # old two\n  cat\n"),
            ("heredoc near", "cat <<E # old one\n# stays\nE\n# old two\n"),
            ("only notes", "# old one\n# old two\n"),
            ("extglob", "shopt -s extglob\n# old one\necho @(a|b) # old two\n"),
            ("crlf lone", "#!/bin/bash\r\n# old one\r\necho a # old two\r\n\r\nb=2\r\n"),
            ("odd text", "# old one\necho 'café \U0001f600' $'\\t' $\"hi\"\n"),
        ):
            with self.subTest(name=name):
                self.good(src)


class FallBackCase(unittest.TestCase):
    # fake tool, so these run with no `bash` too
    def apply(self, run):
        with mock.patch.object(edit.shutil, "which", return_value=os.path.abspath("bash")):
            with mock.patch.object(edit.subprocess, "run", run):
                return edit.apply(b"# a\n", "shell", {0: " b"})

    def tool(self, *prints):
        # `bash -n` says yes to all; each print takes the next of `prints`
        left = list(prints)
        self.seen = []

        def run(command, **kw):
            with open(command[-1], "rb") as handle:
                self.seen.append((command, kw, handle.read()))
            if "--pretty-print" not in command:
                return mock.Mock(returncode=0)
            got = left.pop(0)
            if isinstance(got, Exception):
                raise got
            return mock.Mock(returncode=2 if got is None else 0, stdout=got)

        return run

    def test_no_print_of_the_old_file(self):
        with self.assertRaisesRegex(Refused, "cannot print the old file"):
            self.apply(self.tool(None, None))
        self.assertEqual(len(self.seen), 4)

    def test_print_hangs_on_the_old_file(self):
        hang = subprocess.TimeoutExpired("bash", 1)
        with self.assertRaisesRegex(Refused, "cannot print the old file"):
            self.apply(self.tool(hang, hang))

    def test_old_prints_but_new_does_not(self):
        for got in (None, subprocess.TimeoutExpired("bash", 1), OSError("gone"), b"other"):
            with self.subTest(got=got):
                with self.assertRaisesRegex(Refused, WHY):
                    self.apply(self.tool(b"code", got))

    def test_the_old_rule_still_holds(self):
        with mock.patch.object(edit, "_passes", side_effect=[True, False]):
            with self.assertRaisesRegex(Refused, "but not the new one"):
                self.apply(self.tool())

    def test_clean_room(self):
        loose = {"BASH_ENV": "x.sh", "SHELLOPTS": "xtrace", "BASHOPTS": "extglob"}
        with mock.patch.dict(os.environ, loose):
            self.apply(self.tool(b"code", b"code"))
        prints = [item for item in self.seen if "--pretty-print" in item[0]]
        self.assertEqual([data for _, _, data in prints], [b"# a\n", b"# b\n"])
        for command, kw, _ in prints:
            self.assertEqual(command[1:-1], ["--noprofile", "--norc", "--pretty-print", "-n"])
            self.assertTrue(command[-1].endswith(".sh"))
            self.assertEqual(kw["timeout"], edit._WAIT)
            self.assertEqual(kw["stdin"], subprocess.DEVNULL)
            self.assertFalse(set(loose) & set(kw["env"]))
            self.assertFalse(os.path.exists(kw["cwd"]))

    def test_other_tongues_get_no_print(self):
        with mock.patch.object(edit.shutil, "which", return_value=os.path.abspath("node")):
            with mock.patch.object(edit.subprocess, "run", self.tool()):
                edit.apply(b"// a\n", "javascript", {0: " b"})
        self.assertEqual(len(self.seen), 2)


@unittest.skipUnless(PRINTS, "no bash that can print code")
class NoRunCase(unittest.TestCase):
    def test_no_command_runs(self):
        with tempfile.TemporaryDirectory() as folder:
            mark = os.path.join(folder, "ran").replace("\\", "/")
            code = (f": > '{mark}'\nx=$(: > '{mark}')\ny=`: > '{mark}'`\n: <(: > '{mark}')\n"
                    f"trap \": > '{mark}'\" EXIT\ncat <<E\n$(: > '{mark}')\nE\n")
            for head in ("", "shopt -s extglob\necho @(a)\n", "echo @(a)\n"):
                with self.subTest(head=head):
                    data = (head + "# a\n" + code).encode()
                    self.assertEqual(edit.apply(data, "shell", {0: " b"}),
                                     (head + "# b\n" + code).encode())
                    self.assertFalse(os.path.exists(mark))

    def test_it_did_read_the_code(self):
        path = edit._safe_path()
        tool = shutil.which("bash", path=path)
        out = edit._printed(tool, edit._PRINT, b"# gone\necho kept\n", path)
        self.assertIn(b"echo kept", out)
        self.assertNotIn(b"gone", out)


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, encoding="utf-8") as handle:
            src = handle.read()
        for found in comments(src, "python"):
            body = found.body(src)
            if "SPDX" in body or "noqa" in body:
                continue
            with self.subTest(body=body):
                self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
