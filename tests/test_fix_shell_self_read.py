# SPDX-License-Identifier: MIT
# a script that reads its own notes gets a no. marks in quotes must not hide that.
import unittest
from unittest import mock

from tests import lexkit
from cave import edit, survey
from cave.lex import comments, hashmark
from cave.model import Refused

PRINTS = lexkit.bash_prints()


class Case(unittest.TestCase):
    def no(self, code, top=""):
        src = top + "# old\n" + code + "\n"
        with self.subTest(code=code):
            self.assertTrue(hashmark.reads_itself(src))
            # the no comes first, so no tool is run
            with mock.patch.object(edit.subprocess, "run") as run:
                with self.assertRaisesRegex(Refused, "reads its own text"):
                    edit.apply(src.encode(), "shell", {len(comments(src, "shell")) - 1 if top else 0: " new"})
            run.assert_not_called()

    def free(self, code):
        src = "# old\n" + code + "\n"
        with self.subTest(code=code):
            self.assertFalse(hashmark.reads_itself(src))
            if PRINTS:
                data = src.encode()
                self.assertEqual(edit.apply(data, "shell", {0: " new"}), data.replace(b"# old", b"# new"))


class QuotedMarkCase(Case):
    def test_from_the_task(self):
        for code in (
            'sed -n "2s/^# //p;3q" "$0"',
            'sed -n "2,/^$/{s/^# //p;}" "$0"',
            'grep -E "^# (Usage|Options)" "$0"',
            'sed -n "2s/^# \\(.*\\)/&/p" "$0"',
        ):
            self.no(code)

    def test_more(self):
        for code in (
            'sed -n "2p\n3q" "$0"',
            'grep -E "a&&b" $0',
            'grep "<$x>" "$0"',
            'grep $"a|b" "$0"',
            'grep "${x:-a;b}" "$0"',
            "grep ${x:-'a;b'} \"$0\"",
            'grep ${x:-"a|b"} "$0"',
            'sed -n "$((1|2))p" "$0"',
            'sed -n "$(echo 2; echo p)" "$0"',
            'sed -n "$(echo 2 | tr 2 3)p" "$0"',
            'sed -n "`echo 2; echo p`" "$0"',
            'sed -n "$(a; b)" "$(readlink -f "$0")"',
            'x=$(sed -n "$(a; b)" "$0"; echo)',
            'echo "$(true; grep "a;b" "$0")"',
            'me=$(readlink -f "$0" || echo "$0")\nsed -n "1p;2p" "$me"',
        ):
            self.no(code)


class MoreToolsCase(Case):
    def test_tools(self):
        for code in (
            'cut -c3- "$0"',
            'cut -d";" -f1 "$BASH_SOURCE"',
            "perl -ne 'print if s/^# //' \"$0\"",
            'perl -pe "s/a;b//" "${BASH_SOURCE[0]}"',
            'mapfile -t lines < "$0"',
            'readarray -t lines <"${BASH_SOURCE[0]}"',
        ):
            self.no(code)

    def test_redirects(self):
        for code in (
            'while read -r line; do echo "$line"; done < "$0"',
            'read -r first < "$0"',
            "exec 3<$0",
            "exec 3<> \"$0\"",
            'x=$(< "$0")',
            'x="$(<"$0")"',
            'sort 0< "${0}"',
            'read -r x < "$(readlink -f "$0")"',
            'me=$0\nread -r x < "$me"',
            'tr a b < \\\n  "$0"',
        ):
            self.no(code)

    def test_under_a_shebang(self):
        self.no('read -r x < "$0"', top="#!/bin/bash\n")


class FreeCase(Case):
    def test_free(self):
        for code in (
            'echo "usage: $0"',
            'dirname "$0"',
            'cd "$(dirname "$0")"',
            'cd "$(dirname "$0")" || exit 1',
            'cd "$(dirname "$0")" && ls | cut -f1',
            'HERE=$(cd "$(dirname "$0")" && pwd)\ncat "$HERE/VERSION"',
            'echo "usage: $0 <file>"',
            'echo "usage: tool < $0"',
            'echo "usage: $0 [a|b]; see docs" | cut -c1-5',
            'cat <<< "usage" ; echo "$0"',
            'read -r x <<< "$0"',
            "cut -d: -f1 /etc/hosts\necho \"$0\"",
            "x=$(cut -f1 data; echo)\necho \"$0\"",
            "perl -e 'print $0'",
            'echo "$cut ${perl} $0"',
        ):
            self.free(code)


class NotCaughtCase(unittest.TestCase):
    # the docs name these as not seen. if one gets a no, fix the docs.
    def test_through_a_name_or_a_function(self):
        for code in (
            'a=$0\nb=$a\nsed -n 2p "$b"',
            'x="$PWD/$0"\nsed -n 2p "$x"',
            'show() { sed -n 2p "$1"; }\nshow "$0"',
        ):
            with self.subTest(code=code):
                self.assertFalse(hashmark.reads_itself("# old\n" + code + "\n"))

    def test_alias_from_a_sourced_file(self):
        self.assertFalse(hashmark.reads_itself('# old\n. ./lib.sh\nshow "$0"\n'))

    def test_no_shebang_is_read_as_bash(self):
        self.assertEqual(len(comments("x=$((1 + 2)) # a\n", "shell")), 1)


class SkippedCase(unittest.TestCase):
    def test_sh_sums_are_not_looked_at(self):
        for top in ("#!/bin/sh\n", "#!/usr/bin/env dash\n"):
            data = (top + "# initialize it\nx=$((1 + 2))\n").encode()
            with self.subTest(top=top):
                with self.assertRaisesRegex(Refused, "sh and dash"):
                    survey.look("a.sh", data, "strict", frozenset())


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, encoding="utf-8") as handle:
            src = handle.read()
        for found in comments(src, "python"):
            body = found.body(src)
            if "SPDX" in body:
                continue
            with self.subTest(body=body):
                self.assertEqual(survey.words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
