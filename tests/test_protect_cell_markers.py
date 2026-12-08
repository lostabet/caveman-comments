# SPDX-License-Identifier: MIT
# a cell mark splits a file in parts for some tools, so it must stay
import contextlib
import io
import json
import os
import tempfile
import unittest

from tests import lexkit
import caveman
from cave import edit, protect, survey
from cave.lex import comments
from cave.model import Refused


def whys(src):
    found = comments(src, "python")
    return [protect.reason(c, found, src, "python") for c in found]


class MarkCase(lexkit.LexCase):
    def kept(self, note):
        with self.subTest(note=note):
            src = "x = 1\n\n\n" + note + "\ny = 2\n"
            self.check("python", src, [note])
            self.assertEqual(whys(src), [protect.DIRECTIVE])

    def test_named_marks(self):
        self.kept("# %% Load data")
        self.kept("#  %%% Sub step")

    def test_more_shapes(self):
        for note in (
            "# %%",
            "#%% Load data",
            "#\t%% Load data",
            "## %% Load data",
            "# %%Load data",
            "# %%%% Deep step",
            "# %% Load the data, then clean it",
        ):
            self.kept(note)

    def test_indented_marks(self):
        for src in (
            "def f():\n    # %% Load data\n    return 1\n",
            "class A:\n\tdef f(self):\n\t\t# %% Load data\n\t\tpass\n",
            "if x:\r\n    # %%% Sub step\r\n    pass\r\n",
        ):
            with self.subTest(src=src):
                self.assertEqual(whys(src), [protect.DIRECTIVE])

    def test_mark_after_code(self):
        self.assertEqual(whys("x = 1  # %% Load data\n"), [protect.DIRECTIVE])

    def test_top_of_file(self):
        self.assertEqual(whys("# %% Load data\n"), [protect.DIRECTIVE])
        self.assertEqual(whys(chr(0xFEFF) + "# %% Load data\n"), [protect.DIRECTIVE])

    def test_near_notes_stay_free(self):
        src = "# read the rows first\n# %% Load data\n# then drop the bad ones\nx = 1\n"
        self.assertEqual(whys(src), [None, protect.DIRECTIVE, None])
        src = "# %% Load data\n# read the rows\n\n# %% Clean data\n# drop the bad rows\n"
        self.assertEqual(whys(src), [protect.DIRECTIVE, None, protect.DIRECTIVE, None])

    def test_signs_later_in_the_line_are_free(self):
        for text in (
            "the %% sign gives one percent",
            "use %s for the name",
            "write %% to get a lone sign",
            "split cells with %% marks",
            "a 100%% sure thing",
        ):
            with self.subTest(text=text):
                self.assertEqual(whys("# " + text + "\n"), [None])


class EditCase(unittest.TestCase):
    def test_mark_is_not_changed(self):
        for src, body in (
            (b"# %% Load data\n", " Load data"),
            (b"# %% Load data\n", " %% Read data"),
            (b"#  %%% Sub step\n", "  Sub step"),
            (b"def f():\n    # %% Load data\n    pass\n", " load the data"),
        ):
            with self.subTest(src=src, body=body):
                with self.assertRaisesRegex(Refused, "comment 0 is protected: " + protect.DIRECTIVE):
                    edit.apply(src, "python", {0: body})

    def test_talk_can_not_turn_into_a_mark(self):
        with self.assertRaisesRegex(Refused, "new body would add: " + protect.DIRECTIVE):
            edit.apply(b"# load the data\n", "python", {0: " %% load the data"})

    def test_talk_next_to_a_mark_is_changed(self):
        self.assertEqual(
            edit.apply(b"# %% Load data\n# read all of the rows\n", "python", {1: " read each row"}),
            b"# %% Load data\n# read each row\n",
        )


class ScanCase(unittest.TestCase):
    SRC = (
        b"# %% Load data\n"
        b"# read the rows\n"
        b"rows = []\n"
        b"\n"
        b"#  %%% Sub step\n"
        b"# use %s for the name\n"
    )
    FREE = [(1, " read the rows"), (3, " use %s for the name")]

    def test_look(self):
        seen = survey.look("a.py", self.SRC, "practical")
        self.assertEqual([(note.index, note.body) for note in seen.notes], self.FREE)

    def test_scan_verb(self):
        with tempfile.TemporaryDirectory() as folder:
            root = os.path.realpath(folder)
            with open(os.path.join(root, "a.py"), "wb") as handle:
                handle.write(self.SRC)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = caveman.main(["--root", root, "scan", os.path.join(root, "a.py")])
        self.assertEqual(code, 0, err.getvalue())
        got = json.loads(out.getvalue())["files"][0]["comments"]
        self.assertEqual([(note["index"], note["body"]) for note in got], self.FREE)


if __name__ == "__main__":
    unittest.main()
