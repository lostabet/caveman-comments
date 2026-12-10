# SPDX-License-Identifier: MIT
# `install.py` is spare way in, next to `npx skills add`. Check help says so, check it
# will not stomp on skill it did not put, and check take-out of old run leaves your stuff.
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

NPX = "npx skills add lostabet/caveman-comments"
SKILL = ".claude/skills/caveman-comments"
OLD_PART = install.BEGIN + "\nOld always-on rule from an earlier install.py.\n" + install.END + "\n"

# Files that were there first and are not ours. All must stay as they were.
THEIRS = {
    ".claude/settings.json": '{"theme": "dark"}\n',
    ".claude/rules/mine.md": "# My own rule\n",
    ".claude/skills/other-skill/SKILL.md": "---\nname: other-skill\n---\nMine.\n",
    ".codex/AGENTS.md": "# My Codex notes\n",
    ".codex/config.toml": 'model = "x"\n',
    ".gemini/GEMINI.md": "# My Gemini notes\n",
    ".gemini/settings.json": "{}\n",
    ".copilot/instructions/mine.instructions.md": "Be kind.\n",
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
        patch = mock.patch.dict(os.environ, {"HOME": self.home, "USERPROFILE": self.home})
        patch.start()
        self.addCleanup(patch.stop)
        for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME"):
            os.environ.pop(name, None)

    def run_it(self, *argv, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            self.assertEqual(install.main(list(argv)), code, out.getvalue())
        return " ".join(out.getvalue().split())

    def read(self, base, name):
        with open(os.path.join(base, *name.split("/")), "rb") as handle:
            return handle.read().decode("utf-8")

    def write(self, base, name, text):
        path = os.path.join(base, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(text.encode("utf-8"))

    def npx_copy(self, base, folder):
        # Stand-in for a copy that some other tool put there: the real skill, no list from us.
        for name in ("SKILL.md", "references/style.md"):
            self.write(base, folder + "/" + name, self.read(REPO, "skills/caveman-comments/" + name))


class HelpCase(Case):
    def help_text(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as done:
            install.main(["--help"])
        self.assertEqual(done.exception.code, 0)
        return " ".join(out.getvalue().split())

    def test_npx_is_the_main_way(self):
        text = self.help_text()
        self.assertIn("Recommended: " + NPX, text)
        self.assertIn("optional alternative", text)
        self.assertNotIn("obsolete", text.lower())
        self.assertNotIn("deprecated", text.lower())

    def test_says_when_to_pick_install_py(self):
        text = self.help_text()
        for words in ("offline", "without Node.js", "always-on rule", "Modelfile", "Ollama"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_says_how_to_switch(self):
        text = self.help_text()
        self.assertIn("install.py uninstall", text)
        self.assertIn(".install.json", text)

    def test_copies_from_skills_folder(self):
        self.assertEqual(os.path.realpath(install.SOURCE),
                         os.path.realpath(os.path.join(REPO, "skills", "caveman-comments")))
        self.assertFalse(os.path.exists(os.path.join(REPO, "skill")))


class NextToNpxCase(Case):
    def test_npx_copy_in_same_spot_is_left_alone(self):
        self.npx_copy(self.home, SKILL)
        before = tree(self.home)
        out = self.run_it("--agent", "claude", code=1)
        self.assertIn("this tool did not put it", out)
        self.assertIn(NPX, out)
        self.assertIn("nothing was changed", out)
        self.assertEqual(tree(self.home), before)
        out = self.run_it("uninstall", "--agent", "claude")
        self.assertIn("no record says this tool put it there", out)
        self.assertIn(NPX, out)
        self.assertEqual(tree(self.home), before)

    def test_npx_copy_in_project_is_left_alone(self):
        self.npx_copy(self.root, ".agents/skills/caveman-comments")
        before = tree(self.root)
        for agent in ("codex", "antigravity"):
            with self.subTest(agent=agent):
                self.run_it("--agent", agent, "--project", self.root, code=1)
                self.run_it("uninstall", "--agent", agent, "--project", self.root)
                self.assertEqual(tree(self.root), before)

    @unittest.skipIf(os.name == "nt", "no links here")
    def test_linked_skill_is_left_alone(self):
        # Some tools link each host's skill folder to one shared copy.
        self.npx_copy(self.home, ".agents/skills/caveman-comments")
        os.makedirs(os.path.join(self.home, ".claude", "skills"))
        os.symlink(os.path.join(self.home, ".agents", "skills", "caveman-comments"),
                   os.path.join(self.home, ".claude", "skills", "caveman-comments"))
        before = tree(self.home)
        out = self.run_it("--agent", "claude", code=1)
        self.assertIn("is a link", out)
        self.assertIn(NPX, out)
        self.run_it("uninstall", "--agent", "claude", code=1)
        self.assertEqual(tree(self.home), before)
        self.assertTrue(os.path.islink(os.path.join(self.home, ".claude", "skills", "caveman-comments")))

    def test_twin_copy_is_named(self):
        self.npx_copy(self.home, ".agents/skills/caveman-comments")
        before = tree(self.home)
        out = self.run_it("--agent", "claude")
        self.assertIn(os.path.join(self.home, ".agents", "skills", "caveman-comments") + " also holds", out)
        self.assertIn(NPX, out)
        self.assertIn("load the skill twice", out)
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), before)

    def test_twin_note_in_project(self):
        self.npx_copy(self.root, ".agents/skills/caveman-comments")
        out = self.run_it("--agent", "claude", "--project", self.root, "--dry-run")
        self.assertIn("also holds a caveman-comments skill", out)
        self.assertIn(os.path.join(".agents", "skills", "caveman-comments"), out)

    def test_no_twin_note_for_own_copies(self):
        self.run_it("--agent", "claude")
        out = self.run_it("--agent", "cursor")
        self.assertNotIn("also holds", out)
        self.assertNotIn("also holds", self.run_it("--agent", "claude"))
        self.run_it("uninstall", "--agent", "claude")
        self.run_it("uninstall", "--agent", "cursor")
        self.assertEqual(tree(self.home), {})

    def test_no_twin_note_when_alone(self):
        self.assertNotIn("also holds", self.run_it("--agent", "claude"))


class OldRunCase(Case):
    # A run of an older install.py: its skill text, rule text and files differ from now.

    def record_path(self, folder=SKILL):
        return os.path.join(self.home, *folder.split("/"), install.RECORD)

    def load(self, folder=SKILL):
        with open(self.record_path(folder), encoding="utf-8") as handle:
            return json.load(handle)

    def save(self, record, folder=SKILL):
        with open(self.record_path(folder), "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record, indent=1, sort_keys=True) + "\n")

    def age(self, folder=SKILL):
        # Turn a fresh install into what an older build would have left.
        record = self.load(folder)
        for name in ("SKILL.md", "references/style.md", "references/gone.md"):
            text = "Older text of {}.\n".format(name)
            self.write(self.home, folder + "/" + name, text)
            record["files"][name] = install._digest(text.encode("utf-8"))
        self.save(record, folder)
        return record

    def age_claude_rule(self):
        record = self.age()
        self.write(self.home, ".claude/rules/caveman-comments.md", "Older always-on rule.\n")
        record["agents"]["claude"]["own"]["caveman-comments.md"] = install._digest(b"Older always-on rule.\n")
        self.save(record)

    def age_block(self, agent, folder, rel):
        record = self.load(folder)
        mine = THEIRS[rel]
        self.write(self.home, rel, mine + "\n" + OLD_PART)
        name = os.path.basename(rel)
        record["agents"][agent]["block"][name] = {"digest": install._part_digest(OLD_PART), "pad": 1,
                                                 "made": False}
        self.save(record, folder)

    def put_theirs(self):
        for name, text in THEIRS.items():
            self.write(self.home, name, text)
        return tree(self.home)

    def test_old_run_comes_out_clean(self):
        before = self.put_theirs()
        self.run_it("--agent", "claude")
        self.age_claude_rule()
        out = self.run_it("uninstall", "--agent", "claude")
        self.assertNotIn("note: left", out)
        self.assertEqual(tree(self.home), before)

    def test_old_blocks_come_out_clean(self):
        before = self.put_theirs()
        for agent, folder, rel in (("codex", ".agents/skills/caveman-comments", ".codex/AGENTS.md"),
                                   ("gemini", ".gemini/skills/caveman-comments", ".gemini/GEMINI.md")):
            with self.subTest(agent=agent):
                self.run_it("--agent", agent)
                self.assertIn(install.BEGIN, self.read(self.home, rel))
                self.age(folder)
                self.age_block(agent, folder, rel)
                out = self.run_it("uninstall", "--agent", agent)
                self.assertNotIn("note: left", out)
                self.assertEqual(self.read(self.home, rel), THEIRS[rel])
        self.assertEqual(tree(self.home), before)

    def test_old_run_upgrades_then_comes_out(self):
        before = self.put_theirs()
        self.run_it("--agent", "claude")
        self.age_claude_rule()
        out = self.run_it("--agent", "claude")
        self.assertIn("delete " + os.path.join(self.home, *SKILL.split("/"), "references", "gone.md"), out)
        self.assertEqual(self.read(self.home, SKILL + "/SKILL.md"),
                         self.read(REPO, "skills/caveman-comments/SKILL.md"))
        self.assertNotIn("Older", self.read(self.home, ".claude/rules/caveman-comments.md"))
        self.assertNotIn("references/gone.md", self.load()["files"])
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), before)

    def test_every_agent_leaves_your_config(self):
        before = self.put_theirs()
        agents = list(install.AGENTS)
        for agent in agents:
            self.run_it("--agent", agent)
        self.assertNotEqual(tree(self.home), before)
        for agent in reversed(agents):
            self.run_it("uninstall", "--agent", agent)
        self.assertEqual(tree(self.home), before)
        found = [k for k in tree(self.home) if k.endswith(install.RECORD) or "caveman-comments" in k]
        self.assertEqual(found, [])

    def test_switch_to_npx_leaves_one_copy(self):
        # Take out the install.py copy, then let the other tool put its own.
        before = self.put_theirs()
        self.run_it("--agent", "claude")
        self.run_it("uninstall", "--agent", "claude")
        self.assertEqual(tree(self.home), before)
        self.npx_copy(self.home, SKILL)
        skills = [k for k in tree(self.home) if k.endswith("caveman-comments/SKILL.md")]
        self.assertEqual(skills, [SKILL + "/SKILL.md"])
        self.assertFalse(os.path.exists(self.record_path()))

    def test_hand_edit_in_old_run_is_kept(self):
        self.put_theirs()
        self.run_it("--agent", "claude")
        self.age_claude_rule()
        self.write(self.home, SKILL + "/SKILL.md", "My edit.\n")
        out = self.run_it("uninstall", "--agent", "claude")
        self.assertIn("changed by hand", out)
        self.assertEqual(self.read(self.home, SKILL + "/SKILL.md"), "My edit.\n")
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "rules", "caveman-comments.md")))
        for name, text in THEIRS.items():
            self.assertEqual(self.read(self.home, name), text)


if __name__ == "__main__":
    unittest.main()
