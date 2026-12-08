# SPDX-License-Identifier: MIT
# two roots in one chat: each find is told with the mode of its own root.
# each call here is built from the shapes in `docs/HOSTS.md`, not caught from a live host
import io
import json
import os
import shlex
import subprocess
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
from cave import hooks, words
from tests.test_hooks import BAD, HookCase

WARN = "Caveman Comments: new or changed comments break the `{}` word rules."
HOLD = (
    "Caveman Comments: `enforcement` is `strict`. These new or changed comments break the "
    "`{}` word rules and need a rewrite before the work is done."
)
TAIL = "Words are one syllable; code names go in backticks. Each comment is reported once."
FIND = "- {}:1: `calculate` (two or more syllables)"


class TwoRoots(HookCase):
    def setUp(self):
        super().setUp()
        # the first root has no gap in its name, the next one has two
        self.other = os.path.join(self.top, "my other root")
        os.mkdir(self.other)

    def rules_for(self, root, **keys):
        with open(os.path.join(root, ".caveman.json"), "w") as handle:
            json.dump(keys, handle)

    def both(self, enforcement="warn"):
        self.rules_for(self.root, mode="strict", enforcement=enforcement)
        self.rules_for(self.other, mode="practical", enforcement=enforcement)

    def bad_file(self, root, name="a.py", text=BAD):
        path = os.path.join(root, name)
        with open(path, "w", newline="") as handle:
            handle.write(text)
        return path

    def block(self, head, *paths):
        return [head, *(FIND.format(path) for path in paths)]

    def whole(self, *blocks):
        return "\n".join([line for part in blocks for line in part] + [TAIL])

    def mixed(self, head):
        return self.whole(
            self.block(head.format("strict"), os.path.join(self.root, "a.py")),
            self.block(head.format("practical"), os.path.join(self.other, "a.py")),
        )


class AntigravityCase(TwoRoots):
    def send(self, event, **more):
        payload = {"conversationId": "c1", "cwd": self.root, "workspacePaths": [self.root, self.other]}
        return self.call("antigravity", event, dict(payload, **more))

    def made(self, root, name="a.py", text=BAD):
        path = self.bad_file(root, name, text)
        args = {"Path": path, "Content": text, "Overwrite": False}
        self.assertEqual(self.send("post-tool", toolCall={"name": "write_file", "args": args}, error=""), {})

    def next_step(self):
        out = self.send("pre-invocation")
        return out["injectSteps"][0]["userMessage"] if out else ""

    def test_warn_names_each_mode(self):
        self.both()
        self.made(self.root)
        self.made(self.other)
        self.assertEqual(self.next_step(), self.mixed(WARN))
        self.assertEqual(self.next_step(), "")

    def test_strict_block_names_each_mode(self):
        self.both("strict")
        self.made(self.root)
        self.made(self.other)
        self.assertEqual(self.next_step(), self.mixed(WARN))
        self.assertEqual(self.send("stop"), {"decision": "continue", "reason": self.mixed(HOLD)})

    def test_same_mode_gets_one_head(self):
        self.rules_for(self.root, mode="strict")
        self.rules_for(self.other, mode="strict")
        self.made(self.root)
        self.made(self.other)
        self.assertEqual(self.next_step(), self.whole(self.block(
            WARN.format("strict"), os.path.join(self.root, "a.py"), os.path.join(self.other, "a.py"))))

    def test_finds_in_just_one_root(self):
        self.both()
        self.made(self.other)
        self.assertEqual(self.next_step(), self.whole(self.block(
            WARN.format("practical"), os.path.join(self.other, "a.py"))))

    def test_long_list_is_cut_but_shows_both_modes(self):
        self.both()
        many = "".join("# calculate {}\nx = 1\n".format(i) for i in range(30))
        self.made(self.root, text=many)
        self.made(self.other, text=many)
        said = self.next_step().split("\n")
        self.assertEqual(said.count("- and 20 more"), 2)
        self.assertEqual(sum("`calculate`" in line for line in said), hooks._LINES)
        self.assertEqual([line for line in said if line.startswith("Caveman")],
                         [WARN.format("strict"), WARN.format("practical")])

    def test_short_group_leaves_its_room_to_the_long_one(self):
        self.both()
        self.made(self.root)
        self.made(self.other, text="".join("# calculate {}\nx = 1\n".format(i) for i in range(30)))
        said = self.next_step().split("\n")
        self.assertEqual(sum("`calculate`" in line for line in said), hooks._LINES)
        self.assertIn("- and 11 more", said)

    def test_state_saved_before_this_change(self):
        self.both("strict")
        for root in (self.root, self.other):
            self.bad_file(root)
            old = {"file": "a.py", "id": hooks._id("calculate it"), "line": 1, "sure": True,
                   "bad": [["calculate", "two or more syllables"]]}
            with hooks._state(root, "c1") as state:
                state["pending"], state["held"] = [old], [old]
        self.assertEqual(self.next_step(), self.mixed(WARN))
        self.assertEqual(self.send("stop")["reason"], self.mixed(HOLD))

    def test_start_gives_each_root_its_own_checker(self):
        self.both()
        text = self.send("session-start")["injectSteps"][0]["userMessage"]
        for root in (self.root, self.other):
            self.assertIn(' --root "{}" check PATH'.format(root), text)


class CursorCase(TwoRoots):
    def send(self, event, **more):
        payload = {"conversation_id": "c1", "workspace_roots": [self.root, self.other]}
        return self.call("cursor", event, dict(payload, **more))

    def test_warn_names_each_mode(self):
        self.both()
        self.send("session-start")
        for root in (self.root, self.other):
            self.assertEqual(self.send("file-edit", file_path=self.bad_file(root), edits=[]), {})
        self.assertEqual(self.send("post-tool"), {"additional_context": self.mixed(WARN)})
        self.assertEqual(self.send("post-tool"), {})


class ClaudeCase(TwoRoots):
    # this host names no list of roots, so one call sees just the root of `cwd`
    def wrote(self, root):
        path = self.bad_file(root)
        args = {"file_path": path, "old_string": "x = 1\n", "new_string": BAD}
        return self.call("claude", "post-tool", {
            "session_id": "s1", "cwd": root, "tool_name": "Edit", "tool_input": args, "tool_response": {},
        })

    def test_each_root_warns_with_its_own_mode(self):
        self.both()
        for root, mode in ((self.root, "strict"), (self.other, "practical")):
            with self.subTest(mode=mode):
                self.assertEqual(self.wrote(root)["hookSpecificOutput"]["additionalContext"],
                                 self.whole(self.block(WARN.format(mode), "a.py")))

    def test_each_root_blocks_with_its_own_mode(self):
        self.both("strict")
        for root, mode in ((self.root, "strict"), (self.other, "practical")):
            with self.subTest(mode=mode):
                self.assertEqual(self.wrote(root), {
                    "decision": "block", "reason": self.whole(self.block(HOLD.format(mode), "a.py"))})


class CheckerCase(TwoRoots):
    def line(self, root):
        out = self.call("claude", "session-start", {"cwd": root})
        text = out["hookSpecificOutput"]["additionalContext"]
        return next(line for line in text.split("\n") if line.startswith("Command line checker"))

    def run_from_elsewhere(self, root):
        # run the same line we print, from a spot that is not in the root
        self.bad_file(root)
        words_in_line = shlex.split(self.line(root).partition(": ")[2])
        self.assertEqual(words_in_line[-4:], ["--root", root, "check", "PATH"])
        done = subprocess.run(
            words_in_line[:-1] + ["a.py"], cwd=self.top, capture_output=True, timeout=60,
        )
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn(b"a.py:1:", done.stdout)
        self.assertIn(b"practical mode", done.stderr)

    def test_root_with_spaces(self):
        self.assertIn('--root "{}" check PATH'.format(self.other), self.line(self.other))
        self.run_from_elsewhere(self.other)

    @unittest.skipIf(os.name == "nt", "these names are for a `POSIX` shell")
    def test_root_with_shell_signs(self):
        root = os.path.join(self.top, "a $HOME `id` \"b\" 'c' \\d!")
        os.mkdir(root)
        self.run_from_elsewhere(root)

    def test_root_we_can_not_quote_is_left_off(self):
        root = os.path.join(self.top, "two\nlines")
        cfg = mock.Mock(mode="practical", existing="leave", enforcement="warn")
        text = hooks._rules(root, "claude", cfg)
        self.assertNotIn("--root", text)
        self.assertIn("Command line checker, run in the project folder: ", text)

    def test_odd_signs_on_windows(self):
        with mock.patch.object(hooks.os, "name", "nt"):
            self.assertEqual(hooks._quoted("C:\\my code"), '"C:\\my code"')
            for path in ("C:\\%TEMP%", "C:\\$x", "C:\\a`b"):
                with self.subTest(path=path):
                    self.assertIsNone(hooks._quoted(path))


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, "rb") as handle:
            data = handle.read()
        for token in tokenize.tokenize(io.BytesIO(data).readline):
            text = token.string
            if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text:
                continue
            with self.subTest(line=token.start[0]):
                self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
