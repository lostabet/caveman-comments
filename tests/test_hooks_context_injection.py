# SPDX-License-Identifier: MIT
# Tests for the context hooks (owner-approved Option 1): `hooks/caveman_comments_context.py`,
# `hooks/hooks.json`, the inline hooks in `.claude-plugin/marketplace.json`, and
# `install.py --hooks`.
#
# What this file check:
#   - ScriptCase: hook script print the right JSON for SessionStart, SubagentStart and
#     UserPromptSubmit (whole skill body in `<EXTREMELY_IMPORTANT>` tags for the first two,
#     short reminder for the last), take its text from the real `SKILL.md`, stay quiet where
#     `.caveman.json` says `"enabled": false`, and ALWAYS exit 0 (exit 2 would eat a prompt).
#   - PluginCase: marketplace inline code is the same as `plugin_hooks()`, has no char that
#     break shell quoting, and print the very same thing as the script. Commands from
#     `hooks/hooks.json` and the marketplace really run through `sh`.
#   - InstallerCase: `install.py --hooks` add only our three entries to Claude
#     `settings.json`, keep every other key and hook, never add twice, and take back out only
#     what it put in. Bad settings file, bad path or wrong agent mean nothing changes.
#
# Needs: Python 3.9+ and its own library. No net. All writes go in temp folders that vanish
# after. Shell tests need `sh` and `python3` on PATH and skip when either is missing.
# Ug run this only through the project test runner.
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402

SCRIPT = os.path.join(REPO, "hooks", "caveman_comments_context.py")
SKILL_DIR = os.path.join(REPO, "skills", "caveman-comments")
SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")
EVENTS = ("SessionStart", "SubagentStart", "UserPromptSubmit")
# Shell tests need both. Missing? Those tests skip and say why.
SHELL = shutil.which("sh") and shutil.which("python3")


def load_hook():
    # Load the hook script as a module by path. `hooks/` is not a package, and the file must
    # stay a plain script for hosts, so no `__init__.py` and no import by name.
    spec = importlib.util.spec_from_file_location("caveman_comments_context", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hook = load_hook()


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def skill_description():
    # The `description:` value from `SKILL.md` head, read here a second way so the test does
    # not just trust the script's own parser.
    head = read_text(SKILL_MD).split("\n---\n", 1)[0]
    return next(line.split(": ", 1)[1] for line in head.splitlines() if line.startswith("description: "))


def tree(top):
    # Every folder and file under `top`, with file bytes, so "nothing changed" is easy to check.
    out = {}
    for folder, folders, names in os.walk(top):
        for name in folders:
            out[os.path.relpath(os.path.join(folder, name), top).replace(os.sep, "/") + "/"] = None
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, top).replace(os.sep, "/")] = handle.read()
    return out


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def sh(command, env, payload="{}"):
    # Run one hook command line the way a host do: through a shell, payload on stdin.
    return subprocess.run(["sh", "-c", command], env=env, input=payload, capture_output=True, text=True,
                          timeout=60)


class ScriptCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.realpath(temp.name)
        self.env = {"CLAUDE_PROJECT_DIR": self.project}

    def call(self, argv, payload="", env=None):
        out, err = io.StringIO(), io.StringIO()
        code = hook.main(argv, io.StringIO(payload), out, err, self.env if env is None else env)
        return code, out.getvalue(), err.getvalue()

    def context(self, argv, payload=""):
        code, out, err = self.call(argv, payload)
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual(list(doc), ["hookSpecificOutput"])
        return doc["hookSpecificOutput"]

    def test_session_and_subagent_get_the_contract(self):
        for event in ("SessionStart", "SubagentStart"):
            with self.subTest(event=event):
                found = self.context([event, "--skill", SKILL_MD])
                self.assertEqual(found["hookEventName"], event)
                text = found["additionalContext"]
                for words in ("## Completion contract (mandatory)", "**Thorough documentation.**",
                              "**Entertaining caveman voice.**", "five-year-old", "calls them Ug",
                              "**Simple words, full story.**", "Opaque slang", SKILL_MD,
                              "stay in normal English"):
                    self.assertIn(words, text)
                # Whole body now, so the part after the contract comes too, all inside the loud tags.
                self.assertIn("**Apply it automatically.**", text)
                self.assertTrue(text.startswith("<EXTREMELY_IMPORTANT>\n"))
                self.assertTrue(text.endswith("\n</EXTREMELY_IMPORTANT>"))

    def test_prompt_gets_the_short_reminder(self):
        found = self.context(["UserPromptSubmit", "--skill", SKILL_MD])
        text = found["additionalContext"]
        self.assertEqual(text, hook.PROMPT_TEXT.format(path=SKILL_MD))
        self.assertTrue(text.startswith("Caveman Comments reminder (full rules: {}). ".format(SKILL_MD)))
        for words in ("five-year-old", "Ug in every instruction", "equally mandatory", "You are Caveman",
                      "thorough documentation", "6-point check", "stay in normal English"):
            self.assertIn(words, text)
        # The front matter description is for skill loaders, not repeated every turn.
        self.assertNotIn(skill_description(), text)
        # Short one runs every turn, so it must stay under the long one.
        long_text = self.context(["SessionStart", "--skill", SKILL_MD])["additionalContext"]
        self.assertLess(len(text), len(long_text))

    def test_text_comes_from_skill_each_run(self):
        # Change the skill copy; hook must say the new words, so it never drift from SKILL.md.
        copy = os.path.join(self.project, "SKILL.md")
        write(copy, read_text(SKILL_MD).replace("Thorough documentation.", "Thorough documentation, changed."))
        self.assertIn("changed.", self.context(["SessionStart", "--skill", copy])["additionalContext"])

    def test_windows_line_ends(self):
        copy = os.path.join(self.project, "SKILL.md")
        write(copy, read_text(SKILL_MD).replace("\n", "\r\n"))
        for event in EVENTS:
            with self.subTest(event=event):
                want = self.context([event, "--skill", SKILL_MD])["additionalContext"].replace(SKILL_MD, copy)
                self.assertEqual(self.context([event, "--skill", copy])["additionalContext"], want)

    def test_event_from_payload(self):
        found = self.context(["--skill", SKILL_MD], json.dumps({"hook_event_name": "SubagentStart"}))
        self.assertEqual(found["hookEventName"], "SubagentStart")

    def test_default_skill_path_is_the_repo_skill(self):
        self.assertEqual(os.path.realpath(hook.default_skill_path()), os.path.realpath(SKILL_MD))
        self.assertIn(hook.default_skill_path(), self.context(["SessionStart"])["additionalContext"])

    def test_other_events_stay_quiet(self):
        # Only the three approved events get context. A checker event gets nothing at all.
        for event in ("Stop", "PostToolUse", "PreToolUse", "Nope"):
            with self.subTest(event=event):
                self.assertEqual(self.call([event, "--skill", SKILL_MD]), (0, "", ""))
        self.assertEqual(self.call(["--skill", SKILL_MD], "{}"), (0, "", ""))

    def test_opt_out(self):
        config = os.path.join(self.project, ".caveman.json")
        write(config, '{"enabled": false}')
        for event in EVENTS:
            with self.subTest(event=event):
                self.assertEqual(self.call([event, "--skill", SKILL_MD]), (0, "", ""))
        # Byte order mark from a Windows editor still counts.
        with open(config, "wb") as handle:
            handle.write(b'\xef\xbb\xbf{"enabled": false}')
        self.assertEqual(self.call(["SessionStart", "--skill", SKILL_MD]), (0, "", ""))

    def test_opt_out_from_payload_cwd(self):
        write(os.path.join(self.project, ".caveman.json"), '{"enabled": false}')
        payload = json.dumps({"cwd": self.project})
        self.assertEqual(self.call(["SessionStart", "--skill", SKILL_MD], payload, env={}), (0, "", ""))

    def test_only_real_false_turns_it_off(self):
        # A typo must never hide the rules without anyone noticing.
        for text in ('{"enabled": true}', '{"enabled": 0}', '{"enabled": "false"}', "{broken", "[]", ""):
            with self.subTest(text=text):
                write(os.path.join(self.project, ".caveman.json"), text)
                self.assertIn("Completion contract", self.context(["SessionStart", "--skill", SKILL_MD])
                              ["additionalContext"])

    def test_failures_exit_zero_and_print_nothing(self):
        broken = os.path.join(self.project, "broken.md")
        write(broken, "---\nname: x\n---\nNo sections here.\n")
        for path in (os.path.join(self.project, "missing.md"), broken):
            for event in EVENTS:
                with self.subTest(path=os.path.basename(path), event=event):
                    code, out, err = self.call([event, "--skill", path])
                    self.assertEqual((code, out), (0, ""))
                    self.assertIn("no usable rules in " + path, err)

    def test_bad_payload_and_args_are_survived(self):
        for payload in ("not json", "[1, 2]", "[" * 100000):
            with self.subTest(payload=payload[:10]):
                self.assertEqual(self.context(["SessionStart", "--skill", SKILL_MD], payload)["hookEventName"],
                                 "SessionStart")
        code, out, err = self.call(["UserPromptSubmit", "--odd", "--skill", SKILL_MD])
        self.assertEqual(code, 0)
        self.assertIn("ignored arguments: --odd", err)
        self.assertTrue(json.loads(out))

    def test_runs_as_a_program(self):
        done = subprocess.run([sys.executable, "-I", SCRIPT, "SessionStart"], input="{}", capture_output=True,
                              text=True, timeout=60, env=dict(os.environ, CLAUDE_PROJECT_DIR=self.project))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Completion contract", json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"])


class PluginCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.realpath(temp.name)
        # Stand-in for Claude Code's plugin cache: just the skill folder, as the marketplace copies it.
        self.cache = os.path.join(self.project, "cache", "caveman-comments")
        shutil.copytree(SKILL_DIR, self.cache)
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project, PYTHONDONTWRITEBYTECODE="1")

    def entry(self):
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as handle:
            return json.load(handle)["plugins"][0]

    def test_marketplace_hooks_match_the_script(self):
        # Ug change INLINE_PROGRAM? Paste json.dumps(plugin_hooks(), indent=2) into the entry.
        self.assertEqual(self.entry()["hooks"], hook.plugin_hooks())
        self.assertEqual(self.entry()["source"], "./skills/caveman-comments")

    def test_inline_program_is_shell_safe(self):
        for bad in ('"', "$", "`", "\\"):
            with self.subTest(bad=bad):
                self.assertNotIn(bad, hook.INLINE_PROGRAM)
                self.assertNotIn(bad, hook.SESSION_HEAD + hook.SESSION_TAIL + hook.PROMPT_TEXT)

    def run_pair(self, event, root):
        # Run inline code and script side by side on the same skill copy and project.
        inline = subprocess.run([sys.executable, "-I", "-c", hook.INLINE_PROGRAM, event, root], input="{}",
                                capture_output=True, text=True, timeout=60, env=self.env)
        script = subprocess.run([sys.executable, "-I", SCRIPT, event, "--skill", os.path.join(root, "SKILL.md")],
                                input="{}", capture_output=True, text=True, timeout=60, env=self.env)
        return inline, script

    def test_inline_twin_says_the_same(self):
        for event in EVENTS + ("Stop",):
            with self.subTest(event=event):
                inline, script = self.run_pair(event, self.cache)
                self.assertEqual((inline.returncode, inline.stdout), (script.returncode, script.stdout))
                self.assertEqual(inline.returncode, 0, inline.stderr)
        inline, script = self.run_pair("SessionStart", os.path.join(self.project, "gone"))
        self.assertEqual((inline.returncode, inline.stdout), (0, ""))
        self.assertEqual((script.returncode, script.stdout), (0, ""))
        write(os.path.join(self.project, ".caveman.json"), '{"enabled": false}')
        for event in EVENTS:
            with self.subTest(event=event, opt_out=True):
                inline, script = self.run_pair(event, self.cache)
                self.assertEqual((inline.returncode, inline.stdout), (0, ""))
                self.assertEqual((script.returncode, script.stdout), (0, ""))

    @unittest.skipUnless(SHELL, "needs sh and python3 on PATH")
    def test_marketplace_commands_run_through_a_shell(self):
        env = dict(self.env, CLAUDE_PLUGIN_ROOT=self.cache)
        for event, groups in self.entry()["hooks"].items():
            with self.subTest(event=event):
                done = sh(groups[0]["hooks"][0]["command"], env)
                self.assertEqual(done.returncode, 0, done.stderr)
                found = json.loads(done.stdout)["hookSpecificOutput"]
                self.assertEqual(found["hookEventName"], event)
                self.assertIn(os.path.join(self.cache, "SKILL.md"), found["additionalContext"])

    @unittest.skipUnless(SHELL, "needs sh and python3 on PATH")
    def test_hooks_json_commands_run_through_a_shell(self):
        with open(os.path.join(REPO, "hooks", "hooks.json"), encoding="utf-8") as handle:
            doc = json.load(handle)
        env = dict(self.env, CLAUDE_PLUGIN_ROOT=REPO)
        for event, groups in doc["hooks"].items():
            with self.subTest(event=event):
                self.assertEqual(len(groups), 1)
                command = groups[0]["hooks"][0]
                self.assertEqual((command["type"], command["timeout"]), ("command", hook.TIMEOUT))
                done = sh(command["command"], env)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(json.loads(done.stdout)["hookSpecificOutput"]["hookEventName"], event)

    def test_plugin_json_leaves_hooks_to_the_standard_file(self):
        # With `--plugin-dir`, Claude Code load `hooks/hooks.json` from plugin root by itself.
        # Naming the same file again in plugin.json is reported as a duplicate, so it is not.
        with open(os.path.join(REPO, ".claude-plugin", "plugin.json"), encoding="utf-8") as handle:
            self.assertNotIn("hooks", json.load(handle))
        self.assertTrue(os.path.isfile(os.path.join(REPO, "hooks", "hooks.json")))


class InstallerCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        top = os.path.realpath(temp.name)
        self.home, self.root = os.path.join(top, "home"), os.path.join(top, "work")
        os.mkdir(self.home)
        os.mkdir(self.root)
        patch = mock.patch.dict(os.environ, {"HOME": self.home, "USERPROFILE": self.home})
        patch.start()
        self.addCleanup(patch.stop)
        for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME"):
            os.environ.pop(name, None)
        self.settings = os.path.join(self.home, ".claude", "settings.json")

    def run_it(self, *argv, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(install.main(list(argv)), code, out.getvalue())
        return " ".join(out.getvalue().split())

    def load(self, path=None):
        return json.loads(read_text(path or self.settings))

    def theirs(self):
        # A user's own settings with their own hooks, written the way install.py writes, so a
        # clean uninstall must give back the very same bytes.
        doc = {"theme": "dark", "hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"}]}],
            "SessionStart": [{"hooks": [{"type": "command", "command": "echo hello"}]}],
        }}
        write(self.settings, json.dumps(doc, indent=2) + "\n")
        return doc

    def spot(self, project=None):
        return install.spot_for("claude", "project" if project else "user", project)

    def test_add_and_remove_keep_user_hooks(self):
        mine = self.theirs()
        before = tree(self.home)
        out = self.run_it("--agent", "claude", "--hooks")
        self.assertIn("Other settings and hooks in that file are kept", out)
        doc = self.load()
        spot = self.spot()
        ours = {e: install._hook_group(install.hook_command(spot, e)) for e in EVENTS}
        self.assertEqual(doc["theme"], "dark")
        self.assertEqual(doc["hooks"]["PreToolUse"], mine["hooks"]["PreToolUse"])
        self.assertEqual(doc["hooks"]["SessionStart"], mine["hooks"]["SessionStart"] + [ours["SessionStart"]])
        for event in ("SubagentStart", "UserPromptSubmit"):
            self.assertEqual(doc["hooks"][event], [ours[event]])
        self.assertEqual(list(doc["hooks"]), ["PreToolUse", "SessionStart", "SubagentStart", "UserPromptSubmit"])
        self.assertEqual(read_text(os.path.join(self.home, ".claude", "hooks", install.HOOK_NAME)),
                         read_text(SCRIPT))
        # Second run: nothing added twice, file not touched.
        again = tree(self.home)
        self.run_it("--agent", "claude", "--hooks")
        self.assertEqual(tree(self.home), again)
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), before)

    def test_new_settings_file_is_made_and_removed(self):
        self.run_it("--agent", "claude", "--hooks")
        self.assertEqual(set(self.load()), {"hooks"})
        self.assertEqual(set(self.load()["hooks"]), set(EVENTS))
        record = json.loads(read_text(os.path.join(self.home, ".claude", "skills", "caveman-comments",
                                                   install.RECORD)))
        self.assertTrue(record["agents"]["claude"][install.HOOK_KEY]["made"])
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), {})

    def test_no_flag_no_settings_change(self):
        self.theirs()
        before = read_text(self.settings)
        self.run_it("--agent", "claude")
        self.assertEqual(read_text(self.settings), before)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "hooks")))
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(read_text(self.settings), before)

    def test_reinstall_without_flag_keeps_hooks(self):
        self.run_it("--agent", "claude", "--hooks")
        first = tree(self.home)
        self.run_it("--agent", "claude")
        self.assertEqual(tree(self.home), first)

    def test_user_hook_added_later_stays(self):
        self.run_it("--agent", "claude", "--hooks")
        doc = self.load()
        theirs = {"hooks": [{"type": "command", "command": "echo later"}]}
        doc["hooks"]["UserPromptSubmit"].append(theirs)
        write(self.settings, json.dumps(doc, indent=2) + "\n")
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(self.load(), {"hooks": {"UserPromptSubmit": [theirs]}})

    def test_dry_run_writes_nothing(self):
        self.theirs()
        before = tree(self.home)
        out = self.run_it("--agent", "claude", "--hooks", "--dry-run")
        self.assertIn("would change " + self.settings, out)
        self.assertIn("would create " + os.path.join(self.home, ".claude", "hooks", install.HOOK_NAME), out)
        self.assertEqual(tree(self.home), before)

    def test_bad_settings_refused(self):
        for text in ("{bad", '{"hooks": []}', '{"hooks": {"SessionStart": {}}}', '{"a": 1, "a": 2}'):
            with self.subTest(text=text):
                write(self.settings, text)
                before = tree(self.home)
                out = self.run_it("--agent", "claude", "--hooks", code=1)
                self.assertIn("nothing was changed", out)
                self.assertEqual(tree(self.home), before)

    def test_broken_settings_do_not_block_uninstall(self):
        self.run_it("--agent", "claude", "--hooks")
        write(self.settings, "{broken")
        out = self.run_it("uninstall", "--agent", "claude")
        self.assertIn("left the caveman-comments hooks in " + self.settings, out)
        self.assertEqual(read_text(self.settings), "{broken")
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "skills", "caveman-comments")))

    def test_hand_edited_script_is_kept(self):
        self.run_it("--agent", "claude", "--hooks")
        script = os.path.join(self.home, ".claude", "hooks", install.HOOK_NAME)
        write(script, "# mine\n")
        self.assertIn("changed by hand", self.run_it("--agent", "claude", "--hooks", code=1))
        out = self.run_it("uninstall", "--agent", "claude")
        self.assertIn("left {}: changed by hand".format(script), out)
        self.assertEqual(read_text(script), "# mine\n")
        self.assertFalse(os.path.exists(self.settings))

    def test_unquotable_path_refused(self):
        odd = os.path.join(self.home, "a$b")
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": odd}):
            out = self.run_it("--agent", "claude", "--hooks", code=1)
        self.assertIn("cannot go in a hook command", out)
        self.assertEqual(tree(self.home), {})

    def test_flag_is_claude_only(self):
        for argv in (["--agent", "codex", "--hooks"], ["--agent", "chatgpt", "--hooks"],
                     ["uninstall", "--agent", "claude", "--hooks"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as done:
                    install.main(argv)
                self.assertEqual(done.exception.code, 2)
        self.assertEqual(tree(self.home), {})

    def test_codex_gets_a_note_not_a_file(self):
        out = self.run_it("--agent", "codex")
        for words in ("`.codex/hooks.json`", "`/hooks`", "`plugin_hooks`", "docs/INSTALL.md"):
            self.assertIn(words, out)
        self.assertNotIn("hooks.json", [name for _, _, names in os.walk(self.home) for name in names])

    def test_record_shape_is_checked(self):
        self.run_it("--agent", "claude", "--hooks")
        path = os.path.join(self.home, ".claude", "skills", "caveman-comments", install.RECORD)
        record = json.loads(read_text(path))
        record["agents"]["claude"][install.HOOK_KEY]["commands"]["Stop"] = "echo not approved"
        write(path, json.dumps(record))
        self.assertIn("is not a record this tool made", self.run_it("uninstall", "--agent", "claude", code=1))

    @unittest.skipUnless(SHELL, "needs sh and python3 on PATH")
    def test_installed_commands_run(self):
        self.run_it("--agent", "claude", "--hooks")
        env = dict(os.environ, CLAUDE_PROJECT_DIR=self.root, PYTHONDONTWRITEBYTECODE="1")
        skill = os.path.join(self.home, ".claude", "skills", "caveman-comments", "SKILL.md")
        for event, groups in self.load()["hooks"].items():
            with self.subTest(event=event):
                done = sh(groups[0]["hooks"][0]["command"], env)
                self.assertEqual(done.returncode, 0, done.stderr)
                found = json.loads(done.stdout)["hookSpecificOutput"]
                self.assertEqual(found["hookEventName"], event)
                self.assertIn(skill.replace(os.sep, "/"), found["additionalContext"])
        write(os.path.join(self.root, ".caveman.json"), '{"enabled": false}')
        done = sh(self.load()["hooks"]["SessionStart"][0]["hooks"][0]["command"], env)
        self.assertEqual((done.returncode, done.stdout), (0, ""))

    @unittest.skipUnless(SHELL, "needs sh and python3 on PATH")
    def test_project_scope_uses_project_dir(self):
        self.run_it("--agent", "claude", "--project", self.root, "--hooks")
        settings = os.path.join(self.root, ".claude", "settings.json")
        command = self.load(settings)["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
        self.assertEqual(command, 'python3 -I "$CLAUDE_PROJECT_DIR/.claude/hooks/{}" UserPromptSubmit --skill '
                                  '"$CLAUDE_PROJECT_DIR/.claude/skills/caveman-comments/SKILL.md"'
                         .format(install.HOOK_NAME))
        self.assertNotIn(self.root, read_text(settings))
        done = sh(command, dict(os.environ, CLAUDE_PROJECT_DIR=self.root, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Caveman Comments reminder", json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"])
        self.run_it("uninstall", "--agent", "claude", "--project", self.root)
        self.assertEqual(os.listdir(self.root), [])
        self.assertEqual(os.listdir(self.home), [])


if __name__ == "__main__":
    unittest.main()
