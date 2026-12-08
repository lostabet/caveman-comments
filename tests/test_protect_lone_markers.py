# SPDX-License-Identifier: MIT
# short marks that tools read must stay, and talk with the same words may change
import unittest

from tests import lexkit
from cave import edit, protect
from cave.lex import comments
from cave.model import Refused

HTML_MARKS = (
    "<!-- more -->",
    "<!--more-->",
    "<!--sse-->",
    "<!--/sse-->",
    "<!-- endinject -->",
)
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


class Case(lexkit.LexCase):
    def whys(self, lang, note):
        # blank lines first, so top of file rules stay out
        src = "\n\n\n" + note + "\n"
        self.check(lang, src, [note])
        found = comments(src, lang)
        return protect.reason(found[0], found, src, lang)

    def kept(self, lang, note):
        with self.subTest(lang=lang, note=note):
            self.assertEqual(self.whys(lang, note), protect.DIRECTIVE)

    def free(self, lang, note):
        with self.subTest(lang=lang, note=note):
            self.assertIsNone(self.whys(lang, note))


class MarkCase(Case):
    def test_html_marks(self):
        for note in HTML_MARKS:
            self.kept("html", note)

    def test_html_mark_on_its_own_line(self):
        self.kept("html", "<!--\n  more\n-->")
        self.kept("html", "<!--\r\n  endinject\r\n-->")

    def test_vale_switch(self):
        for lang, forms in FORMS.items():
            for form in forms:
                for text in ("vale off", "vale on"):
                    self.kept(lang, form.format(text))

    def test_vale_switch_as_one_line_of_a_block(self):
        self.kept("html", "<!--\nvale off\n-->")
        self.kept("javascript", "/*\n * the next part is a list\n * vale off\n */")
        self.kept("lua", "--[[\nvale on\n]]")

    def test_only_the_mark_is_kept(self):
        src = "# vale off\n# adds the two sums\n# vale on\n"
        found = comments(src, "python")
        got = [protect.reason(c, found, src, "python") for c in found]
        self.assertEqual(got, [protect.DIRECTIVE, None, protect.DIRECTIVE])


class TalkCase(Case):
    def test_html_talk_is_free(self):
        for text in (
            "show more items below",
            "more rows come next",
            "one more",
            "the end of the inject step",
            "turn the pump off",
            "the vale off to the west",
            "turn vale off for this part",
            "vale of tears",
            "we use vale on our docs",
        ):
            self.free("html", "<!-- " + text + " -->")
        self.free("html", "<!--\nshow\nmore\n-->")

    def test_talk_is_free_in_code(self):
        for lang, forms in FORMS.items():
            for form in forms:
                for text in ("turn the pump off", "show more items below", "turn vale off for this part"):
                    self.free(lang, form.format(text))

    def test_html_words_are_free_in_code(self):
        # these words are marks in `HTML` and no place else
        for lang in ("python", "javascript", "css", "sql"):
            for text in ("more", "sse", "endinject"):
                self.free(lang, FORMS[lang][0].format(text))


class EditCase(unittest.TestCase):
    def refused(self, lang, src, body):
        with self.subTest(lang=lang, src=src):
            with self.assertRaisesRegex(Refused, "comment 0 is protected: " + protect.DIRECTIVE):
                edit.apply(src.encode(), lang, {0: body})

    def test_html_marks_are_not_changed(self):
        for note in HTML_MARKS + ("<!-- vale off -->", "<!-- vale on -->"):
            self.refused("html", "<p>a</p>\n" + note + "\n", " the rest is below ")

    def test_vale_switch_is_not_changed(self):
        self.refused("python", "# vale off\n", " stop the check")
        self.refused("javascript", "// vale on\n", " start the check")
        self.refused("css", "/* vale off */\n", " stop the check ")

    def test_talk_can_not_turn_into_a_mark(self):
        for lang, src, body in (
            ("html", "<!-- the rest is below -->\n", " more "),
            ("html", "<!-- the list ends here -->\n", " endinject "),
            ("python", "# stop the check\n", " vale off"),
        ):
            with self.subTest(lang=lang, body=body):
                with self.assertRaisesRegex(Refused, "new body would add: " + protect.DIRECTIVE):
                    edit.apply(src.encode(), lang, {0: body})

    def test_talk_is_still_changed(self):
        self.assertEqual(
            edit.apply(b"<!-- show more items below -->\n", "html", {0: " more stuff down here "}),
            b"<!-- more stuff down here -->\n",
        )
        self.assertEqual(
            edit.apply(b"# turn the pump off\n", "python", {0: " stop the pump"}),
            b"# stop the pump\n",
        )


if __name__ == "__main__":
    unittest.main()
