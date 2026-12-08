# SPDX-License-Identifier: MIT
# a shell file is changed just when `bash` shows the code is the same. else we say no.
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from tests import lexkit
from cave import edit, store, survey, words
from cave.lex import comments, hashmark
from cave.model import Refused

BOM = b"\xef\xbb\xbf"


PRINTS = lexkit.bash_prints()
NO_PRINT = "cannot be checked|cannot print"


class Case(unittest.TestCase):
    def good(self, data, old=b"old", new=b"new"):
        # the change goes in where `bash` can print, and gets a no where it can not
        edits = self.edits(data, old, new)
        if PRINTS:
            self.assertEqual(edit.apply(data, "shell", edits), data.replace(old, new))
        else:
            with self.assertRaisesRegex(Refused, NO_PRINT):
                edit.apply(data, "shell", edits)

    def edits(self, data, old=b"old", new=b"new"):
        src = data.decode()
        edits = {i: c.body(src).replace(old.decode(), new.decode())
                 for i, c in enumerate(comments(src, "shell")) if old.decode() in c.body(src)}
        self.assertTrue(edits)
        return edits

    def no(self, data, why):
        with self.assertRaisesRegex(Refused, why):
            edit.apply(data, "shell", self.edits(data))


class BomCase(Case):
    def test_refused(self):
        for data in (
            BOM + b"# old\n",
            BOM + b"# old check x > data.txt first\necho a\n",
            BOM + b"echo a\n# old\n",
            BOM + b"#!/bin/bash\n# old\n",
            BOM + b"echo a # old\r\n",
        ):
            with self.subTest(data=data):
                self.no(data, "BOM")

    def test_no_tool_is_run(self):
        with mock.patch.object(edit.subprocess, "run") as run:
            self.no(BOM + b"# old\n", "BOM")
        run.assert_not_called()

    def test_no_change_is_fine(self):
        data = BOM + b"# old\n"
        self.assertEqual(edit.apply(data, "shell", {0: " old"}), data)

    def test_words_are_still_checked(self):
        seen = survey.look("a.sh", BOM + b"# initialize it\n", "strict", frozenset())
        self.assertEqual(len(seen.notes), 1)

    def test_other_tongues(self):
        self.assertEqual(edit.apply(BOM + b"# a\n", "yaml", {0: " b"}), BOM + b"# b\n")


class ClosedCase(Case):
    # fake tools, so these run with and with no `bash`
    DATA = b"# old\necho a\n"

    def tool(self, *prints):
        left = list(prints)

        def run(command, **kw):
            if "--pretty-print" not in command:
                return mock.Mock(returncode=0)
            got = left.pop(0)
            if isinstance(got, Exception):
                raise got
            return mock.Mock(returncode=2 if got is None else 0, stdout=got)

        return run

    def faked(self, run, why, data=DATA):
        with mock.patch.object(edit.shutil, "which", return_value=os.path.abspath("bash")):
            with mock.patch.object(edit.subprocess, "run", run):
                self.no(data, why)

    def test_no_bash(self):
        for found in (None, "./bash"):
            with self.subTest(found=found):
                with mock.patch.object(edit.shutil, "which", return_value=found):
                    self.no(self.DATA, "bash was not found")

    def test_old_file_does_not_print(self):
        self.faked(self.tool(None, None), "cannot print the old file")

    def test_time_out(self):
        hang = subprocess.TimeoutExpired("bash", 1)
        self.faked(self.tool(hang, hang), "cannot print the old file")

    def test_tool_will_not_start(self):
        self.faked(mock.Mock(side_effect=OSError("gone")), "cannot print the old file")

    def test_prints_differ(self):
        self.faked(self.tool(b"one", b"two"), "alter the code")
        self.faked(self.tool(b"one", None), "alter the code")

    def test_one_way_is_enough_to_read(self):
        with mock.patch.object(edit.shutil, "which", return_value=os.path.abspath("bash")):
            with mock.patch.object(edit.subprocess, "run", self.tool(None, b"code", b"code")):
                self.assertEqual(edit.apply(b"# a\n", "shell", {0: " b"}), b"# b\n")

    def test_parse_error(self):
        # true with each `bash`, and with none
        self.no(b"# old\nfi\n", NO_PRINT)

    def test_other_tongues_need_no_tool(self):
        with mock.patch.object(edit.shutil, "which", return_value=None):
            self.assertEqual(edit.apply(b"// a\n", "javascript", {0: " b"}), b"// b\n")
            self.assertEqual(edit.apply(b"-- a\n", "lua", {0: " b"}), b"-- b\n")

    def test_plain_file(self):
        self.good(self.DATA)


class RestoreCase(unittest.TestCase):
    def test_restore_says_why(self):
        with tempfile.TemporaryDirectory() as root:
            file = os.path.join(root, "a.sh")
            with open(file, "wb") as handle:
                handle.write(b"# old text\nx=1\n")
            # a tool that says yes, so the slip can be made on each host
            yes = mock.Mock(return_value=mock.Mock(returncode=0, stdout=b"x=1\n"))
            with mock.patch.object(edit.shutil, "which", return_value=os.path.abspath("bash")):
                with mock.patch.object(edit.subprocess, "run", yes):
                    store.preserve(root, "a.sh", {0: " new text"})
            with mock.patch.object(edit.shutil, "which", return_value=None):
                out = store.restore(root)
            self.assertFalse(out.restored)
            self.assertIn("bash was not found", out.conflicts[0].why)
            with open(file, "rb") as handle:
                self.assertEqual(handle.read(), b"# new text\nx=1\n")


class MathCase(lexkit.LexCase):
    def test_refused(self):
        for src in (
            "((cat - ${u-(} <<E 2>&1))\n# body\nE\nexit 0\nfi\n",
            "((x + ${u-)}))\n# a\n",
            "echo $((x + ${u:-(}))\n",
            '((x + "${u-(}"))\n',
            "((x + ${u:-${v-(}}))\n",
            "((${a:-$(date)}))\n",
            "for ((i=${u-(}; i<2; i++)); do :; done\n",
        ):
            with self.subTest(src=src):
                self.refuse("shell", src)

    def test_still_read(self):
        for src in (
            "(( ${#a[@]} > (1 + 2) )) # a\n",
            "x=$(( ${y:-1} * (2) )) # a\n",
            "echo ${u-(} # a\n",
            "((x++)); echo ${u-)} # a\n",
        ):
            with self.subTest(src=src):
                self.check("shell", src, ["# a"])


class AliasCase(lexkit.LexCase):
    BODY = "t='[['\nv=' #b\n'\nt $v =~ (a| #b\n) ]]\n"

    def test_posix(self):
        self.refuse("shell", "set -o posix\nalias " + self.BODY)

    def test_each_spelling(self):
        for word in ("alias", "'alias'", '"alias"', "al\\ias", "\\alias", "al''ias", 'a"li"as', "al\\\nias",
                     "$'alias'", "$'\\x61lias'", '$"alias"', "command alias", "builtin 'alias'", "x=1 'alias'",
                     "true && 'alias'", "f() { 'alias'"):
            for top in ("set -o posix\n", "#!/bin/sh\n", "#!/usr/bin/env dash\n", "POSIXLY_CORRECT=1\n",
                        "set -o po\\six\n", "shopt -s expand'_'aliases\n", "#!/bin/bash --posix\n"):
                with self.subTest(word=word, top=top):
                    self.refuse("shell", top + word + " ll=ls\n")

    def test_still_read(self):
        for src in (
            "alias ll='ls -l' # a\n",
            "#!/bin/bash\n'alias' ll=ls # a\n",
            "#!/bin/sh\necho aliases 'an alias' \"$alias\" alias2 unalias # a\n",
            "set -o posix\necho hi # a\n",
        ):
            with self.subTest(src=src):
                self.check("shell", src, ["# a"])

    def test_odd_codes_do_not_crash(self):
        self.fuzz("shell", ["#!/bin/sh\n", "$'", "\\U", "\\x", "\\u", "F", "0", "a", "l", "'", '"', "\\", " "])


class DashCase(lexkit.LexCase):
    def test_refused(self):
        for top in ("#!/bin/sh\n", "#!/bin/dash\n", "#! /usr/bin/env sh\n", "#!/bin/sh -e\r\n"):
            for src in ("((x=1))\n", "((echo a) )\n", "echo $((1 + 2))\n", 'echo "$((1))"\n',
                        "x=`echo $((1))`\n"):
                with self.subTest(top=top, src=src):
                    self.refuse("shell", top + src)

    def test_still_read(self):
        for src in (
            "#!/bin/bash\n((x=1)) # a\n",
            "((x=1)) # a\n",
            "#!/bin/sh\n( (echo b) ) # a\n",
            "#!/bin/sh\necho '((' # a\n",
        ):
            with self.subTest(src=src):
                self.check("shell", src, ["# a"])


class OwnTextCase(Case):
    def test_refused(self):
        for code in (
            'sed -n \'s/^# //p\' "$0"',
            "grep '^##' $0",
            "awk '/^#/' \"${0}\"",
            'head -n 5 "$BASH_SOURCE"',
            'tail -n +2 "${BASH_SOURCE[0]}"',
            "cat \"${BASH_SOURCE[0]:-$0}\"",
            "cat < \"$0\"",
            "/bin/cat -- \"$0\"",
            "'sed' -n p \"$0\"",
            "\\cat \"$0\"",
            'x=$(grep -c . "$0")',
            'echo "$(sed -n 2p "$0")"',
            'sed -n 2p "$(readlink -f "$0")"',
            'me=$0\nsed -n 2p "$me"',
            'self="${BASH_SOURCE[0]}"\ngrep x "${self}"',
            "egrep x $0 | sort",
            "sed -n p \\\n  \"$0\"",
            'cat <<E\n$(grep x "$0")\nE',
        ):
            data = ("# old\n" + code + "\n").encode()
            with self.subTest(code=code):
                self.assertTrue(hashmark.reads_itself(data.decode()))
                self.no(data, "reads its own text")

    def test_free(self):
        for code in (
            'echo "usage: $0 file"',
            "awk '{print $0}' f.txt",
            "awk \"{print \\$0}\" f.txt",
            'cat "$(dirname "$0")/VERSION"',
            'cat "${0%/*}/VERSION"',
            'cat "$0.bak"',
            'grep x "$1"',
            "cat <<'E'\ngrep x $0\nE",
            "cat <<E\nusage: $0\nE",
            "# sed -n p $0",
            'cd "$(dirname "${BASH_SOURCE[0]}")" && cat VERSION',
            'exec "$0" "$@"',
            'name=$(basename "$0")\ngrep "$name" log',
        ):
            src = "# old\n" + code + "\n"
            with self.subTest(code=code):
                self.assertFalse(hashmark.reads_itself(src))

    def test_words_are_still_checked(self):
        data = b'# initialize it\nsed -n 2p "$0"\n'
        self.assertEqual(len(survey.look("a.sh", data, "strict", frozenset()).notes), 1)


@unittest.skipUnless(PRINTS, "no bash that can print code")
class TrueBashCase(Case):
    def test_extglob(self):
        self.good(b"# old\necho !(a)\n")

    @unittest.skipIf(os.name == "nt", "the `bash` on `Windows` can read it")
    def test_crlf_that_bash_can_not_read(self):
        self.no(b"# old\r\nif true; then\r\n  :\r\nfi\r\n", "cannot print the old file")


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, encoding="utf-8") as handle:
            src = handle.read()
        for found in comments(src, "python"):
            body = found.body(src)
            if "SPDX" in body:
                continue
            with self.subTest(body=body):
                self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
