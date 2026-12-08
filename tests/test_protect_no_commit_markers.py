# SPDX-License-Identifier: MIT
# marks that stop a bad push must stay as they are
import unittest

from tests import lexkit
from cave import edit, protect
from cave.lex import comments
from cave.model import Refused

TALK = "adds the two sums"
FORMS = {
    "python": "# {}",
    "javascript": "// {}",
    "typescript": "// {}",
    "shell": "# {}",
    "yaml": "# {}",
    "toml": "# {}",
    "powershell": "# {}",
    "lua": "-- {}",
    "sql": "-- {}",
    "css": "/* {} */",
    "html": "<!-- {} -->",
}
LINE_LANGS = tuple(lang for lang in FORMS if lang not in ("css", "html"))
# one note on more than one line
BLOCKS = {
    "javascript": ("/*", " * {}", " */"),
    "css": ("/*", " * {}", " */"),
    "sql": ("/*", " * {}", " */"),
    "lua": ("--[[", "{}", "]]"),
    "html": ("<!--", "{}", "-->"),
    "powershell": ("<#", "{}", "#>"),
}
# these count in all spots of a line
ANYWHERE = (
    "DO NOT SUBMIT",
    "DO NOT MERGE",
    "DO NOT COMMIT",
    "NOCOMMIT",
    "DONOTSUBMIT",
    "DONOTMERGE",
    "NOCOMMIT drop this",
    "drop this, NOCOMMIT",
    "this is a hack so DO NOT SUBMIT it",
    "temp key here (DO NOT COMMIT)",
    "wait for the fix. DO  NOT\tMERGE yet",
    "nocommit drop this",
    "drop this one, NoCommit",
    "drop this one, donotsubmit",
    "drop this one, DoNotMerge",
)
# these count just at the start of a line
AT_START = (
    "do not submit",
    "do not submit until fixed",
    "Do not merge before the fix lands",
    "do not commit this key",
    "Do Not Commit",
    "Do NOT submit yet",
    "- do not merge yet",
    "** do not commit yet",
)
PROSE = (
    "we do not merge the two lists",
    "you do not commit until the end",
    "please do not submit the form twice",
    "We Do Not Merge the two lists",
    "do not merged lists show up here",
    "do not sort the list we merge",
    "there is no commit to read yet",
    "the two lists DO NOT overlap",
)


class Case(lexkit.LexCase):
    def whys(self, lang, src):
        # blank lines first, so top of file rules stay out
        src = "\n\n\n" + src
        found = comments(src, lang)
        self.sound(src, found)
        return [protect.reason(c, found, src, lang) for c in found]


def run(lang, texts):
    return "".join(FORMS[lang].format(text) + "\n" for text in texts)


def block(lang, texts, end="\n"):
    head, row, tail = BLOCKS[lang]
    return end.join([head, *(row.format(text) for text in texts), tail]) + end


class MarkCase(Case):
    def test_marks_are_kept(self):
        for lang in FORMS:
            for text in ANYWHERE + AT_START:
                with self.subTest(lang=lang, text=text):
                    self.assertEqual(self.whys(lang, run(lang, (text,))), [protect.MARKER])

    def test_trailing_note(self):
        for lang, src in (
            ("python", "x = 1  # do not submit until fixed\n"),
            ("javascript", "let x = 1; // NOCOMMIT drop this\n"),
            ("sql", "SELECT 1; -- DO NOT MERGE\n"),
        ):
            with self.subTest(lang=lang):
                self.assertEqual(self.whys(lang, src), [protect.MARKER])

    def test_doc_notes(self):
        for lang, src in (
            ("javascript", "/** do not submit until fixed */\n"),
            ("javascript", "/// do not submit until fixed\n"),
            ("lua", "--- do not submit until fixed\n"),
        ):
            with self.subTest(src=src):
                self.assertEqual(self.whys(lang, src), [protect.MARKER])

    def test_late_line_of_a_block(self):
        for lang in BLOCKS:
            for text in ("do not merge yet", "so DO NOT MERGE it", "so nocommit it"):
                for end in ("\n", "\r\n"):
                    with self.subTest(lang=lang, text=text, end=end):
                        got = self.whys(lang, block(lang, (TALK, text), end))
                        self.assertEqual(got, [protect.MARKER])


class RunCase(Case):
    def test_whole_run_is_kept(self):
        for lang in LINE_LANGS:
            for mark in ("DO NOT SUBMIT", "do not submit until fixed", "NOCOMMIT drop this"):
                for texts in ((mark, TALK, TALK), (TALK, mark, TALK), (TALK, TALK, mark)):
                    with self.subTest(lang=lang, texts=texts):
                        self.assertEqual(self.whys(lang, run(lang, texts)), [protect.MARKER] * 3)

    def test_a_gap_ends_the_run(self):
        for lang in LINE_LANGS:
            with self.subTest(lang=lang):
                src = run(lang, (TALK,)) + "\n" + run(lang, ("NOCOMMIT",)) + "\n" + run(lang, (TALK,))
                self.assertEqual(self.whys(lang, src), [None, protect.MARKER, None])


class ProseCase(Case):
    def test_talk_is_free(self):
        for lang in FORMS:
            for text in PROSE:
                with self.subTest(lang=lang, text=text):
                    self.assertEqual(self.whys(lang, run(lang, (text,))), [None])

    def test_talk_in_a_block_is_free(self):
        for lang in BLOCKS:
            with self.subTest(lang=lang):
                self.assertEqual(self.whys(lang, block(lang, (TALK, PROSE[0]))), [None])


class EditCase(unittest.TestCase):
    def body(self, lang, text):
        src = FORMS[lang].format(text)
        return comments(src, lang)[0].body(src)

    def test_mark_is_not_changed(self):
        for lang in FORMS:
            for text in ("DO NOT SUBMIT", "do not submit until fixed", "NOCOMMIT drop this"):
                with self.subTest(lang=lang, text=text):
                    with self.assertRaisesRegex(Refused, "is protected: " + protect.MARKER):
                        edit.apply(run(lang, (text,)).encode(), lang, {0: self.body(lang, TALK)})

    def test_new_text_may_not_add_a_mark(self):
        for lang in FORMS:
            for text in ANYWHERE + AT_START:
                with self.subTest(lang=lang, text=text):
                    with self.assertRaisesRegex(Refused, "new body would add: " + protect.MARKER):
                        edit.apply(run(lang, (TALK,)).encode(), lang, {0: self.body(lang, text)})

    def test_new_late_line_may_not_add_a_mark(self):
        for lang in BLOCKS:
            with self.subTest(lang=lang):
                src = block(lang, (TALK, "ends here"))
                body = comments(src, lang)[0].body(src).replace("ends here", "do not commit")
                with self.assertRaisesRegex(Refused, "new body would add: " + protect.MARKER):
                    edit.apply(src.encode(), lang, {0: body})

    def test_plain_talk_may_go_in(self):
        for lang in FORMS:
            with self.subTest(lang=lang):
                data = run(lang, (TALK,)).encode()
                if lang == "shell" and not lexkit.bash_prints():
                    with self.assertRaises(Refused):
                        edit.apply(data, lang, {0: self.body(lang, PROSE[0])})
                    continue
                out = edit.apply(data, lang, {0: self.body(lang, PROSE[0])})
                self.assertEqual(out, run(lang, (PROSE[0],)).encode())


if __name__ == "__main__":
    unittest.main()
