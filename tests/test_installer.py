# SPDX-License-Identifier: MIT
# the thing that puts the skill in each host and takes it out. all runs use a throw-off home
import compileall
import contextlib
import io
import itertools
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import install
from cave import config, words

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKED = ("antigravity", "claude", "copilot", "codex", "cursor", "windsurf", "gemini")

# for each host: where skills go, the rules file, the hook file. these match `docs/HOSTS.md`
USER = {
    "antigravity": (".gemini/config/skills", ".gemini/config/rules/caveman-comments.md",
                    ".gemini/config/hooks.json"),
    "claude": (".claude/skills", ".claude/rules/caveman-comments.md", ".claude/settings.json"),
    "copilot": (".copilot/skills", ".copilot/instructions/caveman-comments.instructions.md",
                ".copilot/hooks/caveman-comments.json"),
    "codex": (".agents/skills", ".codex/AGENTS.md", ".codex/hooks.json"),
    "cursor": (".cursor/skills", None, ".cursor/hooks.json"),
    "windsurf": (".config/devin/skills", ".devin/rules/caveman-comments.md", ".config/devin/config.json"),
    "gemini": (".gemini/skills", ".gemini/GEMINI.md", ".gemini/settings.json"),
}
PROJECT = {
    "antigravity": (".agents/skills", ".agents/rules/caveman-comments.md", ".agents/hooks.json"),
    "claude": (".claude/skills", ".claude/rules/caveman-comments.md", ".claude/settings.local.json"),
    "copilot": (".github/skills", ".github/instructions/caveman-comments.instructions.md",
                ".github/hooks/caveman-comments.json"),
    "codex": (".agents/skills", "AGENTS.md", ".codex/hooks.json"),
    "cursor": (".cursor/skills", ".cursor/rules/caveman-comments.mdc", ".cursor/hooks.json"),
    "windsurf": (".devin/skills", ".devin/rules/caveman-comments.md", ".devin/hooks.v1.json"),
    "gemini": (".gemini/skills", "GEMINI.md", ".gemini/settings.json"),
}


def tree(top):
    # all that is in `top`: each path, and the bytes of each file
    out = {}
    for folder, folders, files in os.walk(top):
        for name in folders:
            out[os.path.relpath(os.path.join(folder, name), top).replace(os.sep, "/") + "/"] = None
        for name in files:
            path = os.path.join(folder, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, top).replace(os.sep, "/")] = handle.read()
    return out


class Case(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.home = os.path.join(self.top, "home")
        self.root = os.path.join(self.top, "work")
        os.mkdir(self.home)
        os.mkdir(self.root)
        moved = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME")
        env = {key: value for key, value in os.environ.items() if key not in moved}
        env.update(HOME=self.home, USERPROFILE=self.home, APPDATA=os.path.join(self.home, "AppData"))
        for patch in (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(install, "WINDOWS", False),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def run_it(self, *argv, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = install.main(list(argv))
        self.out, self.err = out.getvalue(), err.getvalue()
        self.assertEqual(got, code, self.out + self.err)
        return self.out

    def put_in(self, agent, *more, code=0):
        return self.run_it("--agent", agent, *more, code=code)

    def take_out(self, agent, *more, code=0):
        return self.run_it("uninstall", "--agent", agent, *more, code=code)

    def at(self, name, base=None):
        return os.path.join(base or self.home, *name.split("/"))

    def write(self, name, text, base=None):
        path = self.at(name, base)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        return path

    def read(self, name, base=None):
        with open(self.at(name, base), "rb") as handle:
            return handle.read().decode("utf-8")

    def load(self, name, base=None):
        return json.loads(self.read(name, base))

    def there(self, name, base=None):
        return os.path.exists(self.at(name, base))


class PlaceCase(Case):
    def check_places(self, table, base, *more):
        for agent, (skills, rules, hooks) in table.items():
            with self.subTest(agent=agent):
                before = tree(base)
                out = self.put_in(agent, *more)
                skill = skills + "/caveman-comments"
                self.assertEqual(self.read(skill + "/SKILL.md", base), self.read("skill/caveman-comments/SKILL.md", REPO))
                self.assertTrue(self.there(skill + "/scripts/caveman.py", base))
                self.assertTrue(self.there(skill + "/data/cmudict.dict", base))
                self.assertEqual(
                    self.load(skill + "/variant.json", base),
                    {"mode": "practical", "existing": "leave", "enforcement": "warn"},
                )
                if rules:
                    self.assertIn("Caveman Comments", self.read(rules, base))
                self.assertIn(self.at(hooks, base), out)
                self.assertIn("caveman.py", self.read(hooks, base))
                # each file that was made is named in what we print
                for name, data in tree(base).items():
                    if data is not None and name not in before:
                        self.assertIn(self.at(name, base), out)
                gone = self.take_out(agent, *more)
                self.assertIn("delete " + self.at(skill + "/SKILL.md", base), gone)
                self.assertEqual(tree(base), before)

    def test_user(self):
        self.check_places(USER, self.home)
        self.assertEqual(tree(self.root), {})

    def test_project(self):
        self.check_places(PROJECT, self.root, "--project", self.root)
        self.assertEqual(tree(self.home), {})

    def test_project_found_from_below(self):
        os.mkdir(os.path.join(self.root, ".git"))
        below = os.path.join(self.root, "a")
        os.mkdir(below)
        was = os.getcwd()
        os.chdir(below)
        try:
            self.put_in("claude", "--scope", "project")
        finally:
            os.chdir(was)
        self.assertTrue(self.there(".claude/rules/caveman-comments.md", self.root))
        self.assertFalse(self.there(".claude", below))

    def test_generic(self):
        for base, more in ((self.home, ()), (self.root, ("--project", self.root))):
            out = self.put_in("ollama", "--variant", "strict+preserve", *more)
            self.assertIn("No hooks here", out)
            text = self.read(".caveman-comments/SYSTEM.txt", base)
            self.assertIn("# Mode: strict", text)
            self.assertIn("so the old text is kept", text)
            self.assertEqual(
                self.read(".caveman-comments/Modelfile.system", base), 'SYSTEM """\n{}"""\n'.format(text))
            # a new pick makes new text
            self.put_in("generic", "--variant", "practical+leave", *more)
            self.assertIn("# Mode: practical", self.read(".caveman-comments/SYSTEM.txt", base))
            self.take_out("generic", *more)
            self.assertEqual(tree(base), {})

    def test_other_names(self):
        for name, folder in (("chatgpt", ".agents"), ("devin", ".config/devin")):
            self.put_in(name)
            self.assertTrue(self.there(folder + "/skills/caveman-comments/SKILL.md"))
            self.take_out(name)
        self.assertEqual(tree(self.home), {})

    def test_front_matter(self):
        for agent, head in (
            ("antigravity", "trigger: always_on"), ("windsurf", "trigger: always_on"),
            ("copilot", 'applyTo: "**"'), ("cursor", "alwaysApply: true"),
        ):
            self.put_in(agent, "--project", self.root)
            self.assertTrue(self.read(PROJECT[agent][1], self.root).startswith("---\n{}\n---\n".format(head)))
            self.take_out(agent, "--project", self.root)

    def test_user_rules_do_not_force_it_on(self):
        self.put_in("claude")
        self.assertIn("off by default", self.read(".claude/rules/caveman-comments.md"))
        self.put_in("claude", "--project", self.root)
        text = self.read(".claude/rules/caveman-comments.md", self.root)
        self.assertNotIn("off by default", text)
        # a file that may be shared has no path from this box in it
        self.assertNotIn(self.top, text)
        for name, data in tree(self.root).items():
            if data is not None and name != ".claude/settings.local.json":
                self.assertNotIn(self.top.encode(), data, name)

    def test_cursor_user_rules_are_shown(self):
        self.assertIn("paste this in its settings", self.put_in("cursor"))

    def test_dry_run(self):
        self.write(".claude/settings.json", '{"a": 1}\n')
        before = tree(self.home)
        out = self.put_in("claude", "--dry-run")
        self.assertIn("would create", out)
        self.assertIn("would change " + self.at(".claude/settings.json"), out)
        self.assertEqual(tree(self.home), before)
        self.put_in("claude")
        before = tree(self.home)
        out = self.take_out("claude", "--dry-run")
        self.assertIn("would delete", out)
        self.assertIn("would remove folder", out)
        self.assertEqual(tree(self.home), before)

    def test_bad_asks(self):
        for argv in (
            [], ["--agent", "vim"], ["--agent", "claude", "--variant", "loud+leave"],
            ["--agent", "claude", "--scope", "user", "--project", self.root],
            ["uninstall", "--agent", "claude", "--variant", "strict+leave"],
        ):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    install.main(argv)
                self.assertEqual(caught.exception.code, 2)
        self.put_in("claude", "--project", self.home, code=1)
        self.put_in("claude", "--project", os.path.join(self.root, "none"), code=1)
        self.put_in("claude", "--python", os.path.join(self.root, "none"), code=1)
        self.assertEqual(tree(self.home), {})


class VariantCase(Case):
    FILE = ".claude/skills/caveman-comments/variant.json"

    def test_all_six(self):
        for mode, existing in itertools.product(config.CHOICES["mode"], config.CHOICES["existing"]):
            self.put_in("claude", "--variant", mode + "+" + existing)
            self.assertEqual(
                self.load(self.FILE), {"mode": mode, "existing": existing, "enforcement": "warn"})

    def test_pick_stays(self):
        self.put_in("claude", "--variant", "strict+convert", "--strict-block")
        self.put_in("claude")
        want = {"mode": "strict", "existing": "convert", "enforcement": "strict"}
        self.assertEqual(self.load(self.FILE), want)
        self.assertIn("no file changed", self.out)
        self.put_in("claude", "--enforcement", "off")
        self.assertEqual(self.load(self.FILE), dict(want, enforcement="off"))

    def test_hand_change_stays(self):
        self.put_in("claude")
        self.write(self.FILE, '{"mode": "strict"}')
        self.put_in("claude")
        self.assertEqual(self.load(self.FILE)["mode"], "strict")
        self.take_out("claude")
        self.assertEqual(tree(self.home), {})

    def test_broken_pick_file(self):
        self.put_in("claude")
        self.write(self.FILE, "{mode")
        before = tree(self.home)
        self.put_in("claude", code=1)
        self.assertEqual(tree(self.home), before)
        self.take_out("claude")
        self.assertIn("changed by hand", self.out)
        self.assertEqual(self.read(self.FILE), "{mode")


# files you may have, each with things that must live on
MINE = {
    "claude": {"model": "x", "hooks": {"PostToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "mine"}]}], "Stop": []}},
    "codex": {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "mine"}]}]}},
    "gemini": {"theme": "dark", "hooks": {}},
    "windsurf": {"other": [1, 2.5, None, True]},
    "antigravity": {"mine": {"Stop": [{"type": "command", "command": "mine"}]}},
    "copilot": {"version": 1, "hooks": {"preToolUse": [{"type": "command", "bash": "mine"}]}},
    "cursor": {"version": 1, "hooks": {"sessionStart": [{"command": "mine"}]}},
}


class MergeCase(Case):
    def text(self, doc, indent=2):
        return json.dumps(doc, indent=indent) + "\n"

    def test_keep_yours_and_put_back(self):
        for agent in HOOKED:
            for indent in (2, 4, "\t"):
                with self.subTest(agent=agent, indent=indent):
                    name = USER[agent][2]
                    old = self.text(MINE[agent], indent)
                    self.write(name, old)
                    self.put_in(agent)
                    new = self.load(name)
                    for key, value in MINE[agent].items():
                        if key != "hooks":
                            self.assertEqual(new[key], value)
                    self.assertEqual(self.read(name).count('"mine"'), old.count('"mine"'))
                    self.assertIn("caveman.py", self.read(name))
                    self.take_out(agent)
                    self.assertEqual(self.read(name), old)
                    os.unlink(self.at(name))

    def test_no_double(self):
        for agent in HOOKED:
            with self.subTest(agent=agent):
                name = USER[agent][2]
                self.write(name, self.text(MINE[agent]))
                self.put_in(agent)
                once = tree(self.home)
                self.put_in(agent)
                self.assertEqual(tree(self.home), once)
                self.assertIn("no file changed", self.out)
                self.take_out(agent)

    def test_new_python_swaps_the_hooks(self):
        other = self.write("bin/python-two", "")
        self.put_in("claude")
        # the file can not run; the run check has its own tests
        with mock.patch.object(install, "_check_python"):
            self.put_in("claude", "--python", other)
        held = self.load(".claude/settings.json")["hooks"]
        for groups in held.values():
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0]["hooks"][0]["command"], other)

    def test_hook_of_yours_in_our_group(self):
        self.put_in("claude")
        doc = self.load(".claude/settings.json")
        doc["hooks"]["PostToolUse"][0]["hooks"].append({"type": "command", "command": "mine"})
        self.write(".claude/settings.json", self.text(doc))
        self.take_out("claude")
        self.assertEqual(
            self.load(".claude/settings.json"),
            {"hooks": {"PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "mine"}]}]}},
        )

    def test_changes_made_since_stay(self):
        self.put_in("cursor")
        doc = self.load(".cursor/hooks.json")
        doc["hooks"]["sessionStart"].append({"command": "mine"})
        self.write(".cursor/hooks.json", self.text(doc))
        self.take_out("cursor")
        self.assertEqual(
            self.load(".cursor/hooks.json"), {"version": 1, "hooks": {"sessionStart": [{"command": "mine"}]}})

    def test_look_of_the_file_stays(self):
        old = b'\xef\xbb\xbf{\r\n  "name": "\xc3\xa9"\r\n}'
        self.write(".claude/settings.json", old)
        self.put_in("claude")
        with open(self.at(".claude/settings.json"), "rb") as handle:
            new = handle.read()
        self.assertTrue(new.startswith(b"\xef\xbb\xbf{\r\n"))
        self.assertNotIn(b"\n", new.replace(b"\r\n", b""))
        self.take_out("claude")
        with open(self.at(".claude/settings.json"), "rb") as handle:
            self.assertEqual(handle.read(), old)

    def test_bad_config_means_no(self):
        bad = (
            "{", "", "[]", '{"a": 1, "a": 2}', '{"a": NaN}', '{"a": 1e999}', '// note\n{}',
            '{"a": 1,}', '{"hooks": []}', '{"hooks": {"SessionStart": {}}}',
        )
        for text in bad:
            with self.subTest(text=text):
                self.write(".claude/settings.json", text)
                before = tree(self.home)
                self.put_in("claude", code=1)
                self.assertEqual(tree(self.home), before)
                self.assertIn("nothing was changed", self.err)

    def test_bad_config_stops_the_way_out(self):
        self.put_in("claude")
        self.write(".claude/settings.json", "{")
        before = tree(self.home)
        self.take_out("claude", code=1)
        self.assertEqual(tree(self.home), before)

    def test_bad_config_we_did_not_touch(self):
        self.write(".claude/settings.json", "{")
        self.put_in("claude", "--no-hooks")
        self.take_out("claude")
        self.assertEqual(self.read(".claude/settings.json"), "{")
        self.assertFalse(self.there(".claude/skills"))

    def test_odd_version(self):
        self.write(".cursor/hooks.json", '{"version": 2}')
        self.put_in("cursor", code=1)

    def test_same_name_hook_we_did_not_put(self):
        self.write(".gemini/config/hooks.json", self.text(
            {"caveman-comments": {"Stop": [{"type": "command", "command": "mine"}]}}))
        before = tree(self.home)
        self.put_in("antigravity", code=1)
        self.assertEqual(tree(self.home), before)

    def test_off_switch_stays(self):
        self.put_in("antigravity")
        doc = self.load(".gemini/config/hooks.json")
        doc["caveman-comments"]["enabled"] = False
        self.write(".gemini/config/hooks.json", self.text(doc))
        self.put_in("antigravity")
        self.assertIs(self.load(".gemini/config/hooks.json")["caveman-comments"]["enabled"], False)


class PartCase(Case):
    # the marked part in `AGENTS.md` and `GEMINI.md`
    FILE = ".codex/AGENTS.md"

    def raw(self, name=FILE):
        with open(self.at(name), "rb") as handle:
            return handle.read()

    def test_put_back_byte_for_byte(self):
        for old in (b"", b"mine\n", b"mine", b"mine\n\n", b"a\r\nb\r\n", b"\xef\xbb\xbfmine\n", b"\n"):
            with self.subTest(old=old):
                self.write(self.FILE, old)
                self.put_in("codex")
                new = self.raw()
                self.assertTrue(new.startswith(old))
                self.assertIn(b"caveman-comments:begin", new)
                if b"\r\n" in old:
                    self.assertNotIn(b"\n", new.replace(b"\r\n", b""))
                self.put_in("codex")
                self.assertEqual(self.raw(), new)
                self.take_out("codex")
                self.assertEqual(self.raw(), old)

    def test_text_added_since_stays(self):
        self.write(self.FILE, "one\n")
        self.put_in("codex")
        with open(self.at(self.FILE), "ab") as handle:
            handle.write(b"two\n")
        self.take_out("codex")
        self.assertEqual(self.raw(), b"one\ntwo\n")

    def test_part_changed_by_hand(self):
        self.put_in("codex")
        changed = self.raw().replace(b"off by default", b"on by default")
        self.write(self.FILE, changed)
        self.put_in("codex", code=1)
        self.take_out("codex")
        self.assertIn("changed by hand", self.out)
        self.assertEqual(self.raw(), changed)

    def test_broken_marks(self):
        for text in (install.BEGIN + "\n", install.END + "\n", (install.BEGIN + "\n") * 2 + install.END + "\n"):
            with self.subTest(text=text):
                self.write(self.FILE, text)
                before = tree(self.home)
                self.put_in("codex", code=1)
                self.assertEqual(tree(self.home), before)

    def test_not_utf8(self):
        self.write(self.FILE, b"\xff\xfe")
        self.put_in("codex", code=1)
        self.assertEqual(self.raw(), b"\xff\xfe")

    def test_override_file(self):
        self.write(self.FILE, "plain\n")
        self.write(".codex/AGENTS.override.md", "over\n")
        self.put_in("codex")
        self.assertEqual(self.raw(), b"plain\n")
        self.assertIn(b"caveman-comments:begin", self.raw(".codex/AGENTS.override.md"))
        self.take_out("codex")
        self.assertEqual(self.raw(".codex/AGENTS.override.md"), b"over\n")

    def test_override_shows_up_later(self):
        self.write(self.FILE, "plain\n")
        self.put_in("codex")
        self.write(".codex/AGENTS.override.md", "over\n")
        self.put_in("codex")
        self.assertEqual(self.raw(), b"plain\n")
        self.take_out("codex")
        self.assertEqual(self.raw(".codex/AGENTS.override.md"), b"over\n")

    def test_too_long_for_the_host(self):
        self.write(self.FILE, "x" * 33000 + "\n")
        self.assertIn("over 32 KiB", self.put_in("codex"))

    def test_moved_home(self):
        moved = os.path.join(self.top, "codex-home")
        os.mkdir(moved)
        with mock.patch.dict(os.environ, CODEX_HOME=moved):
            out = self.put_in("codex")
        self.assertIn("hooks are not set up", out)
        self.assertTrue(os.path.isfile(os.path.join(moved, "AGENTS.md")))
        self.assertFalse(self.there(".codex"))
        # with no `CODEX_HOME` we would look in the wrong place, so say no
        before = tree(self.home)
        self.take_out("codex", code=1)
        self.assertEqual(tree(self.home), before)
        with mock.patch.dict(os.environ, CODEX_HOME=moved):
            self.take_out("codex")
        self.assertEqual((tree(self.home), tree(moved)), ({}, {}))

    def test_moved_copilot_home(self):
        moved = os.path.join(self.top, "pilot")
        with mock.patch.dict(os.environ, COPILOT_HOME=moved):
            self.put_in("copilot")
            self.assertTrue(os.path.isfile(os.path.join(moved, "instructions", "caveman-comments.instructions.md")))
            self.assertFalse(self.there(".copilot/hooks"))
            self.take_out("copilot")
        self.assertEqual(tree(self.home), {})
        self.assertFalse(os.path.exists(moved))


class OwnCase(Case):
    # files and trees that we made in whole, or so we think
    SKILL = ".claude/skills/caveman-comments"
    RULES = ".claude/rules/caveman-comments.md"

    def test_your_folder_is_left(self):
        self.write(self.SKILL + "/SKILL.md", "mine")
        before = tree(self.home)
        self.put_in("claude", code=1)
        self.assertEqual(tree(self.home), before)
        self.take_out("claude")
        self.assertIn("no record", self.out)
        self.assertEqual(tree(self.home), before)

    def test_your_rules_file_is_left(self):
        self.write(self.RULES, "mine")
        before = tree(self.home)
        self.put_in("claude", code=1)
        self.assertEqual(tree(self.home), before)
        self.take_out("claude")
        self.assertEqual(tree(self.home), before)

    def test_changed_skill_file(self):
        self.put_in("claude")
        self.write(self.SKILL + "/data/terms.txt", "mine\n")
        before = tree(self.home)
        self.put_in("claude", code=1)
        self.assertEqual(tree(self.home), before)
        self.take_out("claude")
        self.assertEqual(self.read(self.SKILL + "/data/terms.txt"), "mine\n")
        self.assertFalse(self.there(self.SKILL + "/SKILL.md"))

    def test_added_file_stays(self):
        self.put_in("claude")
        self.write(self.SKILL + "/mine.txt", "mine")
        self.write(".claude/mine.txt", "mine")
        self.take_out("claude")
        self.assertEqual(
            sorted(name for name, data in tree(self.home).items() if data is not None),
            [".claude/mine.txt", self.SKILL + "/mine.txt"],
        )

    def test_line_ends_do_not_count(self):
        self.put_in("claude")
        path = self.at(self.SKILL + "/SKILL.md")
        self.write(self.SKILL + "/SKILL.md", self.read(self.SKILL + "/SKILL.md").replace("\n", "\r\n"))
        self.put_in("claude")
        self.assertIn("no file changed", self.out)
        self.take_out("claude")
        self.assertFalse(os.path.exists(path))

    def test_old_file_of_ours_goes_on_upgrade(self):
        self.put_in("claude")
        record = self.load(self.SKILL + "/.install.json")
        self.write(self.SKILL + "/references/gone.md", "old\n")
        record["files"]["references/gone.md"] = install._digest(b"old\n")
        self.write(self.SKILL + "/.install.json", json.dumps(record))
        self.put_in("claude")
        self.assertFalse(self.there(self.SKILL + "/references/gone.md"))

    def test_bad_record(self):
        self.put_in("claude")
        good = self.load(self.SKILL + "/.install.json")
        for bad in (
            "{", "{}", json.dumps(dict(good, files={"../../../x": "0"})), json.dumps(dict(good, folders=1)),
            json.dumps(dict(good, agents={"claude": {"hooks": {"made": 1}}})),
        ):
            with self.subTest(bad=bad[:60]):
                self.write(self.SKILL + "/.install.json", bad)
                before = tree(self.home)
                self.take_out("claude", code=1)
                self.assertEqual(tree(self.home), before)

    def test_shared_folder(self):
        more = ("--project", self.root)
        skill = ".agents/skills/caveman-comments/SKILL.md"
        self.put_in("codex", *more)
        out = self.put_in("antigravity", "--variant", "strict+leave", *more)
        self.assertIn("also used by: codex", out)
        out = self.take_out("codex", *more)
        self.assertIn("also used by: antigravity", out)
        self.assertTrue(self.there(skill, self.root))
        self.assertFalse(self.there("AGENTS.md", self.root))
        self.assertTrue(self.there(".agents/hooks.json", self.root))
        self.take_out("antigravity", *more)
        self.assertEqual(tree(self.root), {})

    def test_take_out_what_is_not_there(self):
        for agent in install.AGENTS:
            self.take_out(agent)
            self.assertIn("no file changed", self.out)
        self.put_in("codex", "--project", self.root)
        before = tree(self.root)
        self.take_out("antigravity", "--project", self.root)
        self.assertEqual(tree(self.root), before)

    def test_no_hooks_and_no_rules(self):
        self.put_in("claude", "--no-hooks", "--no-rules")
        self.assertTrue(self.there(self.SKILL + "/SKILL.md"))
        self.assertFalse(self.there(self.RULES))
        self.assertFalse(self.there(".claude/settings.json"))
        self.take_out("claude")
        self.assertEqual(tree(self.home), {})

    def test_failed_write_is_put_back(self):
        self.write(".claude/settings.json", '{"a": 1}\n')
        before = {name: data for name, data in tree(self.home).items() if data is not None}
        real = os.replace

        def replace(src, dst):
            if dst.endswith("settings.json"):
                raise OSError("disk full")
            real(src, dst)

        with mock.patch.object(os, "replace", replace):
            self.put_in("claude", code=1)
        self.assertIn("put back", self.err)
        after = {name: data for name, data in tree(self.home).items() if data is not None}
        self.assertEqual(after, before)

    def test_read_only_config(self):
        path = self.write(".claude/settings.json", "{}\n")
        os.chmod(path, stat.S_IREAD)
        self.addCleanup(os.chmod, path, stat.S_IREAD | stat.S_IWRITE)
        before = tree(self.home)
        self.put_in("claude", code=1)
        self.assertEqual(tree(self.home), before)

    @unittest.skipIf(os.name == "nt", "no such file modes on `Windows`")
    def test_mode_stays(self):
        path = self.write(".claude/settings.json", "{}\n")
        os.chmod(path, 0o600)
        self.put_in("claude")
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)


class LinkCase(Case):
    def link(self, target, name, base=None):
        path = self.at(name, base)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            os.symlink(target, path, target_is_directory=os.path.isdir(target))
        except (OSError, NotImplementedError):
            self.skipTest("cannot make links here")
        return path

    def test_linked_config_at_home_stays_a_link(self):
        real = self.write("dots/settings.json", "{}\n")
        path = self.link(real, ".claude/settings.json")
        self.put_in("claude")
        self.assertTrue(os.path.islink(path))
        self.assertIn("caveman.py", self.read("dots/settings.json"))
        self.take_out("claude")
        self.assertTrue(os.path.islink(path))
        self.assertEqual(self.read("dots/settings.json"), "{}\n")

    def test_link_in_a_project(self):
        out = os.path.join(self.top, "out")
        os.mkdir(out)
        for name in (".claude", ".claude/skills", ".claude/settings.local.json"):
            with self.subTest(name=name):
                target = self.write("x.json", "{}", out) if name.endswith(".json") else out
                path = self.link(target, name, self.root)
                before = tree(out)
                self.put_in("claude", "--project", self.root, code=1)
                self.assertEqual(tree(out), before)
                os.remove(path)
                shutil.rmtree(os.path.join(self.root, ".claude"), ignore_errors=True)

    def test_linked_skill_folder(self):
        self.link(os.path.join(REPO, "skill", "caveman-comments"), ".claude/skills/caveman-comments")
        self.put_in("claude", code=1)
        self.take_out("claude", code=1)


class HookLineCase(Case):
    def lines(self, agent, windows):
        # each hook line or word list in the file, as the host would get it
        with mock.patch.object(install, "WINDOWS", windows):
            self.put_in(agent, "--project", self.root)
        found = []

        def walk(thing):
            if isinstance(thing, dict):
                if thing.get("type") == "command" or isinstance(thing.get("command"), str):
                    found.append(thing)
                    return
                thing = list(thing.values())
            if isinstance(thing, list):
                for item in thing:
                    walk(item)

        walk(self.load(PROJECT[agent][2], self.root))
        return found

    def script(self, agent):
        return os.path.join(self.root, *PROJECT[agent][0].split("/"), "caveman-comments", "scripts", "caveman.py")

    def test_claude_needs_no_shell(self):
        for hook in self.lines("claude", True):
            self.assertEqual(hook["command"], sys.executable)
            self.assertEqual(hook["args"][0], self.script("claude"))
            self.assertNotIn("--opt-in", hook["args"])

    def test_windows_shapes(self):
        script = self.script("antigravity")
        for hook in self.lines("antigravity", True):
            self.assertTrue(hook["command"].startswith('call "{}" "{}" hook '.format(sys.executable, script)))
        for hook in self.lines("copilot", True):
            self.assertNotIn("bash", hook)
            self.assertTrue(hook["powershell"].startswith("& '"))
        for hook in self.lines("cursor", True):
            self.assertTrue(hook["command"].startswith("& '"))

    def test_windows_hosts_with_no_known_shell(self):
        for agent in ("codex", "gemini", "windsurf"):
            with self.subTest(agent=agent):
                with mock.patch.object(install, "WINDOWS", True):
                    out = self.put_in(agent)
                    self.assertIn("Hooks are not set up", out)
                    self.assertFalse(self.there(USER[agent][2]))
                    self.take_out(agent)
                self.assertEqual(tree(self.home), {})

    def test_user_hooks_wait_to_be_asked(self):
        for agent in HOOKED:
            self.put_in(agent)
            self.assertIn("--opt-in", self.read(USER[agent][2]))

    @unittest.skipIf(os.name == "nt", "uses a POSIX shell")
    def test_lines_run(self):
        # put it in a path with blanks and quote marks, then run each hook as a host would
        self.root = os.path.join(self.top, "a b's $(x)")
        os.mkdir(self.root)
        env = dict(os.environ, CAVEMAN_STATE_DIR=os.path.join(self.top, "state"), PYTHONDONTWRITEBYTECODE="1")
        for agent in HOOKED:
            hooks = self.lines(agent, False)
            self.assertTrue(hooks, agent)
            for hook in hooks:
                line = hook.get("command") or hook["bash"]
                argv = [line, *hook["args"]] if "args" in hook else shlex.split(line)
                with self.subTest(agent=agent, argv=argv[3:]):
                    start = argv[3] == "session-start"
                    payload = json.dumps({"cwd": self.root, "session_id": agent + argv[3]})
                    done = subprocess.run(
                        argv, input=payload.encode(), capture_output=True, env=env, cwd=self.root, timeout=60)
                    self.assertEqual((done.returncode, done.stderr), (0, b""))
                    said = json.loads(done.stdout)
                    if start:
                        self.assertIn("Caveman Comments is on", json.dumps(said))
            self.take_out(agent, "--project", self.root)
        self.assertEqual(tree(self.root), {})

    def test_moved_project(self):
        self.put_in("claude", "--project", self.root)
        moved = os.path.join(self.top, "moved")
        os.rename(self.root, moved)
        self.take_out("claude", "--project", moved)
        self.assertEqual(tree(moved), {})


class CloneCase(Case):
    def test_from_a_clean_clone(self):
        clone = os.path.join(self.top, "clone")
        skip = shutil.ignore_patterns("__pycache__")
        shutil.copytree(os.path.join(REPO, "skill"), os.path.join(clone, "skill"), ignore=skip)
        shutil.copy(os.path.join(REPO, "install.py"), clone)
        script = os.path.join(clone, "install.py")

        def run(*argv):
            done = subprocess.run(
                [sys.executable, script, *argv], capture_output=True, text=True, cwd=self.top, timeout=60)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

        run("--agent", "claude")
        copy = self.at(".claude/skills/caveman-comments/scripts/caveman.py")
        self.write("a.py", "# set the count\ntotal = 0\n", self.root)
        done = subprocess.run(
            [sys.executable, copy, "--root", self.root, "check", "a.py"], capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        cache = ".claude/skills/caveman-comments/scripts/cave/__pycache__"
        # the run left no `.pyc` files. make some, as a tool of yours may; they must go too
        self.assertFalse(self.there(cache))
        self.assertTrue(compileall.compile_dir(os.path.dirname(self.at(cache)), quiet=2))
        self.assertTrue(self.there(cache))
        run("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), {})


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (__file__, os.path.join(REPO, "install.py")):
            with open(path, "rb") as handle:
                data = handle.read()
            self.assertIn(b"SPDX-License-Identifier: MIT", data[:100])
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                text = token.string
                if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text or text.startswith("#!"):
                    continue
                with self.subTest(file=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
