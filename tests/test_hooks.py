# SPDX-License-Identifier: MIT
# host hooks: just new or changed notes, said once, and a bad call breaks no chat.
# each call here is built from the shapes in `docs/HOSTS.md`, not caught from a live host
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import caveman
from cave import config, hooks, survey, words

OLD = "# initialize the counter\ntotal = 0\n"
BAD = "# calculate it\n"


class HookCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        self.home = os.path.join(self.top, "state")
        os.mkdir(self.root)
        for patch in (
            mock.patch.object(config, "VARIANT_PATH", os.path.join(self.top, "variant.json")),
            mock.patch.dict(os.environ, {
                hooks.STATE_ENV: self.home,
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
            }),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def path(self, name):
        return os.path.join(self.root, *name.split("/"))

    def put(self, name, text):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(text.encode("utf-8"))
        return path

    def project(self, **keys):
        self.put(".caveman.json", json.dumps(keys))

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@invalid", "-c", "commit.gpgsign=false", *args],
            cwd=self.root, check=True, capture_output=True,
        )

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "one")

    def call(self, host, event, payload, *more, raw=None):
        data = raw if raw is not None else json.dumps(payload).encode()
        out, err = io.StringIO(), io.StringIO()
        stdin = io.TextIOWrapper(io.BytesIO(data), encoding="utf-8")
        with mock.patch.object(sys, "stdin", stdin), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = caveman.main(["hook", event, "--host", host, *more])
        self.assertEqual(code, 0, err.getvalue())
        self.err = err.getvalue()
        return json.loads(out.getvalue())

    # ---- one call for each host ----

    def claude(self, tool, name, event="post-tool", **args):
        return self.call("claude", event, {
            "session_id": "s1", "cwd": self.root, "hook_event_name": "PostToolUse",
            "tool_name": tool, "tool_input": dict(args, file_path=self.path(name)), "tool_response": {},
        })

    def edit(self, name, old, new):
        # do the change as the tool would, then tell the hook
        with open(self.path(name), "rb") as handle:
            text = handle.read().decode()
        self.assertIn(old, text)
        self.put(name, text.replace(old, new, 1))
        return self.claude("Edit", name, old_string=old, new_string=new)

    def write(self, name, text):
        self.put(name, text)
        return self.claude("Write", name, content=text)

    def start(self, host="claude", **more):
        payload = {"session_id": "s1", "sessionId": "s1", "conversationId": "s1", "conversation_id": "s1",
                   "cwd": self.root, "source": "startup"}
        if host == "antigravity":
            payload["workspacePaths"] = [self.root]
        if host == "cursor":
            payload["workspace_roots"] = [self.root]
        return self.call(host, "session-start", dict(payload, **more))

    def said(self, out):
        if "hookSpecificOutput" in out:
            return out["hookSpecificOutput"]["additionalContext"]
        return out.get("reason", "")


class StartCase(HookCase):
    def test_shape_for_each_host(self):
        shapes = {
            "claude": lambda o: o["hookSpecificOutput"]["additionalContext"],
            "codex": lambda o: o["hookSpecificOutput"]["additionalContext"],
            "gemini": lambda o: o["hookSpecificOutput"]["additionalContext"],
            "devin": lambda o: o["hookSpecificOutput"]["additionalContext"],
            "windsurf": lambda o: o["hookSpecificOutput"]["additionalContext"],
            "copilot": lambda o: o["additionalContext"],
            "cursor": lambda o: o["additional_context"],
            "antigravity": lambda o: o["injectSteps"][0]["userMessage"],
        }
        for number, (host, pick) in enumerate(shapes.items()):
            with self.subTest(host=host):
                ident = "chat{}".format(number)
                out = self.start(host, session_id=ident, sessionId=ident, conversationId=ident,
                                 conversation_id=ident)
                text = pick(out)
                self.assertIn("mode `practical`, existing `leave`, enforcement `warn`", text)
                self.assertIn("check PATH", text)
                self.assertEqual("No hook checks edits" in text, host in ("gemini", "devin", "windsurf"))

    def test_rules_follow_the_project(self):
        self.project(mode="strict", existing="preserve", enforcement="strict")
        text = self.said(self.start())
        self.assertIn("no exceptions", text)
        self.assertIn("`restore`", text)

    def test_hook_set_up_twice_speaks_once(self):
        self.assertTrue(self.start())
        self.assertEqual(self.start(), {})
        self.assertTrue(self.start(source="compact"))

    def test_sub_agents(self):
        for host in ("claude", "codex", "copilot"):
            with self.subTest(host=host):
                out = self.call(host, "subagent-start", {"cwd": self.root})
                self.assertIn("Caveman Comments", json.dumps(out))
                again = self.call(host, "subagent-start", {"cwd": self.root})
                self.assertEqual(again, out)

    def test_old_state_is_swept(self):
        os.makedirs(self.home)
        old = os.path.join(self.home, "gone.json")
        with open(old, "w") as handle:
            handle.write("{}")
        os.utime(old, (time.time() - 30 * 86400,) * 2)
        self.start()
        self.assertFalse(os.path.exists(old))


class WarnCase(HookCase):
    def test_new_note_is_named_with_its_place(self):
        self.put("a.py", "x = 1\n")
        out = self.edit("a.py", "x = 1\n", "x = 1\n" + BAD)
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "PostToolUse")
        self.assertIn("a.py:2: `calculate` (two or more syllables)", self.said(out))
        self.assertNotIn("decision", out)

    def test_old_note_does_not_count(self):
        self.put("a.py", OLD)
        self.assertEqual(self.edit("a.py", "total = 0", "total = 1"), {})

    def test_old_note_sent_back_as_part_of_the_edit(self):
        self.put("a.py", OLD)
        self.assertEqual(self.edit("a.py", OLD, OLD.replace("total = 0", "total = 2")), {})

    def test_changed_note_counts(self):
        self.put("a.py", OLD)
        out = self.edit("a.py", "the counter", "the total")
        self.assertIn("a.py:1: `initialize`", self.said(out))

    def test_said_once(self):
        self.put("a.py", "x = 1\n")
        self.assertTrue(self.edit("a.py", "x = 1\n", BAD + "x = 1\n"))
        self.assertEqual(self.edit("a.py", "x = 1", "x = 2"), {})
        # the same call from a twin hook
        twin = self.claude("Edit", "a.py", old_string="x = 1", new_string="x = 2")
        self.assertEqual(twin, {})

    def test_gone_then_back_is_new_once_more(self):
        self.put("a.py", "x = 1\n")
        self.assertTrue(self.edit("a.py", "x = 1\n", BAD + "x = 1\n"))
        self.assertEqual(self.edit("a.py", BAD, "# add it\n"), {})
        self.assertTrue(self.edit("a.py", "# add it\n", BAD))

    def test_a_second_copy_is_new(self):
        self.put("a.py", BAD + "x = 1\n")
        out = self.edit("a.py", "x = 1\n", "x = 1\n" + BAD + "y = 2\n")
        self.assertIn("a.py:3:", self.said(out))
        self.assertNotIn("a.py:1:", self.said(out))

    def test_good_note_and_kept_note(self):
        self.put("a.py", "x = 1\n")
        new = "# set the count\n# TODO: initialize\n# see https://example.invalid/calculate\nx = 1\n"
        self.assertEqual(self.edit("a.py", "x = 1\n", new), {})

    def test_crlf(self):
        self.put("a.py", "x = 1\r\ny = 2\r\n")
        self.put("a.py", "x = 1\r\n# calculate it\r\ny = 2\r\n")
        out = self.claude("Edit", "a.py", old_string="x = 1\ny", new_string="x = 1\n# calculate it\ny")
        self.assertIn("a.py:2:", self.said(out))

    def test_cut_says_naught(self):
        self.put("a.py", OLD)
        self.assertEqual(self.edit("a.py", "total = 0\n", ""), {})

    def test_whole_new_file(self):
        out = self.write("src/b.py", BAD + "x = 1\n")
        self.assertIn("src/b.py:1:", self.said(out))
        self.assertEqual(self.write("src/b.py", BAD + "x = 2\n"), {})

    def test_notes_from_before_the_chat_are_old(self):
        self.put("a.py", OLD)
        self.start()
        out = self.write("a.py", OLD + BAD)
        self.assertIn("a.py:3:", self.said(out))
        self.assertNotIn("initialize", self.said(out))

    def test_a_long_list_is_cut(self):
        out = self.write("a.py", "".join("# calculate {}\nx = 1\n".format(i) for i in range(30)))
        self.assertIn("and 10 more", self.said(out))
        self.assertLess(len(self.said(out)), 10000)

    def test_root_is_found_from_a_sub_folder(self):
        self.project(mode="strict")
        self.put("deep/a.py", BAD)
        out = self.call("claude", "post-tool", {
            "session_id": "s1", "cwd": self.path("deep"), "tool_name": "Write",
            "tool_input": {"file_path": self.path("deep/a.py"), "content": BAD},
        })
        self.assertIn("deep/a.py:1:", self.said(out))
        self.assertIn("`strict` word rules", self.said(out))


class StrictCase(HookCase):
    def setUp(self):
        super().setUp()
        self.project(enforcement="strict")

    def test_new_bad_note_blocks(self):
        self.put("a.py", "x = 1\n")
        out = self.edit("a.py", "x = 1\n", BAD + "x = 1\n")
        self.assertEqual(out["decision"], "block")
        self.assertIn("a.py:1: `calculate`", out["reason"])

    def test_old_note_never_blocks(self):
        self.put("a.py", OLD)
        self.assertEqual(self.edit("a.py", "total = 0", "total = 1"), {})

    def test_not_sure_does_not_block(self):
        # the new text is in two spots, so the old text can not be built
        self.put("a.py", "x = 1\n")
        self.put("a.py", BAD + "y = 0\n" + BAD + "y = 0\n")
        out = self.claude("Edit", "a.py", old_string="z", new_string=BAD + "y = 0\n")
        self.assertNotIn("decision", out)
        self.assertIn("a.py:1:", self.said(out))

    def test_whole_write_with_no_past_does_not_block(self):
        out = self.write("a.py", BAD)
        self.assertNotIn("decision", out)
        self.assertIn("a.py:1:", self.said(out))

    def test_whole_write_blocks_once_the_past_is_known(self):
        self.put("old.py", OLD)
        self.start()
        self.assertEqual(self.write("b.py", BAD)["decision"], "block")
        self.assertEqual(self.write("old.py", OLD + "y = 1\n"), {})


class OffCase(HookCase):
    def check_silent(self, *more):
        self.put("a.py", BAD)
        payload = {"session_id": "s1", "cwd": self.root, "tool_name": "Write",
                   "tool_input": {"file_path": self.path("a.py"), "content": BAD}}
        for event in hooks.EVENTS["claude"]:
            with self.subTest(event=event):
                self.assertEqual(self.call("claude", event, payload, *more), {})
        self.assertFalse(os.path.exists(self.home))

    def test_off(self):
        self.project(enforcement="off")
        self.check_silent()

    def test_not_enabled(self):
        self.project(enabled=False)
        self.check_silent()

    def test_opt_in(self):
        self.check_silent("--opt-in")
        self.project(enabled=True)
        out = self.call("claude", "session-start", {"cwd": self.root}, "--opt-in")
        self.assertTrue(out)


class BadInputCase(HookCase):
    def test_junk(self):
        for raw in (b"", b"{", b"[1]", b"\xff\xfe", b"null", b"[" * 100000):
            with self.subTest(raw=raw[:10]):
                self.assertEqual(self.call("claude", "post-tool", None, raw=raw), {})

    def test_odd_shapes(self):
        for host, events in hooks.EVENTS.items():
            for event in events:
                for payload in (
                    {}, {"cwd": 5, "tool_input": 3, "toolCall": [], "workspacePaths": "x"},
                    {"cwd": self.root, "tool_name": "Edit", "tool_input": {"file_path": "\0"}},
                    {"cwd": self.root, "toolCall": {"name": "edit_file", "args": {"Path": 1}}},
                    {"cwd": self.root, "tool_name": "apply_patch", "tool_input": {"command": ["x"]}},
                ):
                    with self.subTest(host=host, event=event, payload=payload):
                        self.assertIsInstance(self.call(host, event, payload), dict)

    def test_bad_args_do_not_exit_two(self):
        for argv in (
            ["hook"], ["hook", "post-tool"], ["hook", "post-tool", "--host"], ["hook", "--host", "claude"],
            ["hook", "nope", "--host", "claude"], ["hook", "post-tool", "--host", "nope"],
            ["hook", "post-tool", "--host", "claude", "--loud"], ["--root", self.root, "hook"],
            ["--root=" + self.root, "hook", "x"],
        ):
            with self.subTest(argv=argv):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(caveman.main(argv), 0)
                self.assertEqual(json.loads(out.getvalue()), {})

    def test_files_we_can_not_read(self):
        self.put("bad.py", "def (:\n" + BAD)
        self.put("a.txt", BAD)
        self.put("node_modules/a.py", BAD)
        outside = os.path.join(self.top, "out.py")
        with open(outside, "w") as handle:
            handle.write(BAD)
        for path in ("bad.py", "a.txt", "gone.py", "node_modules/a.py", "../out.py", outside, self.root):
            with self.subTest(path=path):
                out = self.call("claude", "post-tool", {
                    "session_id": "s1", "cwd": self.root, "tool_name": "Write",
                    "tool_input": {"file_path": os.path.join(self.root, path)},
                })
                self.assertEqual(out, {})

    def test_bad_config(self):
        self.put(".caveman.json", "{nope")
        self.assertEqual(self.write("a.py", BAD), {})
        self.assertIn(".caveman.json", self.err)

    def test_state_that_can_not_be_kept(self):
        with open(self.home, "w") as handle:
            handle.write("in the way")
        self.put("a.py", "x = 1\n")
        self.assertIn("a.py:1:", self.said(self.edit("a.py", "x = 1\n", BAD + "x = 1\n")))

    def test_damaged_state(self):
        self.write("a.py", BAD)
        for name in os.listdir(self.home):
            if name.endswith(".json"):
                with open(os.path.join(self.home, name), "w") as handle:
                    handle.write('{"seen": 5, "stamps": [')
        self.assertTrue(self.write("a.py", BAD))

    def test_crash_inside(self):
        with mock.patch.object(hooks, "run", side_effect=KeyError("boom")):
            self.assertEqual(self.write("a.py", BAD), {})
        self.assertIn("hook skipped", self.err)

    def test_twin_host_with_other_keys(self):
        self.put("a.py", BAD)
        out = self.call("claude", "post-tool", {
            "session_id": "s1", "cwd": self.root, "tool_name": "Write", "tool_result": {},
            "tool_input": {"file_path": self.path("a.py")},
        })
        self.assertEqual(out, {})

    def test_help(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(caveman.main(["hook", "--help"]), 0)
        self.assertIn("antigravity: session-start", out.getvalue())


class CodexCase(HookCase):
    def patch(self, *lines):
        text = "\n".join(["*** Begin Patch", *lines, "*** End Patch", ""])
        return self.call("codex", "post-tool", {
            "session_id": "s1", "cwd": self.root, "tool_name": "apply_patch",
            "tool_input": {"command": text},
        })

    def test_add(self):
        self.project(enforcement="strict")
        self.put("a.py", BAD + "x = 1\n")
        out = self.patch("*** Add File: a.py", "+# calculate it", "+x = 1")
        self.assertEqual(out["decision"], "block")
        self.assertIn("a.py:1:", out["reason"])

    def test_update_finds_just_the_new_note(self):
        self.project(enforcement="strict")
        self.put("a.py", OLD + BAD + "y = 1\n")
        out = self.patch("*** Update File: a.py", "@@", " total = 0", "+# calculate it", " y = 1")
        self.assertEqual(out["decision"], "block")
        self.assertIn("a.py:3:", out["reason"])
        self.assertNotIn("initialize", out["reason"])

    def test_code_change_by_an_old_note(self):
        self.put("a.py", OLD.replace("0", "5"))
        out = self.patch("*** Update File: a.py", "@@", " # initialize the counter", "-total = 0", "+total = 5")
        self.assertEqual(out, {})

    def test_move_and_two_hunks(self):
        self.put("b.py", "a = 1\n# calculate it\nb = 2\nc = 3\n# determine it\n")
        out = self.patch(
            "*** Update File: a.py", "*** Move to: b.py",
            "@@", " a = 1", "+# calculate it", " b = 2",
            "@@", " c = 3", "+# determine it",
        )
        self.assertIn("b.py:2:", self.said(out))
        self.assertIn("b.py:5:", self.said(out))

    def test_hunk_that_fits_two_spots_does_not_block(self):
        self.project(enforcement="strict")
        self.put("a.py", "x = 1\n# calculate it\nx = 1\n# calculate it\n")
        out = self.patch("*** Update File: a.py", "@@", " x = 1", "+# calculate it")
        self.assertNotIn("decision", out)
        self.assertIn("a.py:", self.said(out))

    def test_delete_and_other_tools(self):
        self.assertEqual(self.patch("*** Delete File: a.py"), {})
        self.assertEqual(self.patch("no such head"), {})


class AntigravityCase(HookCase):
    def send(self, event, **more):
        payload = {"conversationId": "c1", "cwd": self.root, "workspacePaths": [self.root]}
        return self.call("antigravity", event, dict(payload, **more))

    def tool(self, name, **args):
        return self.send("post-tool", toolCall={"id": "1", "name": name, "args": args}, error="")

    def said_at_next_step(self):
        out = self.send("pre-invocation", invocationNum=1)
        return out["injectSteps"][0]["userMessage"] if out else ""

    def test_found_after_the_tool_and_told_once_at_the_next_step(self):
        self.put("a.py", "x = 1\n" + BAD)
        args = {"Path": self.path("a.py"), "Target": "x = 1\n", "Replacement": "x = 1\n" + BAD}
        self.assertEqual(self.tool("edit_file", **args), {})
        self.assertIn("a.py:2: `calculate`", self.said_at_next_step())
        self.assertEqual(self.said_at_next_step(), "")
        self.assertEqual(self.send("stop"), {})

    def test_fixed_before_the_next_step(self):
        self.put("a.py", BAD)
        self.tool("write_file", Path=self.path("a.py"), Content=BAD, Overwrite=False)
        self.put("a.py", "# add it\n")
        self.assertEqual(self.said_at_next_step(), "")

    def test_strict_makes_the_bot_go_on_once(self):
        self.project(enforcement="strict")
        self.put("a.py", BAD)
        self.tool("write_file", Path=self.path("a.py"), Content=BAD, Overwrite=False)
        self.assertTrue(self.said_at_next_step())
        out = self.send("stop", continuationActive=False)
        self.assertEqual(out["decision"], "continue")
        self.assertIn("a.py:1:", out["reason"])
        self.assertEqual(self.send("stop"), {})

    def test_stop_does_not_loop(self):
        self.project(enforcement="strict")
        self.put("a.py", BAD)
        self.tool("write_file", Path=self.path("a.py"), Content=BAD, Overwrite=False)
        self.assertEqual(self.send("stop", continuationActive=True), {})

    def test_add_to_the_end(self):
        self.put("a.py", OLD + BAD)
        self.tool("write_file", Path="a.py", Content=BAD, Append=True)
        said = self.said_at_next_step()
        self.assertIn("a.py:3:", said)
        self.assertNotIn("initialize", said)

    def test_many_edits_with_no_past_say_naught(self):
        self.put("a.py", OLD)
        self.tool("edit_file", Path=self.path("a.py"))
        self.assertEqual(self.said_at_next_step(), "")

    def test_many_edits_after_a_start(self):
        self.put("a.py", OLD)
        self.start("antigravity", conversationId="c1")
        self.put("a.py", OLD + BAD)
        self.tool("edit_file", Path=self.path("a.py"))
        said = self.said_at_next_step()
        self.assertIn("a.py:3:", said)
        self.assertNotIn("initialize", said)

    def test_failed_tool(self):
        self.put("a.py", BAD)
        self.send("post-tool", toolCall={"name": "write_file", "args": {"Path": "a.py"}}, error="no")
        self.assertEqual(self.said_at_next_step(), "")


class CursorCase(HookCase):
    def send(self, event, **more):
        payload = {"conversation_id": "c1", "workspace_roots": [self.root]}
        return self.call("cursor", event, dict(payload, **more))

    def test_edit_then_tell(self):
        self.put("a.py", OLD)
        self.start("cursor", conversation_id="c1")
        self.put("a.py", OLD + BAD)
        self.assertEqual(self.send("file-edit", file_path=self.path("a.py"), edits=[]), {})
        out = self.send("post-tool", tool_name="x", tool_input={})
        self.assertIn("a.py:3:", out["additional_context"])
        self.assertNotIn("initialize", out["additional_context"])
        self.assertEqual(self.send("post-tool"), {})


@unittest.skipUnless(shutil.which("git"), "no git")
class GitCase(HookCase):
    def setUp(self):
        super().setUp()
        self.git("init", "-q")

    def test_whole_write_of_a_saved_file(self):
        self.project(enforcement="strict")
        self.put("a.py", OLD)
        self.commit()
        self.start()
        out = self.write("a.py", OLD + BAD)
        self.assertEqual(out["decision"], "block")
        self.assertNotIn("initialize", out["reason"])
        self.assertEqual(self.write("a.py", OLD + BAD + "y = 1\n"), {})

    def test_notes_not_yet_saved_but_there_at_the_start(self):
        self.put("a.py", "x = 1\n")
        self.commit()
        self.put("a.py", OLD)
        self.put("new.py", BAD)
        self.start()
        self.assertEqual(self.write("a.py", OLD + "y = 1\n"), {})
        self.assertEqual(self.write("new.py", BAD + "y = 1\n"), {})

    def test_no_start_means_no_block_on_a_whole_write(self):
        self.project(enforcement="strict")
        self.put("a.py", "x = 1\n")
        self.commit()
        out = self.write("a.py", BAD)
        self.assertNotIn("decision", out)
        self.assertTrue(self.said(out))

    def copilot(self, event, **more):
        return self.call("copilot", event, dict({"sessionId": "s1", "cwd": self.root}, **more))

    def test_copilot_looks_at_what_changed(self):
        self.put("a.py", OLD)
        self.commit()
        self.put("mine.py", BAD)
        self.start("copilot")
        self.put("a.py", OLD + BAD)
        out = self.copilot("post-tool", toolName="edit", toolArgs="{}")
        self.assertIn("a.py:3:", out["additionalContext"])
        self.assertNotIn("mine.py", out["additionalContext"])
        self.assertNotIn("initialize", out["additionalContext"])
        self.assertEqual(self.copilot("post-tool", toolName="edit"), {})
        self.assertEqual(self.copilot("stop"), {})

    def test_copilot_new_file_and_strict_stop(self):
        self.project(enforcement="strict")
        self.commit()
        self.start("copilot")
        self.put("b.py", BAD)
        self.assertEqual(self.copilot("post-tool", toolName="view"), {})
        self.assertIn("b.py:1:", self.copilot("post-tool", toolName="create")["additionalContext"])
        out = self.copilot("stop", stop_hook_active=False)
        self.assertEqual(out["decision"], "block")
        self.assertEqual(self.copilot("stop"), {})

    def test_ignored_file(self):
        self.put(".gitignore", "a.py\n")
        self.assertEqual(self.write("a.py", BAD), {})


class CopilotNoGitCase(HookCase):
    def test_says_naught(self):
        self.put("a.py", BAD)
        out = self.call("copilot", "post-tool", {"sessionId": "s1", "cwd": self.root, "toolName": "edit"})
        self.assertEqual(out, {})


class ScriptCase(HookCase):
    def test_run_as_a_script(self):
        done = subprocess.run(
            [sys.executable, caveman.__file__, "hook", "session-start", "--host", "claude"],
            input=json.dumps({"cwd": self.root}).encode(), capture_output=True, cwd=self.top, timeout=60,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("hookSpecificOutput", json.loads(done.stdout))


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (hooks.__file__, survey.__file__, caveman.__file__, __file__):
            with open(path, "rb") as handle:
                data = handle.read()
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                text = token.string
                if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text or text.startswith("#!"):
                    continue
                with self.subTest(path=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
