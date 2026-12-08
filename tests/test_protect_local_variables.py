# SPDX-License-Identifier: MIT
# the set up block that `Emacs` reads must stay whole
import unittest

from tests import lexkit
from cave import edit, protect
from cave.lex import comments
from cave.model import Refused

START = "Local Variables:"
END = "End:"
# the last one has so much text that no code rule will catch it
SETS = ("mode: sh", "eval: turn on the long line mode")
TALK = "adds the two sums"
# one note per line; `css` has no line note, so one short block each
LINE_FORMS = {
    "shell": "# {}",
    "lua": "-- {}",
    "css": "/* {} */",
    "javascript": "// {}",
}
# one note on a lot of lines; `shell` has no such note
BLOCK_FORMS = {
    "lua": ("--[[", "{}", "]]"),
    "css": ("/*", " * {}", " */"),
    "javascript": ("/*", " * {}", " */"),
}


def run(lang, texts):
    return "".join(LINE_FORMS[lang].format(text) + "\n" for text in texts)


def block(lang, texts, end="\n"):
    head, row, tail = BLOCK_FORMS[lang]
    return end.join([head, *(row.format(text) for text in texts), tail]) + end


class Case(lexkit.LexCase):
    def whys(self, lang, src):
        # blank lines first, so top of file rules stay out
        src = "\n\n\n" + src
        found = comments(src, lang)
        self.sound(src, found)
        return [protect.reason(c, found, src, lang) for c in found]


class LineCase(Case):
    def test_whole_block_is_kept(self):
        for lang in LINE_FORMS:
            for setting in SETS:
                with self.subTest(lang=lang, setting=setting):
                    got = self.whys(lang, run(lang, (START, setting, END)))
                    self.assertEqual(len(got), 3)
                    self.assertNotIn(None, got)

    def test_the_marks_and_a_plain_set_up_line(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                got = self.whys(lang, run(lang, (START, SETS[1], END)))
                self.assertEqual(got, [protect.MARKER] * 3)

    def test_notes_before_and_after_are_free(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                got = self.whys(lang, run(lang, (TALK, START, SETS[1], END, TALK)))
                self.assertEqual(got, [None, *[protect.MARKER] * 3, None])

    def test_no_end_keeps_the_rest(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                got = self.whys(lang, run(lang, (TALK, START, SETS[1])) + "\n\n" + run(lang, (TALK,)))
                self.assertEqual(got, [None, *[protect.MARKER] * 3])

    def test_blank_note_in_the_block(self):
        got = self.whys("shell", "# Local Variables:\n#\n# End:\n# adds the two sums\n")
        self.assertEqual(got[0], protect.MARKER)
        self.assertIsNotNone(got[1])
        self.assertEqual(got[2:], [protect.MARKER, None])

    def test_more_signs_and_space(self):
        # a stuck `#` is kept for its own sake, so the plain lines tell if the marks were seen
        got = self.whys("shell", "##   Local Variables:  \n# " + SETS[1] + "\n##\tEnd:\n# " + TALK + "\n")
        self.assertEqual(got, [protect.DIRECTIVE, protect.MARKER, protect.DIRECTIVE, None])


class BlockCase(Case):
    def test_one_note_is_kept(self):
        for lang in BLOCK_FORMS:
            for setting in SETS:
                for end in ("\n", "\r\n"):
                    with self.subTest(lang=lang, setting=setting, end=end):
                        got = self.whys(lang, block(lang, (START, setting, END), end))
                        self.assertEqual(len(got), 1)
                        self.assertIsNotNone(got[0])

    def test_talk_above_the_start_line(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                got = self.whys(lang, block(lang, (TALK, START, SETS[1], END)))
                self.assertEqual(got, [protect.MARKER])

    def test_notes_before_and_after_are_free(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                note = run(lang, (TALK,))
                src = note + block(lang, (TALK, START, SETS[1], END)) + note
                self.assertEqual(self.whys(lang, src), [None, protect.MARKER, None])

    def test_no_end_keeps_the_rest(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                note = run(lang, (TALK,))
                src = note + block(lang, (TALK, START, SETS[1])) + "\n\n" + note
                self.assertEqual(self.whys(lang, src), [None, protect.MARKER, protect.MARKER])

    def test_start_and_end_in_two_notes(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                note = run(lang, (TALK,))
                src = block(lang, (TALK, START)) + note + block(lang, (TALK, END)) + note
                self.assertEqual(self.whys(lang, src), [*[protect.MARKER] * 3, None])

    def test_end_then_start_in_one_note(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                note = run(lang, (TALK,))
                src = block(lang, (START,)) + block(lang, (END, TALK, START)) + note
                self.assertEqual(self.whys(lang, src), [protect.MARKER] * 3)

    def test_other_blocks_read_each_line_too(self):
        note = run("javascript", (TALK,))
        src = block("javascript", (TALK, "BEGIN GENERATED")) + note + block("javascript", (TALK, "END GENERATED")) + note
        got = self.whys("javascript", src)
        self.assertNotIn(None, got[:3])
        self.assertIsNone(got[3])


class TalkCase(Case):
    def test_talk_is_free(self):
        for lang in LINE_FORMS:
            for text in (
                "local variables: keep them small",
                "local variables:",
                "Local Variables: keep them small",
                "the Local Variables:",
                "Local Variables",
            ):
                with self.subTest(lang=lang, text=text):
                    self.assertEqual(self.whys(lang, run(lang, (text, TALK))), [None, None])

    def test_talk_in_a_block_is_free(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                src = block(lang, (TALK, "local variables: keep them small")) + run(lang, (TALK,))
                self.assertEqual(self.whys(lang, src), [None, None])

    def test_lone_end_is_no_start(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                self.assertEqual(self.whys(lang, run(lang, (END, TALK)))[1], None)

    def test_end_in_talk_does_not_close(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                got = self.whys(lang, run(lang, (START, "End: of the list", TALK)))
                self.assertEqual(got, [protect.MARKER] * 3)


class EditCase(unittest.TestCase):
    def test_block_is_not_changed(self):
        for lang in LINE_FORMS:
            src = run(lang, (START, SETS[1], END)).encode()
            for i in range(3):
                with self.subTest(lang=lang, i=i):
                    with self.assertRaisesRegex(Refused, "is protected: " + protect.MARKER):
                        edit.apply(src, lang, {i: " new words "})

    def test_talk_can_not_turn_into_a_start(self):
        for lang in LINE_FORMS:
            with self.subTest(lang=lang):
                body = " " + START + (" " if lang == "css" else "")
                with self.assertRaisesRegex(Refused, "new body would add: " + protect.MARKER):
                    edit.apply(run(lang, (TALK,)).encode(), lang, {0: body})

    def test_talk_can_not_gain_a_start_on_a_late_line(self):
        for lang in BLOCK_FORMS:
            with self.subTest(lang=lang):
                src = block(lang, (TALK, TALK))
                found = comments(src, lang)
                body = found[0].body(src).replace(TALK, START).replace(START, TALK, 1)
                with self.assertRaisesRegex(Refused, "new body would add: " + protect.MARKER):
                    edit.apply(src.encode(), lang, {0: body})


if __name__ == "__main__":
    unittest.main()
