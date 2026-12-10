# SPDX-License-Identifier: MIT
# Put skill in, take it out, in fake home and fake project. Your stuff must stay as was.
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

import install  # noqa: E402

# agent: (skill folder, rule file) for project, then user.
PROJECT = {
    "antigravity": (".agents/skills", ".agents/rules/caveman-comments.md"),
    "claude": (".claude/skills", ".claude/rules/caveman-comments.md"),
    "copilot": (".github/skills", ".github/instructions/caveman-comments.instructions.md"),
    "codex": (".agents/skills", "AGENTS.md"),
    "cursor": (".cursor/skills", ".cursor/rules/caveman-comments.mdc"),
    "windsurf": (".devin/skills", ".devin/rules/caveman-comments.md"),
    "gemini": (".gemini/skills", "GEMINI.md"),
}
USER = {
    "antigravity": (".gemini/config/skills", ".gemini/config/rules/caveman-comments.md"),
    "claude": (".claude/skills", ".claude/rules/caveman-comments.md"),
    "copilot": (".copilot/skills", ".copilot/instructions/caveman-comments.instructions.md"),
    "codex": (".agents/skills", ".codex/AGENTS.md"),
    "cursor": (".cursor/skills", None),
    "windsurf": (".config/devin/skills", ".devin/rules/caveman-comments.md"),
    "gemini": (".gemini/skills", ".gemini/GEMINI.md"),
}


def tree(top):
    out = {}
    for folder, folders, names in os.walk(top):
        for name in folders:
            out[os.path.relpath(os.path.join(folder, name), top).replace(os.sep, "/") + "/"] = None
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, top).replace(os.sep, "/")] = handle.read()
    return out


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        top = os.path.realpath(temp.name)
        self.home, self.root = os.path.join(top, "home"), os.path.join(top, "work")
        os.mkdir(self.home)
        os.mkdir(self.root)
        env = {"HOME": self.home, "USERPROFILE": self.home}
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME"):
            os.environ.pop(name, None)

    def run_it(self, *argv, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(install.main(list(argv)), code, out.getvalue())
        return out.getvalue()

    def read(self, base, name):
        with open(os.path.join(base, *name.split("/")), "rb") as handle:
            return handle.read().decode("utf-8")

    def write(self, base, name, text):
        path = os.path.join(base, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(text.encode("utf-8"))


class PlaceCase(Case):
    def round_trip(self, table, base, *more):
        for agent, (skills, rule) in table.items():
            with self.subTest(agent=agent):
                self.run_it("--agent", agent, *more)
                skill = skills + "/caveman-comments"
                for name in ("SKILL.md", "references/style.md"):
                    self.assertEqual(self.read(base, skill + "/" + name),
                                     self.read(REPO, "skills/caveman-comments/" + name))
                if rule:
                    text = self.read(base, rule)
                    self.assertIn("Active rule", text)
                    self.assertIn("/SKILL.md", text)
                    # Rule alone must fence scope: comments yes, all else no.
                    for word in ("source-code comments", "chat replies", "docstrings", "commit messages",
                                 "error messages", "normal English", '"enabled": false'):
                        self.assertIn(word, " ".join(text.split()))
                self.run_it("uninstall", "--agent", agent, *more)
                self.assertEqual(tree(base), {})

    def test_user_is_default(self):
        self.round_trip(USER, self.home)
        self.assertEqual(tree(self.root), {})

    def test_project(self):
        self.round_trip(PROJECT, self.root, "--project", self.root)
        self.assertEqual(tree(self.home), {})

    def test_project_rule_has_no_local_path(self):
        self.run_it("--agent", "claude", "--project", self.root)
        text = self.read(self.root, ".claude/rules/caveman-comments.md")
        self.assertIn("`.claude/skills/caveman-comments/SKILL.md`", text)
        self.assertNotIn(self.root, text)

    def test_generic_holds_whole_skill(self):
        for name in ("generic", "ollama"):
            self.run_it("--agent", name)
            text = self.read(self.home, ".caveman-comments/SYSTEM.txt")
            self.assertIn("Scope follows **purpose**", text)
            self.assertIn("# Caveman style", text)
            self.assertNotIn("name: caveman-comments", text)
            self.assertEqual(self.read(self.home, ".caveman-comments/Modelfile.system"),
                             'SYSTEM """\n{}"""\n'.format(text))
            self.run_it("uninstall", "--agent", name)
            self.assertEqual(tree(self.home), {})

    def test_no_rules(self):
        self.run_it("--agent", "claude", "--no-rules")
        self.assertNotIn(".claude/rules/", tree(self.home))
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), {})


class CareCase(Case):
    def test_dry_run_changes_nothing(self):
        self.assertIn("would create", self.run_it("--agent", "claude", "--dry-run"))
        self.assertEqual(tree(self.home), {})

    def test_again_is_quiet(self):
        self.run_it("--agent", "claude")
        self.assertIn("no file changed", self.run_it("--agent", "claude"))

    def test_your_text_stays(self):
        for old in ("# Mine\n", "# Mine", "# Mine\r\n", ""):
            with self.subTest(old=old):
                self.write(self.root, "AGENTS.md", old)
                self.run_it("--agent", "codex", "--project", self.root)
                self.assertTrue(self.read(self.root, "AGENTS.md").startswith(old))
                self.run_it("uninstall", "--agent", "codex", "--project", self.root)
                self.assertEqual(tree(self.root), {"AGENTS.md": old.encode()})

    def test_hand_edit_is_not_lost(self):
        self.run_it("--agent", "claude")
        self.write(self.home, ".claude/skills/caveman-comments/SKILL.md", "mine\n")
        self.run_it("--agent", "claude", code=1)
        self.assertIn("changed by hand", self.run_it("uninstall", "--agent", "claude"))
        self.assertEqual(self.read(self.home, ".claude/skills/caveman-comments/SKILL.md"), "mine\n")

    def test_not_ours_folder_is_a_no(self):
        self.write(self.home, ".claude/skills/caveman-comments/SKILL.md", "mine\n")
        before = tree(self.home)
        self.run_it("--agent", "claude", code=1)
        self.assertEqual(tree(self.home), before)

    def test_shared_folder_leaves_with_last(self):
        self.run_it("--agent", "codex", "--project", self.root)
        self.run_it("--agent", "antigravity", "--project", self.root)
        self.run_it("uninstall", "--agent", "codex", "--project", self.root)
        self.assertIn(".agents/skills/caveman-comments/SKILL.md", tree(self.root))
        self.run_it("uninstall", "--agent", "antigravity", "--project", self.root)
        self.assertEqual(tree(self.root), {})

    def test_old_hook_build_is_a_no(self):
        self.run_it("--agent", "claude")
        name = ".claude/skills/caveman-comments/.install.json"
        record = json.loads(self.read(self.home, name))
        record["agents"]["claude"]["hooks"] = {}
        self.write(self.home, name, json.dumps(record))
        self.assertIn("older build", self.run_it("--agent", "claude", code=1))

    def test_failed_write_puts_all_back(self):
        real, calls = install._set, []

        def broken(path, data):
            calls.append(path)
            if len(calls) == 3:
                raise OSError("disk full")
            real(path, data)

        with mock.patch.object(install, "_set", broken):
            self.run_it("--agent", "claude", code=1)
        self.assertEqual([n for n, d in tree(self.home).items() if d is not None], [])

    @unittest.skipIf(os.name == "nt", "no links here")
    def test_project_link_is_a_no(self):
        os.symlink(self.home, os.path.join(self.root, ".claude"))
        self.run_it("--agent", "claude", "--project", self.root, code=1)
        self.assertEqual(tree(self.home), {})

    def test_bad_asks(self):
        for argv in ([], ["--agent", "vim"], ["--agent", "claude", "--scope", "user", "--project", self.root],
                     ["uninstall", "--agent", "claude", "--no-rules"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    install.main(argv)
        self.run_it("--agent", "claude", "--project", self.home, code=1)
        self.assertEqual(tree(self.home), {})


if __name__ == "__main__":
    unittest.main()
