# SPDX-License-Identifier: MIT
# the word check does what the chart says, with the real word list
import io
import os
import tempfile
import tokenize
import unittest

from tests import lexkit  # noqa: F401  puts `cave` on the path
from cave import english, words
from cave.model import Refused

MODES = ("strict", "practical")


class WordCase(unittest.TestCase):
    def ok(self, body, modes=MODES, **more):
        for mode in modes:
            with self.subTest(body=body, mode=mode):
                self.assertEqual(words.check(body, mode, **more), [])

    def bad(self, body, want, modes=MODES, **more):
        for mode in modes:
            with self.subTest(body=body, mode=mode):
                self.assertEqual(words.check(body, mode, **more), want)


class TableCase(WordCase):
    def test_one_beat_passes(self):
        self.ok("the cat can read strengths")
        self.ok("")
        self.ok("  * -- !!! ...")

    def test_ways_to_say_it_differ(self):
        for word in ("fire", "our"):
            self.bad(word, [(word, words.DIFFER)], ["strict"])
            self.ok(word, ["practical"])

    def test_two_beats(self):
        self.bad("never remove", [("never", words.TWO), ("remove", words.TWO)])
        self.bad("every", [("every", words.TWO)])

    def test_unknown(self):
        self.bad("a blorptz", [("blorptz", words.UNKNOWN)])
        self.bad("caf\u00e9s zzyzxq", [("caf\u00e9s", words.UNKNOWN), ("zzyzxq", words.UNKNOWN)])

    def test_no_vowel(self):
        self.bad("shh", [("shh", words.SILENT)])

    def test_terms_help_practical_alone(self):
        self.bad("Python", [("Python", words.TWO)], ["strict"])
        self.ok("Python parser", ["practical"])
        self.bad("blorptz", [("blorptz", words.UNKNOWN)], ["strict"], terms={"blorptz"})
        self.ok("Blorptz", ["practical"], terms={"blorptz"})
        self.ok("blorptz", ["practical"], terms={"BLORPTZ"})

    def test_term_must_match_whole(self):
        self.bad("blorptzs", [("blorptzs", words.UNKNOWN)], terms={"blorptz"})

    def test_hyphen_parts(self):
        self.ok("cat-like")
        self.bad("cat-never", [("never", words.TWO)])
        self.bad("one\u2014never", [("never", words.TWO)])

    def test_short_forms_as_written(self):
        self.ok("don't can't it's we'll they've")
        self.ok("don\u2019t")
        self.bad("doesn't", [("doesn't", words.TWO)])
        self.ok("'tis the dogs' bone")

    def test_quote_marks(self):
        self.ok("'cat' \"dog\" (the cat) *bold* [now]")
        self.bad("'never'", [("never", words.TWO)])
        self.bad("\u2018never\u2019", [("never", words.TWO)])

    def test_case_does_not_count(self):
        self.ok("The Cat")
        self.bad("Never", [("Never", words.TWO)])

    def test_order_and_repeats(self):
        self.bad("never a never", [("never", words.TWO)] * 2)

    def test_lines(self):
        self.bad("\r\n * cat\r\n * never\r\n", [("never", words.TWO)])


class CodeCase(WordCase):
    def test_skipped(self):
        for body in (
            "`never remove` this",
            "``never ` remove``",
            "snake_case __init__ MAX_VALUE",
            "camelCase PascalCase HTTPServer",
            "os.path words.py e.g. example.com",
            ".gitignore (.caveman-terms) *.pyc",
            "f() print(value) update(never, remove) outer(inner(value))",
            "values[index] self.update()",
            "/usr/local ./never ../remove ~/never src/never/ a/b/c",
            "C:\\never\\remove \\n",
            "https://example.com/never?remove=1 www.example.com",
            "<https://example.com/never>",
            "someone@example.com",
            "42 3.14 0xff 1st 10ms v2 sha256 100%",
            "--never --dry-run $HOME ${never} @param %s",
            "std::vector node->never value=never value==never",
        ):
            self.ok(body)

    def test_text_near_code_is_read(self):
        self.bad("`x`-never", [("never", words.TWO)])
        self.bad("never `x`", [("never", words.TWO)])
        self.bad("a lone ` never", [("never", words.TWO)])
        self.bad("`one\nnever\ntwo`", [("never", words.TWO)])
        self.bad("see https://a.example never", [("never", words.TWO)])
        self.bad("the end...never", [("never", words.TWO)])
        self.bad("cat (never) cat.", [("never", words.TWO)])
        self.bad("3-never", [("never", words.TWO)])

    def test_plain_talk_is_not_code(self):
        self.bad("input/output", [("input", words.TWO), ("output", words.TWO)])
        self.ok("and/or I/O")
        self.ok("word(s) box(es)")
        self.bad("value(s)", [("value", words.TWO)])
        self.bad("cat(never say that)", [("never", words.TWO)])

    def test_long_bad_call_is_fast(self):
        self.ok("f(" + "a," * 5000)

    def test_long_dotted_run_is_fast(self):
        self.ok("a." * 50000)


class NameCase(WordCase):
    def test_file_names_in_practical(self):
        names = frozenset({"never", "remove"})
        self.ok("never remove", ["practical"], identifiers=names)
        self.bad("never", [("never", words.TWO)], ["strict"], identifiers=names)
        self.ok("`never`", identifiers=names)

    def test_case_must_match(self):
        self.bad("Never", [("Never", words.TWO)], identifiers={"never"})

    def test_name_with_dash(self):
        self.ok("never-remove", ["practical"], identifiers={"never-remove"})


class CapsCase(WordCase):
    def test_acronyms(self):
        self.ok("the API and URLs, an API's ID", ["practical"])
        self.ok("QZXV QZXVs", ["practical"])
        self.bad("API", [("API", words.TWO)], ["strict"])
        self.bad("QZXV", [("QZXV", words.UNKNOWN)], ["strict"])

    def test_long_caps_are_words(self):
        self.bad("ALWAYS run", [("ALWAYS", words.TWO)])

    def test_all_caps_note_is_not_acronyms(self):
        self.bad("DO NOT EVER", [("EVER", words.TWO)])
        self.ok("DO NOT RUN")
        self.ok("CPU AND GPU", ["practical"])


class TermFileCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.root = hold.name
        self.path = os.path.join(self.root, words.TERMS_FILE)

    def put(self, data):
        with open(self.path, "wb") as handle:
            handle.write(data)

    def test_none(self):
        self.assertEqual(words.load_terms(self.root), frozenset())

    def test_read(self):
        self.put(b"\xef\xbb\xbfBlorptz\r\n\r\n# note\r\nzorp # why\r\ntwo words\r\na-b\r\n")
        terms = words.load_terms(self.root)
        self.assertEqual(terms, {"blorptz", "zorp"})
        self.assertEqual(words.check("blorptz zorp", "practical", terms=terms), [])

    def test_refuse_bad_bytes(self):
        self.put(b"\xff\xfe\x00")
        with self.assertRaises(Refused):
            words.load_terms(self.root)

    def test_refuse_huge(self):
        self.put(b"a\n" * 40000)
        with self.assertRaises(Refused):
            words.load_terms(self.root)

    def test_refuse_folder(self):
        os.mkdir(self.path)
        with self.assertRaises(Refused):
            words.load_terms(self.root)

    def test_refuse_link(self):
        real = os.path.join(self.root, "real")
        with open(real, "w", encoding="utf-8") as handle:
            handle.write("zorp\n")
        os.symlink(real, self.path)
        with self.assertRaises(Refused):
            words.load_terms(self.root)


class DataCase(unittest.TestCase):
    def test_list_reads_all_ways(self):
        self.assertEqual(english.sounds("fire"), {1, 2})
        self.assertEqual(english.sounds("read"), {1})
        # this line in the list ends in a note
        self.assertEqual(english.sounds("aalborg"), {2})
        self.assertIsNone(english.sounds("fire(2)"))
        self.assertIsNone(english.sounds("danish,"))

    def test_terms_are_clean(self):
        with open(english.TERMS_PATH, encoding="utf-8") as handle:
            lines = [line.strip() for line in handle]
        listed = [line for line in lines if line and not line.startswith("#")]
        self.assertEqual(len(listed), len(set(listed)), "same term twice")
        for term in listed:
            with self.subTest(term=term):
                self.assertEqual(english.parse_terms(term), {term})
                # a term that all modes pass needs no place here
                self.assertNotEqual(english.sounds(term), {1})

    def test_bad_mode(self):
        with self.assertRaises(ValueError):
            words.check("cat", "loose")


class OwnNotesCase(unittest.TestCase):
    # the notes we write must pass the strict check
    def test_term_list_notes(self):
        with open(english.TERMS_PATH, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("#") and "SPDX" not in line:
                    with self.subTest(line=line):
                        self.assertEqual(words.check(line[1:], "strict"), [])

    def test_own_notes(self):
        for path in (words.__file__, english.__file__, __file__):
            with open(path, "rb") as handle:
                data = handle.read()
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                if token.type != tokenize.COMMENT or "SPDX" in token.string:
                    continue
                if "noqa" in token.string:
                    continue
                with self.subTest(path=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(token.string[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
