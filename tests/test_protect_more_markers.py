# SPDX-License-Identifier: MIT
# more marks that tools read must stay, and talk near them may change
import unittest

from tests import lexkit
from cave import edit, protect
from cave.lex import comments
from cave.model import Refused

# these count in all spots of a note
CODE_MARKS = ("nopep8", "noreorder")
# these count just when an `HTML` note holds the word and no more
HTML_MARKS = ("truncate", "nextpage", "toc", "tocstop")
# each way to write a note, by `lang`
FORMS = {
    "python": ("# {}",),
    "shell": ("# {}",),
    "yaml": ("# {}",),
    "toml": ("# {}",),
    "powershell": ("# {}", "<# {} #>"),
    "javascript": ("// {}", "/* {} */", "/** {} */"),
    "typescript": ("// {}", "/* {} */"),
    "css": ("/* {} */",),
    "lua": ("-- {}", "--[[ {} ]]"),
    "sql": ("-- {}", "/* {} */"),
    "html": ("<!-- {} -->", "<!--{}-->"),
}
# space and line breaks that may sit round a mark in `HTML`
HTML_WRAPS = (
    "<!--{}-->",
    "<!-- {} -->",
    "<!--   {}\t-->",
    "<!--\n{}\n-->",
    "<!--\n\n  {}\n\n-->",
    "<!--\r\n\t{}\r\n-->",
)


class Case(lexkit.LexCase):
    def why(self, lang, note):
        # blank lines first, so top of file rules stay out
        src = "\n\n\n" + note + "\n"
        self.check(lang, src, [note])
        found = comments(src, lang)
        return protect.reason(found[0], found, src, lang)

    def kept(self, lang, note):
        with self.subTest(lang=lang, note=note):
            self.assertEqual(self.why(lang, note), protect.DIRECTIVE)

    def free(self, lang, note):
        with self.subTest(lang=lang, note=note):
            self.assertIsNone(self.why(lang, note))


class CodeMarkCase(Case):
    def test_each_form(self):
        for lang, forms in FORMS.items():
            for form in forms:
                for mark in CODE_MARKS:
                    self.kept(lang, form.format(mark))

    def test_space_and_case(self):
        for mark in CODE_MARKS:
            self.kept("python", "#" + mark)
            self.kept("python", "#   " + mark + "   ")
            self.kept("shell", "#\t" + mark)
            self.kept("python", "# " + mark.upper())

    def test_in_the_midst_of_talk(self):
        self.kept("python", "# nopep8: E501")
        self.kept("python", "# long line, nopep8")
        self.kept("javascript", "// keep this order, noreorder please")
        self.kept("css", "/* noreorder for these rules */")

    def test_on_one_line_of_a_block(self):
        self.kept("javascript", "/*\n * noreorder\n */")
        self.kept("css", "/*\r\n  the next rules\r\n  noreorder\r\n*/")
        self.kept("lua", "--[[\nnopep8\n]]")

    def test_next_line_stays_free(self):
        src = "x = 1  # nopep8\n# adds the two sums\n"
        found = comments(src, "python")
        got = [protect.reason(c, found, src, "python") for c in found]
        self.assertEqual(got, [protect.DIRECTIVE, None])

    def test_talk_is_free(self):
        for lang, forms in FORMS.items():
            for form in forms:
                for text in ("there is no need to sort", "we do not reorder the rows", "no pep in this one"):
                    self.free(lang, form.format(text))


class HtmlMarkCase(Case):
    def test_marks_with_space_and_breaks(self):
        for mark in HTML_MARKS:
            for wrap in HTML_WRAPS:
                self.kept("html", wrap.format(mark))

    def test_all_caps(self):
        for mark in HTML_MARKS:
            self.kept("html", "<!-- " + mark.upper() + " -->")

    def test_talk_is_free(self):
        for text in (
            "truncate the long names",
            "we truncate",
            "see the nextpage link",
            "the next page has the rest",
            "the toc is at the top",
            "the tocstop mark ends the list",
            "toc and tocstop wrap the list",
            "toc stop",
        ):
            self.free("html", "<!-- " + text + " -->")

    def test_talk_on_two_lines_is_free(self):
        self.free("html", "<!--\nlong names\ntruncate\n-->")
        self.free("html", "<!--\ntoc\ngoes here\n-->")

    def test_words_are_free_in_code(self):
        # these words are marks in `HTML` and no place else
        for lang, forms in FORMS.items():
            if lang == "html":
                continue
            for form in forms:
                for mark in HTML_MARKS:
                    self.free(lang, form.format(mark))


class EditCase(unittest.TestCase):
    def refused(self, lang, src, body, why):
        with self.subTest(lang=lang, src=src, body=body):
            with self.assertRaisesRegex(Refused, why + ": " + protect.DIRECTIVE):
                edit.apply(src.encode(), lang, {0: body})

    def test_code_marks_are_not_changed(self):
        for mark in CODE_MARKS:
            for lang, src in (
                ("python", "x = 1  # {}\n"),
                ("shell", "# {}\n"),
                ("javascript", "// {}\n"),
                ("css", "/* {} */\n"),
                ("sql", "-- {}\n"),
            ):
                self.refused(lang, src.format(mark), " keep this line", "comment 0 is protected")

    def test_html_marks_are_not_changed(self):
        for mark in HTML_MARKS:
            self.refused("html", "<p>a</p>\n<!-- " + mark + " -->\n", " the rest is below ", "comment 0 is protected")
            self.refused("html", "<!--\r\n" + mark + "\r\n-->\r\n", "\r\nthe rest\r\n", "comment 0 is protected")

    def test_talk_can_not_turn_into_a_code_mark(self):
        for mark in CODE_MARKS:
            for lang, src, body in (
                ("python", "# keep this line\n", " " + mark),
                ("python", "# keep this line\n", " keep this line, " + mark),
                ("javascript", "// keep this line\n", " " + mark),
                ("css", "/* keep this line */\n", " " + mark + " "),
            ):
                self.refused(lang, src, body, "new body would add")

    def test_talk_can_not_turn_into_an_html_mark(self):
        for mark in HTML_MARKS:
            self.refused("html", "<!-- the rest is below -->\n", " " + mark + " ", "new body would add")
            self.refused("html", "<!--\nthe rest\n-->\n", "\n  " + mark + "\n", "new body would add")

    def test_talk_with_the_words_is_still_changed(self):
        self.assertEqual(
            edit.apply(b"<!-- the toc is at the top -->\n", "html", {0: " truncate the long names "}),
            b"<!-- truncate the long names -->\n",
        )
        self.assertEqual(
            edit.apply(b"# we do not reorder the rows\n", "python", {0: " rows stay put"}),
            b"# rows stay put\n",
        )


if __name__ == "__main__":
    unittest.main()
