# SPDX-License-Identifier: MIT
# the `python` lex mod: real notes at true spots, or a clear no
import glob
import io
import os
import sys
import tokenize
import unittest
import warnings
from unittest import mock

from tests import lexkit
from cave import words
from cave.lex import comments, python


class PyCase(lexkit.LexCase):
    def py(self, src, want):
        self.check("python", src, want)

    def no(self, src):
        self.refuse("python", src)


class FindCase(PyCase):
    def test_none(self):
        for src in ("", "\n", "x = 1\n", "   ", "\ufeff"):
            with self.subTest(src=src):
                self.py(src, [])

    def test_whole_line_and_tail(self):
        self.py("# one\nx = 1  # two\n    \n# three", ["# one", "# two", "# three"])

    def test_parts(self):
        src = "x = 1  #  hi there  \n"
        (found,) = comments(src, "python")
        self.assertEqual(found.kind, "line")
        self.assertEqual((found.start, found.end), (7, len(src) - 1))
        self.assertEqual(found.body(src), "  hi there  ")

    def test_marks_in_a_row(self):
        src = "#!/usr/bin/env python\n## a # b\n#\n"
        self.py(src, ["#!/usr/bin/env python", "## a # b", "#"])
        self.assertEqual([c.body(src) for c in comments(src, "python")],
                         ["!/usr/bin/env python", "# a # b", ""])

    def test_blocks_and_brackets(self):
        src = "def f(a,  # a\n      b):  # b\n    # c\n    return [\n        a,  # d\n# e\n    ]\n# f\n"
        self.py(src, ["# a", "# b", "# c", "# d", "# e", "# f"])

    def test_stub_file(self):
        self.py("def f(x: int) -> str: ...  # hi\n", ["# hi"])


class StringCase(PyCase):
    def test_doc_text_is_not_a_note(self):
        src = (
            '"""# mod doc\n# more"""\n'
            "class A:\n    '''# class doc'''\n"
            '    def f(self):\n        """\n        # fn doc\n        """  # real\n'
        )
        self.py(src, ["# real"])

    def test_strings(self):
        for lit in ("'# a'", '"# a"', "r'\\# a'", "b'# a'", "rb'''\n# a\n'''", "u'# a'",
                    "'it\\'s # a'", "'a' '# b'", "'a\\\n# b'", "f'# {x} # a'", "f'{x:#x}'",
                    "f'{x!r:>{y}} # a'", "F'{{# a}}'", 'f"""\n# {x}\n# a\n"""', "f'{\"#\"}'"):
            with self.subTest(lit=lit):
                self.py(f"s = {lit}  # real\n", ["# real"])

    @unittest.skipIf(sys.version_info < (3, 12), "needs new f-strings")
    def test_note_in_an_f_string_is_left_be(self):
        self.py('s = f"""{\n    x  # in\n}"""  # out\n', ["# out"])
        self.py('s = f"{x["#"]}"  # out\n', ["# out"])

    @unittest.skipIf(sys.version_info >= (3, 12), "old f-strings only")
    def test_new_f_string_on_old_is_a_no(self):
        self.no('s = f"{x["#"]}"\n')
        self.no('s = f"""{\n    x  # in\n}"""\n')


class PlaceCase(PyCase):
    def spots(self, src, want):
        self.py(src, want)
        at = 0
        for found, raw in zip(comments(src, "python"), want):
            at = src.index(raw, at)
            self.assertEqual((found.start, found.body_start, found.end), (at, at + 1, at + len(raw)))
            at += len(raw)

    def test_crlf(self):
        self.spots("# a\r\nx = 1  # b\r\n\r\ny = '''\r\n# no\r\n'''  # c\r\n# d", ["# a", "# b", "# c", "# d"])

    def test_mixed_line_ends(self):
        self.spots("# a\r\n# b\n# c\r\nx = 1  # d\n", ["# a", "# b", "# c", "# d"])

    def test_bom(self):
        # same notes with the mark cut off, or left on and one spot on
        src = "# a\r\nx = 1  # b\n"
        self.spots(src, ["# a", "# b"])
        self.spots("\ufeff" + src, ["# a", "# b"])
        bare = [c.start for c in comments(src, "python")]
        self.assertEqual([c.start for c in comments("\ufeff" + src, "python")], [n + 1 for n in bare])

    def test_tabs(self):
        self.spots("if x:\n\ty = 1\t# a\n\t# b\n\tz\t=\t2\t#\tc\t\n", ["# a", "# b", "#\tc\t"])

    def test_non_ascii(self):
        self.spots("é = 'ü😀'  # ñ 😀\nπ = 1; 名 = '#'  # 名\n", ["# ñ 😀", "# 名"])
        self.spots('x = """\néé😀""" + "ß"  # a\n', ["# a"])
        self.spots("x = f'é{y}😀'  # a\n", ["# a"])
        self.spots('x = f"""é\n😀{y}ß""" # a\n', ["# a"])

    def test_odd_breaks_stay_in_the_note(self):
        # to `python` these do not end a line
        for mark in ("\u2028", "\u2029", "\x85", "\x0b", "\x0c", "\x1c"):
            with self.subTest(mark=repr(mark)):
                self.spots(f"# a{mark}b\nx = '{mark}'  # c\n", [f"# a{mark}b", "# c"])

    def test_form_feed(self):
        self.spots("\x0c# a\nx = 1\n\x0c\ndef f():\n    pass\x0c# b\n\x0c    # c\n", ["# a", "# b", "# c"])

    def test_line_joins(self):
        self.spots("x = 1 + \\\n    2  # a\n", ["# a"])
        self.spots("x = 1 + \\\r\n    2  # a\r\n", ["# a"])
        # a back slash at the end of a note joins no lines
        self.spots("# a \\\nx = 1  # b \\\n", ["# a \\", "# b \\"])


class NoCase(PyCase):
    def test_broken(self):
        for src in (
            "x = 'abc # not a note\n", 'x = "abc # no', 'x = """\n# no\n', "x = (  # a\n",
            "x = 1 \\", "x = 1 \\\n", "x = $ # a\n", "x = ? # a\n", "x = 'a\\\nb # no\n",
            "if x:\n        a\n    b  # c\n", "if x:\n\ta\n        b  # c\n",
            "  x = 1\n", "x = )\n", "print 'old'  # a\n", "x = f'{' # a\n",
        ):
            with self.subTest(src=src):
                self.no(src)

    def test_lone_return(self):
        for src in ("# a\rx = 1\n", "x = '\r'\n", "# a\r", "x = 1\r\r\n"):
            with self.subTest(src=src):
                self.no(src)

    def test_odd_bytes(self):
        self.no("x = 1  # a\0\n")
        self.no("# \udcff\n")
        self.no("\ufeff\ufeffx = 1\n")

    def test_charset(self):
        # in `utf-7` the text `+AAo-` is a line end, so code can hide
        self.no("# coding: utf-7\n# a +AAo- import os\n")
        self.no("#!/bin/python\n# -*- coding: rot13 -*-\n")
        self.no("# coding: no-such-thing\n")
        self.no("# coding: latin-1\n# é\n")
        for head in ("# coding: utf-8", "# -*- coding: UTF8 -*-", "# coding=ascii", "# coding: latin-1",
                     "# vim: set fileencoding=cp1252 :"):
            with self.subTest(head=head):
                self.py(head + "\nx = 1\n", [head])
        # past line two it is just talk
        self.py("\n\n# coding: utf-7\n", ["# coding: utf-7"])

    def test_deep_nest(self):
        self.no("x = " + "(" * 5000 + ")" * 5000 + "\n")

    def test_lib_errors_turn_to_lex_error(self):
        for error in (tokenize.TokenError("x", (1, 0)), SyntaxError("x"), IndentationError("x"),
                      ValueError("x"), SystemError("x"), RecursionError("x")):
            with self.subTest(error=type(error).__name__):
                with mock.patch.object(tokenize, "generate_tokens", side_effect=error):
                    self.no("x = 1  # a\n")

    def fake(self, src, col, string, kind=tokenize.COMMENT):
        tok = tokenize.TokenInfo(kind, string, (1, col), (1, col + len(string)), src)
        with mock.patch.object(tokenize, "generate_tokens", return_value=iter([tok])):
            self.no(src)

    def test_wrong_finds_are_caught(self):
        # if `tokenize` should lie, we must not take its word
        self.fake("x = '# a'\n", 5, "# a'")
        self.fake("x = 1  # a\n", 6, "# a")
        self.fake("x = 1  # a\n", 0, "x = 1  # a")
        self.fake("x = 1\n", 4, "1", tokenize.ERRORTOKEN)

    def test_warns_stay_quiet(self):
        with warnings.catch_warnings(record=True) as seen:
            warnings.simplefilter("always")
            self.py("x = '\\d'  # a\n", ["# a"])
        self.assertEqual(seen, [])
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            self.py("x = '\\d'  # a\n", ["# a"])


class WideCase(PyCase):
    def test_junk(self):
        self.fuzz("python", ["#", "'", '"', "\\", "\n", "\r\n", "\r", " ", "\t", "\x0c", "{", "}", "(", ")",
                             "f", "r", "x", "=", ":", "é", "\ufeff", '"""', "'''", "if x:\n", "    "])

    def test_our_own_files(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        paths = glob.glob(os.path.join(root, "skill", "**", "*.py"), recursive=True)
        paths += glob.glob(os.path.join(root, "tests", "*.py"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=os.path.basename(path)):
                with open(path, "rb") as handle:
                    data = handle.read()
                src = data.decode("utf-8")
                want = [t.string for t in tokenize.tokenize(io.BytesIO(data).readline)
                        if t.type == tokenize.COMMENT]
                self.py(src, [w.rstrip("\r") for w in want])

    def test_own_notes(self):
        for path in (python.__file__, __file__):
            with open(path, encoding="utf-8") as handle:
                src = handle.read()
            for found in comments(src, "python"):
                body = found.body(src)
                if "SPDX" in body or "noqa" in body:
                    continue
                with self.subTest(path=os.path.basename(path), body=body):
                    self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
