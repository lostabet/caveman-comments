# SPDX-License-Identifier: MIT
# build marks, hid `notebook` lines and block ends must stay as they are
import unittest

from tests import lexkit
from cave import edit, protect, words
from cave.lex import comments
from cave.model import Refused


class Case(lexkit.LexCase):
    def whys(self, lang, src):
        found = comments(src, lang)
        self.sound(src, found)
        return [protect.reason(c, found, src, lang) for c in found]

    def kept(self, lang, *notes):
        # blank lines first, so top of file rules stay out
        for note in notes:
            with self.subTest(lang=lang, note=note):
                got = self.whys(lang, "\n\n\n" + note + "\n")
                self.assertTrue(got)
                self.assertNotIn(None, got)

    def free(self, lang, *notes):
        for note in notes:
            with self.subTest(lang=lang, note=note):
                self.assertEqual(self.whys(lang, "\n\n\n" + note + "\n"), [None])


class MagicCase(Case):
    def test_marks(self):
        self.kept(
            "python",
            "# %matplotlib inline", "# %load_ext autoreload", "# %autoreload 2", "#%matplotlib inline",
            "# %pip install numpy", "# %%time", "# !pip install numpy", "# !!ls the data",
        )

    def test_after_code(self):
        self.kept("python", "x = 1  # %autoreload 2")

    def test_talk_is_free(self):
        self.free(
            "python",
            "# % of the rows that fail",
            "# load the ext before use",
            "# the rate is in % per year",
            "# stop ! then go",
        )


class BuildMarkCase(Case):
    MARKS = (
        "#ifdef H5",
        "#ifndef MP-WEIXIN",
        "#if DEBUG",
        "#endif",
        "#else",
        "#elif MP",
        "#ifdef APP-PLUS",
        "#ifdef H5 || MP-WEIXIN",
        "#define DEBUG",
        "#include the-head",
    )

    def test_line(self):
        for lang in ("javascript", "typescript"):
            self.kept(lang, *("// " + mark for mark in self.MARKS))
            self.kept(lang, "/// #if DEBUG", "/// #endif", "//#endif")

    def test_block(self):
        for lang in ("javascript", "typescript", "css"):
            self.kept(lang, *("/* " + mark + " */" for mark in self.MARKS))
            self.kept(lang, "/*\n * #ifdef APP-PLUS\n */")

    def test_html(self):
        self.kept("html", *("<!-- " + mark + " -->" for mark in self.MARKS))

    def test_pair_round_code(self):
        for lang, src in (
            ("javascript", "// #ifdef H5\nrun();\n// #endif\n"),
            ("css", "/* #ifndef MP-WEIXIN */\na { color: red; }\n/* #endif */\n"),
            ("html", "<!-- #ifdef H5 -->\n<p>hi</p>\n<!-- #endif -->\n"),
        ):
            with self.subTest(lang=lang):
                self.assertEqual(self.whys(lang, src), [protect.DIRECTIVE] * 2)

    def test_notes_in_the_block_are_free(self):
        src = "// #ifdef H5\nrun();\n\n// start the web view\nshow();\n// #endif\n"
        self.assertEqual(self.whys("javascript", src), [protect.DIRECTIVE, None, protect.DIRECTIVE])

    def test_talk_is_free(self):
        self.free("javascript", "// if the user is new", "// see the #if block above", "// else we wait")
        self.free("css", "/* end of the main sheet */")
        self.free("html", "<!-- include the nav here -->")


class CloserCase(Case):
    def test_html(self):
        self.kept(
            "html",
            "<!-- endbower -->", "<!--endbower-->", "<!-- endbuild -->", "<!-- endinject -->",
            "<!-- endinjector -->", "<!-- endwiredep -->", "<!-- /build -->", "<!-- /inject -->",
        )

    def test_pairs(self):
        src = (
            "<!-- bower:js -->\n<script src=a.js></script>\n<!-- endbower -->\n"
            "<!-- inject:css -->\n<!-- endinject -->\n"
        )
        got = self.whys("html", src)
        self.assertEqual(len(got), 4)
        self.assertNotIn(None, got)

    def test_talk_is_free(self):
        self.free(
            "html",
            "<!-- the end of the build -->",
            "<!-- ending the list here -->",
            "<!-- /build/out holds the files -->",
        )


class EditCase(unittest.TestCase):
    def test_marks_are_not_changed(self):
        for lang, src, body in (
            ("python", "# %matplotlib inline\n", " draw in line"),
            ("javascript", "// #endif\n", " the end"),
            ("css", "/* #ifdef APP-PLUS */\n", " app only "),
            ("html", "<!-- endbower -->\n", " the end "),
        ):
            with self.subTest(lang=lang, src=src):
                with self.assertRaisesRegex(Refused, "comment 0 is protected"):
                    edit.apply(src.encode(), lang, {0: body})

    def test_talk_can_not_turn_into_a_mark(self):
        for lang, src, body in (
            ("python", "# draw in line\n", " %matplotlib inline"),
            ("javascript", "// the end\n", " #endif"),
            ("html", "<!-- the end -->\n", " endbower "),
        ):
            with self.subTest(lang=lang, body=body):
                with self.assertRaises(Refused):
                    edit.apply(src.encode(), lang, {0: body})


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, encoding="utf-8") as handle:
            src = handle.read()
        for found in comments(src, "python"):
            body = found.body(src)
            if "SPDX" not in body:
                with self.subTest(body=body):
                    self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
