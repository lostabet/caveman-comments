# SPDX-License-Identifier: MIT
# throw lots of made up code at the tools. the seeds are fixed, so each run is the same.
# each made file knows where its own notes sit, so we do not have to ask `lex` for that.
import ast
import os
import random
import tempfile
import unittest
import warnings

from tests import lexkit  # puts `cave` on the path
from cave import edit, protect, repo, store, survey
from cave.lex import MODULE, comments
from cave.model import LexError, Refused

WORDS = ("red", "tan", "dog", "cat", "rock", "tree", "moon", "fish", "bird", "big", "warm", "cold", "hill", "lake")
BOM = "﻿"
# all the marks that can flip which way text reads
BIDI = "؜‎‏‪‫‬‭‮⁦⁧⁨⁩"


class Tongue:
    def __init__(self, ext, line, block, code, indent=True):
        self.ext, self.line, self.block, self.code, self.indent = ext, line, block, code, indent


# bits of code full of fake note marks. `§` gets a count, so names do not clash
_SCRIPT = (
    'const a§ = "// no /* no */";',
    "const b§ = '/*';",
    "const c§ = `// ${1 + 2} /*`;",
    "const d§ = /\\/\\/[/*]/g;",
    "const e§ = 6 / 2 / 1;",
    'function f§() {\n  return "*/";\n}',
    "const g§ = `\n// no\n`;",
)
_C = ("/*", "*/")
TONGUES = {
    "javascript": Tongue(".js", "//", _C, _SCRIPT),
    "typescript": Tongue(".ts", "//", _C, _SCRIPT + (
        'const h§: Array<string> = ["<!--"];',
        'interface I§ {\n  a: "//";\n}',
    )),
    "css": Tongue(".css", None, _C, (
        '.a§::before { content: "/* no */"; }',
        ".b§ { background: url(http://x.test/*y*/.png); }",
        ".c§ {\n  margin: 0;\n}",
    )),
    "python": Tongue(".py", "#", None, (
        'a§ = "# no"',
        "b§ = '''\n# no\n'''",
        'c§ = f"{1}#"',
        'def f§():\n    """# no"""\n    return "\\"#"',
        "d§ = (1,\n      2)",
    )),
    "shell": Tongue(".sh", "#", None, (
        'a§="# no"',
        "b§='#'",
        "echo ${#a}",
        "c§=x#y",
        "d§=$((16#ff))",
        "e§=\"$(echo '#')\"",
        "cat <<EOF\n# no\nEOF",
        "case $a in x) echo '#';; esac",
    )),
    # a deep note past a `|` block is part of the block, so keep notes at the left edge
    "yaml": Tongue(".yaml", "#", None, (
        'a§: "# no"',
        "b§: 'x # no'",
        "c§: x#y",
        "d§: |\n  # no\n  more",
        'e§: [1, "#"]',
        "f§: {g: '#'}",
        'h§:\n  - "#"\n  - x#y',
    ), indent=False),
    "toml": Tongue(".toml", "#", None, (
        'a§ = "# no"',
        "b§ = '#'",
        'c§ = """\n# no\n"""',
        "[t§]",
        'd§ = [1, "#"]',
    )),
    "powershell": Tongue(".ps1", "#", ("<#", "#>"), (
        '$a§ = "# no"',
        "$b§ = '<# no #>'",
        '$c§ = @"\n# no\n"@',
        "Write-Output a#b",
        '$d§ = @(1, "#")',
        'function F§ { "<#" }',
    )),
    "lua": Tongue(".lua", "--", ("--[[", "]]"), (
        'local a§ = "-- no"',
        "local b§ = [[\n-- no\n]]",
        "local c§ = [==[ ]] -- no ]==]",
        "local d§ = 5 - -2",
        "local e§ = '\\'--'",
    )),
    "sql": Tongue(".sql", "--", _C, (
        "SELECT '-- no' AS a§;",
        'SELECT "/* no */" FROM t§;',
        "SELECT $$ -- no $$;",
        "SELECT 4 - 2;",
        "INSERT INTO t§ VALUES ('it''s # x');",
    )),
    "html": Tongue(".html", None, ("<!--", "-->"), (
        '<p title="<!-- no -->">text</p>',
        '<script>var a = "x -->";</script>',
        "<style>/* <!-- no */</style>",
        "<textarea><!-- no --></textarea>",
        "<div>a &lt;!-- b</div>",
        '<svg><path d="<!--"/></svg>',
    )),
}


def say(rng, words=WORDS):
    return " ".join(rng.choice(words) for _ in range(rng.randrange(1, 4)))


class Note:
    def __init__(self, head, lines, ends, tail, kind):
        self.head, self.lines, self.ends, self.tail, self.kind = head, lines, ends, tail, kind

    def body(self, lines=None):
        lines = self.lines if lines is None else lines
        return lines[0] + "".join(end + line for end, line in zip(self.ends, lines[1:]))

    def fresh(self, rng, words=WORDS):
        # new text with the same count of line ends
        if self.kind == "line":
            return [" " + say(rng, words)]
        lines = [" " + say(rng, words) for _ in self.lines]
        lines[-1] += " "
        return lines


class Sample:
    # one made up file: plain text and notes in turn

    def __init__(self, rng, lang, words=WORDS, nl=None, bom=None):
        self.lang = lang
        self.tongue = TONGUES[lang]
        self.rng, self.words = rng, words
        self.nl = rng.choice(("\n", "\r\n", None)) if nl is None else nl  # `None` means mix the two
        self.parts = [BOM] if (rng.random() < 0.15 if bom is None else bom) else []
        self.notes = []
        for n in range(rng.randrange(2, 8)):
            for _ in range(rng.choice((0, 1, 1, 2, 3))):
                self._own_line()
            code = rng.choice(self.tongue.code).replace("§", str(n)).split("\n")
            end = self._end()
            # the end word of a `heredoc` must have the same line end as its start
            ends = [end if "<<EOF" in code[0] else self._end() for _ in code[1:]]
            self.parts.append(code[0] + "".join(e + line for e, line in zip(ends, code[1:])))
            if len(code) == 1 and rng.random() < 0.4:
                self.parts.append("  ")
                self._note()
            self.parts.append(end)
        if not self.notes:
            self._own_line()

    def _end(self):
        return self.nl or self.rng.choice(("\n", "\r\n"))

    def _note(self):
        rng, tongue = self.rng, self.tongue
        if tongue.line and (not tongue.block or rng.random() < 0.6):
            note = Note(tongue.line, [" " + say(rng, self.words)], [], "", "line")
        else:
            lines = [" " + say(rng, self.words) for _ in range(rng.choice((1, 1, 2, 3)))]
            lines[-1] += " "
            ends = [self._end() for _ in lines[1:]]
            note = Note(tongue.block[0], lines, ends, tongue.block[1], "block")
        self.parts.append(note)
        self.notes.append(note)

    def _own_line(self):
        if self.tongue.indent:
            self.parts.append(" " * self.rng.choice((0, 0, 2, 4)))
        self._note()
        self.parts.append(self._end())

    def build(self, swaps=None):
        # the text, and where each note must be: `(start, end, body_start, body_end, kind)`
        swaps = swaps or {}
        out, spots = [], []
        size = count = 0
        for part in self.parts:
            if isinstance(part, Note):
                body = part.body(swaps.get(count))
                text = part.head + body + part.tail
                at = size + len(part.head)
                spots.append((size, size + len(text), at, at + len(body), part.kind))
                count += 1
            else:
                text = part
            out.append(text)
            size += len(text)
        return "".join(out), spots

    def data(self, swaps=None):
        return self.build(swaps)[0].encode("utf-8")

    def edits(self, rng, words=WORDS):
        # pick some notes and give each new text: (what to ask for, what must come out)
        picks = rng.sample(range(len(self.notes)), rng.randrange(1, len(self.notes) + 1))
        swaps = {i: self.notes[i].fresh(rng, words) for i in picks}
        return {i: "\n".join(lines) for i, lines in swaps.items()}, swaps


def spot(c):
    return (c.start, c.end, c.body_start, c.body_end, c.kind)


def bare(src, found):
    # the text with each note cut out
    parts, done = [], 0
    for c in found:
        parts.append(src[done:c.start])
        done = c.end
    parts.append(src[done:])
    return parts


def tree(data):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.dump(ast.parse(data))


def closed(lang, data):
    # shell gets a no with a BOM, or when `bash` can not print the old file
    return lang == "shell" and (data.startswith(BOM.encode("utf-8")) or not lexkit.bash_prints(data))


def no_shell(lang):
    # true where no shell file at all can be changed
    return lang == "shell" and not lexkit.bash_prints()


class Property(lexkit.LexCase):
    def only_text_changed(self, lang, data, out, picked):
        # no byte may move but the ones in the text of a picked note
        src, new = data.decode("utf-8"), out.decode("utf-8")
        before, after = comments(src, lang), comments(new, lang)
        self.assertEqual(len(after), len(before))
        self.assertEqual(bare(new, after), bare(src, before))
        for i, (a, b) in enumerate(zip(before, after)):
            self.assertEqual(b.kind, a.kind)
            self.assertEqual(new[b.start:b.body_start], src[a.start:a.body_start])
            self.assertEqual(new[b.body_end:b.end], src[a.body_end:a.end])
            if i not in picked:
                self.assertEqual(b.raw(new), a.raw(src))
        self.assertEqual(new.count("\n"), src.count("\n"))
        self.assertEqual(new.count("\r"), src.count("\r"))
        if lang == "python":
            self.assertEqual(tree(out), tree(data))


class ApplyCase(Property):
    def test_every_tongue_is_here(self):
        self.assertEqual(set(TONGUES), set(MODULE))

    def test_lexer_finds_just_the_planted_notes(self):
        for lang in TONGUES:
            for seed in range(150):
                with self.subTest(lang=lang, seed=seed):
                    src, spots = Sample(random.Random(f"lex {lang} {seed}"), lang).build()
                    self.assertEqual([spot(c) for c in comments(src, lang)], spots, repr(src))

    def test_apply_changes_just_note_text(self):
        for lang in TONGUES:
            for seed in range(40):
                with self.subTest(lang=lang, seed=seed):
                    rng = random.Random(f"apply {lang} {seed}")
                    sample = Sample(rng, lang)
                    edits, swaps = sample.edits(rng)
                    data = sample.data()
                    if closed(lang, data):
                        with self.assertRaises(Refused):
                            edit.apply(data, lang, edits)
                        continue
                    out = edit.apply(data, lang, edits)
                    self.assertEqual(out, sample.data(swaps), repr(data))
                    self.only_text_changed(lang, data, out, edits)

    def test_same_text_is_a_no_op(self):
        for lang in TONGUES:
            for seed in range(10):
                with self.subTest(lang=lang, seed=seed):
                    sample = Sample(random.Random(f"same {lang} {seed}"), lang)
                    data = sample.data()
                    edits = {i: note.body() for i, note in enumerate(sample.notes)}
                    self.assertEqual(edit.apply(data, lang, edits), data)
                    self.assertEqual(edit.apply(data, lang, {}), data)


# bits that try to break out of a note, or to slip a thing past tools and eyes
HOSTILE = (
    "*/", "/*", "-->", "--!>", "<!--", "]]", "[[", "]=]", "#>", "<#", "//", "#", "--", "?>", "</script>",
    "\n", "\r", "\r\n", " ", " ", "\x00", "\x0b", "\x1b", "\x85", BOM, "\ud800", *BIDI,
    "'", '"', "`", "\\", "${x}", "$(x)", "!", "*", "-", "[", "{{",
    " red", " dog", " big rock", " noqa", " TODO:", " @param", " http://a.test", " coding: utf-7",
    " eslint-disable", " x = 1", " type: ignore", " SPDX-License-Identifier: MIT",
)
# for each tongue, text that must not get in
BREAKOUT = {
    "javascript": ("*/ evil(); /*", "/* red", "red // dog"),
    "typescript": ("*/ evil(); /*", "/* red", "red // dog"),
    "css": ("*/ a { } /*", "/* red"),
    "sql": ("*/ DROP TABLE t; /*", "/* red"),
    "lua": ("]] evil() --[[", "[[ red"),
    "powershell": ("#> evil <#", "<# red"),
    "html": ("--> <script>evil()</script> <!--", "<!-- red", "red --!> dog"),
}
BREAKS = ("\n", "\r", "\r\n", " ", " ", "\x0b", "\x0c", "\x1c", "\x85")


class HostileCase(Property):
    def test_wild_new_text(self):
        for lang in TONGUES:
            rng = random.Random(f"hostile {lang}")
            said_yes = 0
            for turn in range(250):
                sample = Sample(rng, lang)
                data = sample.data()
                i = rng.randrange(len(sample.notes))
                lines = sample.notes[i].fresh(rng)
                # a few wild bits at some spot in good text
                for _ in range(rng.choice((1, 1, 2, 3))):
                    row = rng.randrange(len(lines))
                    at = rng.randrange(1, len(lines[row]) + 1)
                    lines[row] = lines[row][:at] + rng.choice(HOSTILE) + lines[row][at:]
                body = "\n".join(lines)
                with self.subTest(lang=lang, turn=turn, body=body):
                    try:
                        out = edit.apply(data, lang, {i: body})
                    except Refused:
                        continue
                    said_yes += 1
                    self.only_text_changed(lang, data, out, {i})
                    text = out.decode("utf-8")
                    self.assertFalse(set(text.replace(BOM, "")) & set(BIDI + "\x00\x0b\x1b\x85  "))
                    self.assertEqual(text.count(BOM), data.decode("utf-8").count(BOM))
            if no_shell(lang):
                self.assertEqual(said_yes, 0, lang)
            else:
                self.assertGreater(said_yes, 0, lang)  # else the checks past the call did not run

    def test_text_may_not_break_out(self):
        for lang, tricks in BREAKOUT.items():
            sample = Sample(random.Random(f"out {lang}"), lang, nl="\n")
            data = sample.data()
            for i, note in enumerate(sample.notes):
                for trick in tricks:
                    # keep the line count right, so the mark is the thing at fault
                    body = "\n".join([" " + trick] + [" red"] * len(note.ends))
                    with self.subTest(lang=lang, i=i, trick=trick), self.assertRaises(Refused):
                        edit.apply(data, lang, {i: body})

    def test_line_count_is_held(self):
        for lang in TONGUES:
            for seed in range(5):
                sample = Sample(random.Random(f"rows {lang} {seed}"), lang)
                data = sample.data()
                for i, note in enumerate(sample.notes):
                    more = "\n".join([" red"] * (len(note.ends) + 2))
                    asks = [more] + [" red" + mark + "evil()" + "\n" * len(note.ends) for mark in BREAKS]
                    if note.ends:
                        asks.append(" red")
                    for body in asks:
                        with self.subTest(lang=lang, seed=seed, i=i, body=body), self.assertRaises(Refused):
                            edit.apply(data, lang, {i: body})

    def test_one_bad_edit_stops_all(self):
        for lang in TONGUES:
            sample = Sample(random.Random(f"all {lang}"), lang)
            count = len(sample.notes)
            for bad in ({count: " red"}, {-1: " red"}, {True: " red"}, {"0": " red"}):
                with self.subTest(lang=lang, bad=bad), self.assertRaises(Refused):
                    edit.apply(sample.data(), lang, bad)
            for body in (None, 7, b" red", " red‮"):
                edits = {i: " tan" for i, note in enumerate(sample.notes) if not note.ends}
                edits[count - 1] = body
                with self.subTest(lang=lang, body=body), self.assertRaises(Refused):
                    edit.apply(sample.data(), lang, edits)


# code that no one can be sure of: each must raise, and take the whole file with it
MALFORMED = {
    "javascript": ('a = "x', "a = `x", "a = `x ${1", "/* x", "a = /x", "f(", "a = }", "<!-- x"),
    "typescript": ('a = "x', "a = `x", "a = `x ${1", "/* x", "a = /x", "f(", "a = }", "<!-- x"),
    "css": ("/* x", 'a { b: "x', "a { b: url(x y) }"),
    "python": ('x = "abc', "x = '''abc", "def f(:", "x = (1,", "  x = 1\n y = 2", "a = 1\rb = 2"),
    "shell": ("a='x", 'a="x', "cat <<E\nx\n", "a=$(", "a=${b", "a=`x"),
    "yaml": ('a: "x', "a: 'x", "a: [1", "a: {b"),
    "toml": ('a = "x', "a = 'x", "a = '''x", 'a = """x'),
    "powershell": ("'x", '"x', "<# x", '@"\nx', "f ("),
    "lua": ("a = 'x", 'a = "x', "a = [[x", "--[[x", "a = 1 /* x */"),
    "sql": ("SELECT 'x", 'SELECT "x', "/* x", "SELECT $$ x", "#x", "/* a /* b */ c */"),
    "html": ("<!-- x", "<p", '<p a="x>', "<script>x", "<textarea>x", "<!--> x", "<?php x ?>"),
}
# marks that tend to throw `lex` code off
MARKS = (
    '"', "'", "`", "/*", "*/", "//", "#", "--", "[[", "]]", "[==[", "<!--", "-->", "<#", "#>", "\\", "\n",
    "\r", "\r\n", "(", ")", "{", "}", "[", "]", "$", "${", "$(", "|", "<<E\n", "<script>", "</script>",
    "<svg>", '"""', "'''", '@"\n', "$$", "/", "=", ":", "- ", "<", ">", "\t", " ", "\x00", " ", *BIDI,
)


def harm(rng, src):
    # break the code a bit
    for _ in range(rng.randrange(1, 4)):
        at = rng.randrange(len(src) + 1)
        pick = rng.randrange(4)
        if pick == 0:
            src = src[:at] + rng.choice(MARKS) + src[at:]
        elif pick == 1:
            src = src[:at] + src[at + rng.randrange(1, 5):]
        elif pick == 2:
            src = src[:at]
        else:
            src = src[:at] + src[rng.randrange(len(src) + 1):]
    return src


class MalformedCase(Property):
    def no(self, lang, data):
        with self.assertRaises(Refused):
            edit.apply(data, lang, {0: " tan"})
        with self.assertRaises(Refused):
            edit.apply(data, lang, {})
        with self.assertRaises(Refused):
            survey.look("a" + TONGUES[lang].ext, data, "practical")

    def test_broken_code(self):
        self.assertEqual(set(MALFORMED), set(MODULE))
        for lang, cases in MALFORMED.items():
            # a good note up top must not save the file
            head = Sample(random.Random(f"head {lang}"), lang, nl="\n", bom=False).build()[0]
            for case in cases:
                with self.subTest(lang=lang, case=case):
                    self.refuse(lang, head + case)
                    self.no(lang, (head + case).encode("utf-8"))

    def test_cut_in_a_block_note(self):
        for lang, tongue in TONGUES.items():
            if not tongue.block:
                continue
            cut = 0
            for seed in range(60):
                src, spots = Sample(random.Random(f"cut {lang} {seed}"), lang).build()
                for start, end, body_start, _, kind in spots:
                    if kind != "block":
                        continue
                    for stop in range(body_start, end):
                        with self.subTest(lang=lang, seed=seed, stop=stop):
                            self.refuse(lang, src[:stop])
                            cut += 1
            self.assertGreater(cut, 100, lang)

    def test_bad_bytes(self):
        for lang in TONGUES:
            good = Sample(random.Random(f"bytes {lang}"), lang, nl="\n", bom=False).data()
            wide = good.decode("utf-8").encode("utf-16")
            for data in (
                good + b"\x00", b"\x00" + good, good + b"\xff", b"\xfe" + good, good + b"\xc0\xaf",
                good + b"\xed\xa0\x80", good + b"\xe2\x80", wide,
            ):
                with self.subTest(lang=lang, data=data[-8:]):
                    self.no(lang, data)

    def test_harmed_code(self):
        # junk in: a `LexError`, or a sound list and swaps that touch just note text
        for lang, tongue in TONGUES.items():
            rng = random.Random(f"harm {lang}")
            read = changed = 0
            for turn in range(400):
                src = harm(rng, Sample(rng, lang).build()[0])
                with self.subTest(lang=lang, turn=turn, src=src):
                    try:
                        found = comments(src, lang)
                    except LexError:
                        continue
                    read += 1
                    self.sound(src, found)
                    for c in found:
                        raw = c.raw(src)
                        if c.kind == "line":
                            self.assertTrue(raw.startswith(tongue.line), raw)
                        else:
                            self.assertTrue(raw.startswith(tongue.block[0][:2]), raw)
                            self.assertTrue(raw.endswith(tongue.block[1][-1]), raw)
                    if not found:
                        continue
                    i = rng.randrange(len(found))
                    data = src.encode("utf-8")
                    try:
                        out = edit.apply(data, lang, {i: " tan moon "})
                    except Refused:
                        continue
                    changed += 1
                    # `only_text_changed` counts line ends, and the text may not add or drop one
                    self.only_text_changed(lang, data, out, {i})
            self.assertGreater(read, 20, lang)
            if no_shell(lang):
                self.assertEqual(changed, 0, lang)
            else:
                self.assertGreater(changed, 0, lang)


class BidiCase(Property):
    def test_new_text(self):
        for lang in TONGUES:
            sample = Sample(random.Random(f"bidi new {lang}"), lang)
            data = sample.data()
            for i, note in enumerate(sample.notes):
                for mark in BIDI:
                    lines = [" red"] * len(note.lines)
                    lines[-1] = " red " + mark + "dog "
                    with self.subTest(lang=lang, i=i, mark=ascii(mark)):
                        with self.assertRaisesRegex(Refused, "U\\+{:04X}".format(ord(mark))):
                            edit.apply(data, lang, {i: "\n".join(lines)})

    def test_old_note(self):
        for lang, tongue in TONGUES.items():
            head, tail = (tongue.line, "") if tongue.line else tongue.block
            for mark in BIDI:
                with self.subTest(lang=lang, mark=ascii(mark)):
                    src = "{} red {}dog {}\n".format(head, mark, tail)
                    found = comments(src, lang)
                    self.assertEqual(len(found), 1)
                    self.assertEqual(protect.reason(found[0], found, src, lang), protect.ODD)
                    data = src.encode("utf-8")
                    with self.assertRaisesRegex(Refused, "protected"):
                        edit.apply(data, lang, {0: " tan "})
                    self.assertEqual(survey.look("a" + tongue.ext, data, "practical").notes, ())


class StoreFuzz(Property):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)

    def new_root(self, name):
        root = os.path.join(self.top, name)
        os.mkdir(root)
        return root

    def put(self, root, name, data):
        with open(os.path.join(root, name), "wb") as handle:
            handle.write(data)

    def get(self, root, name):
        with open(os.path.join(root, name), "rb") as handle:
            return handle.read()

    def keep(self, root, name, data, edits):
        # `preserve`, which may say no: then not one thing may change
        kept = store.records(root)
        try:
            store.preserve(root, name, edits)
        except Refused:
            self.assertEqual(self.get(root, name), data)
            self.assertEqual(store.records(root), kept)
            return False
        return True

    def test_round_trip(self):
        for lang, tongue in TONGUES.items():
            done = 0
            for seed in range(12):
                with self.subTest(lang=lang, seed=seed):
                    rng = random.Random(f"trip {lang} {seed}")
                    # few words make twin notes, which are the hard case
                    words = ("red", "tan") if seed % 2 else WORDS
                    sample = Sample(rng, lang, words)
                    root, name = self.new_root(f"{lang}{seed}"), "a" + tongue.ext
                    data = sample.data()
                    self.put(root, name, data)
                    edits, swaps = sample.edits(rng, words)
                    if not self.keep(root, name, data, edits):
                        continue
                    self.assertEqual(self.get(root, name), sample.data(swaps), repr(data))
                    # change it once more: the way back still leads to the first text
                    second, more = sample.edits(rng, words)
                    swaps.update(more)
                    if self.keep(root, name, self.get(root, name), second):
                        self.assertEqual(self.get(root, name), sample.data(swaps), repr(data))
                    out = store.restore(root)
                    self.assertEqual(out.conflicts, (), repr(data))
                    self.assertEqual(self.get(root, name), data)
                    self.assertEqual([r for r in store.records(root) if r["status"] == store.ACTIVE], [])
                    done += 1
            if no_shell(lang):
                self.assertEqual(done, 0, lang)
            else:
                self.assertGreaterEqual(done, 10, lang)

    def test_put_back_past_hand_changes(self):
        # once a hand has been at the file, `restore` may balk, but may not touch code
        put_back = balked = 0
        for lang, tongue in TONGUES.items():
            for seed in range(12):
                with self.subTest(lang=lang, seed=seed):
                    rng = random.Random(f"hand {lang} {seed}")
                    words = ("red", "tan") if seed % 2 else WORDS
                    sample = Sample(rng, lang, words, nl="\n", bom=False)
                    root, name = self.new_root(f"{lang}{seed}"), "a" + tongue.ext
                    data = sample.data()
                    self.put(root, name, data)
                    if not self.keep(root, name, data, sample.edits(rng, words)[0]):
                        continue
                    lines = self.get(root, name).decode("utf-8").split("\n")
                    for _ in range(rng.randrange(1, 3)):
                        at = rng.randrange(len(lines))
                        pick = rng.randrange(3)
                        if pick == 0:
                            del lines[at]
                        elif pick == 1:
                            lines.insert(at, lines[rng.randrange(len(lines))])
                        else:
                            lines.insert(at, "")
                        if not lines:
                            lines = [""]
                    mine = "\n".join(lines).encode("utf-8")
                    self.put(root, name, mine)
                    try:
                        out = store.restore(root)
                    except Refused:
                        self.assertEqual(self.get(root, name), mine)
                        continue
                    now = self.get(root, name)
                    if out.conflicts:
                        balked += 1
                        self.assertEqual(out.restored, ())
                        self.assertEqual(now, mine)
                    elif now != mine:
                        put_back += 1
                        found = comments(mine.decode("utf-8"), lang)
                        after = comments(now.decode("utf-8"), lang)
                        picked = {i for i, (a, b) in enumerate(zip(found, after))
                                  if a.raw(mine.decode("utf-8")) != b.raw(now.decode("utf-8"))}
                        self.only_text_changed(lang, mine, now, picked)
                        # each note put back is one the file had at the start
                        first = {c.raw(data.decode("utf-8")) for c in comments(data.decode("utf-8"), lang)}
                        for i in picked:
                            self.assertIn(after[i].raw(now.decode("utf-8")), first)
        self.assertGreater(put_back, 0)
        self.assertGreater(balked, 0)

    def test_bidi_makes_no_slip(self):
        for lang, tongue in TONGUES.items():
            with self.subTest(lang=lang):
                sample = Sample(random.Random(f"slip {lang}"), lang)
                root, name = self.new_root(lang), "a" + tongue.ext
                self.put(root, name, sample.data())
                body = "\n".join([" red ‮dog "] * len(sample.notes[0].lines))
                with self.assertRaises(Refused):
                    store.preserve(root, name, {0: body})
                self.assertEqual(self.get(root, name), sample.data())
                self.assertEqual(os.listdir(root), [name])

    def forge(self, root, **change):
        # a slip with a good sum, as one who can write to the box could make
        self.put(root, "a.py", b"# first note\nx = 1\n")
        store.preserve(root, "a.py", {0: " red dog"})
        with store._box(root) as box:
            kept = box.load()
            kept[0].update(change)
            box.save(kept)

    def test_forged_old_text(self):
        for n, old in enumerate((
            "# red ‮dog", "# red\nimport os", "# red dog", "# red\x00", "x = 2", "# noqa",
            "# coding: utf-7", "#!/bin/sh",
        )):
            with self.subTest(old=ascii(old)):
                root = self.new_root(str(n))
                self.forge(root, original=old)
                data = self.get(root, "a.py")
                out = store.restore(root)
                self.assertTrue(out.conflicts)
                self.assertEqual(out.restored, ())
                self.assertEqual(self.get(root, "a.py"), data)

    def test_forged_path(self):
        outside = os.path.join(self.top, "a.py")
        self.put(self.top, "a.py", b"# red dog\nx = 1\n")
        for n, name in enumerate(("../a.py", outside, "node_modules/a.py", ".git/a.py", "\ud800.py")):
            with self.subTest(name=ascii(name)):
                root = self.new_root(str(n))
                self.forge(root, file=name)
                # made past the `forge` call: a bare `.git` would stop `preserve`
                for folder in ("node_modules", ".git"):
                    os.mkdir(os.path.join(root, folder))
                    self.put(root, folder + "/a.py", b"# red dog\nx = 1\n")
                try:
                    self.assertEqual(store.restore(root).restored, ())
                except Refused:
                    pass
                self.assertEqual(self.get(self.top, "a.py"), b"# red dog\nx = 1\n")
                for folder in ("node_modules", ".git"):
                    self.assertEqual(self.get(root, folder + "/a.py"), b"# red dog\nx = 1\n")


GOOD = b"# red dog\nx = 1\n"
NEW = b"# tan cat\nx = 1\n"
# names to glue to paths, good and bad
NAMES = (
    "..", ".", "", "a.py", "src", "b.py", "node_modules", "Node_Modules", "BUILD", "Vendor", ".git",
    ".caveman", "outside", "secret.py", "out_dir", "out_file.py", "in_dir", "hard.py", "big.py", "gen.py",
    "raw.py", "pipe.py", "no_such.py", "a.py\x00", "\ud800.py", "n" * 300,
)


@unittest.skipUnless(hasattr(os, "symlink") and hasattr(os, "link"), "no links here")
class BoundaryCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        self.put("outside/secret.py", GOOD)
        self.put("outside/shared.py", GOOD)
        for name in ("a.py", "src/b.py", "node_modules/a.py", "BUILD/a.py", "Vendor/a.py", ".caveman/a.py"):
            self.put("root/" + name, GOOD)
        self.put("root/big.py", GOOD + b"#" * repo.LIMIT)
        self.put("root/gen.py", b"# @generated\n" + GOOD)
        self.put("root/raw.py", GOOD + b"\xff")
        os.symlink(os.path.join(self.top, "outside"), os.path.join(self.root, "out_dir"))
        os.symlink(os.path.join(self.top, "outside", "secret.py"), os.path.join(self.root, "out_file.py"))
        os.symlink("src", os.path.join(self.root, "in_dir"))
        os.link(os.path.join(self.top, "outside", "shared.py"), os.path.join(self.root, "hard.py"))
        if hasattr(os, "mkfifo"):
            os.mkfifo(os.path.join(self.root, "pipe.py"))

    def put(self, name, data):
        path = os.path.join(self.top, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)

    def snapshot(self):
        out = {}
        for folder, folders, names in os.walk(self.top):
            for name in folders + names:
                path = os.path.join(folder, name)
                if os.path.islink(path):
                    out[path] = os.readlink(path)
                elif os.path.isfile(path):
                    with open(path, "rb") as handle:
                        out[path] = handle.read()
                else:
                    out[path] = None
        return out

    def paths(self):
        rng = random.Random("paths")
        yield from NAMES
        yield from ("a.py", "./src/b.py", "src//b.py", os.path.join(self.root, "a.py"))
        starts = ("", "", "", self.root + "/", self.top + "/", self.top + "/outside/", "/")
        for _ in range(3000):
            parts = [rng.choice(NAMES) for _ in range(rng.choice((1, 2, 2, 3, 4)))]
            yield rng.choice(starts) + "/".join(parts)

    def test_no_path_gets_out(self):
        start = self.snapshot()
        allowed = {os.path.join(self.root, "a.py"), os.path.join(self.root, "src", "b.py")}
        read = 0
        for path in self.paths():
            with self.subTest(path=ascii(path)):
                full = os.path.join(self.root, path)
                try:
                    data = repo.read(self.root, path)
                except Refused:
                    with self.assertRaises(Refused):
                        repo.write(self.root, path, GOOD, NEW)
                    continue
                # no `..` got through, so it is safe to clean up the name with `normpath`
                real = os.path.normpath(full)
                self.assertIn(real, allowed)
                self.assertNotIn("..", path.split("/"))
                self.assertEqual(data, GOOD)
                repo.write(self.root, path, GOOD, NEW)
                self.assertEqual(repo.read(self.root, path), NEW)
                repo.write(self.root, path, NEW, GOOD)
                read += 1
        self.assertGreater(read, 3)
        self.assertEqual(self.snapshot(), start)

    def test_store_stays_in(self):
        start = self.snapshot()
        for name in (
            "../outside/secret.py", os.path.join(self.top, "outside", "secret.py"), "out_dir/secret.py",
            "out_file.py", "in_dir/b.py", "hard.py", "node_modules/a.py", "BUILD/a.py", "big.py", "gen.py",
            "raw.py", "pipe.py", "\ud800.py",
        ):
            with self.subTest(name=ascii(name)):
                for act in (store.preserve, store.preview):
                    with self.assertRaises(Refused):
                        act(self.root, name, {0: " tan cat"})
        self.assertEqual(self.snapshot(), start)


if __name__ == "__main__":
    unittest.main()
