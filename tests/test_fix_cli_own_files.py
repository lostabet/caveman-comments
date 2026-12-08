# SPDX-License-Identifier: MIT
# the tool must leave no `.pyc` files, must pass by its own spot, and must say its build
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from tests import lexkit  # noqa: F401  puts `cave` on the path
import cave
from cave import repo, survey

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "skill", "caveman-comments")
BAD = "# initialize the counter\ntotal = 0\n"


class Case(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        home = os.path.join(self.top, "home")
        os.mkdir(self.root)
        os.mkdir(home)
        # drop what would hide a `.pyc` write
        self.env = {
            key: value for key, value in os.environ.items()
            if key not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")
        }
        self.env.update(HOME=home, USERPROFILE=home, CAVEMAN_STATE_DIR=os.path.join(self.top, "state"))

    def put(self, name, text=BAD):
        path = os.path.join(self.root, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def python(self, *argv, feed=""):
        return subprocess.run(
            [sys.executable, *argv], cwd=self.root, env=self.env, input=feed,
            capture_output=True, text=True, timeout=60,
        )

    def install(self, agent):
        done = self.python(os.path.join(REPO, "install.py"), "--agent", agent, "--project", self.root)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def copy(self, where):
        # put there by hand, with no list from `install.py`
        there = os.path.join(self.root, *where.split("/"))
        shutil.copytree(SKILL, there, ignore=shutil.ignore_patterns("__pycache__"))
        return there

    def tool(self, skill, *argv, feed=""):
        return self.python(os.path.join(skill, "scripts", "caveman.py"), *argv, feed=feed)

    def scanned(self, skill, *paths):
        done = self.tool(skill, "scan", *paths)
        self.assertEqual(done.returncode, 0, done.stderr)
        doc = json.loads(done.stdout)
        return [one["file"] for one in doc["files"]], doc["skipped"]

    def caches(self):
        return [folder for folder, _, _ in os.walk(self.root) if os.path.basename(folder) == "__pycache__"]


class NoBytecodeCase(Case):
    def test_hook_and_verbs_leave_none(self):
        self.install("claude")
        skill = os.path.join(self.root, ".claude", "skills", "caveman-comments")
        self.put("a.py")
        feed = json.dumps({"session_id": "one", "source": "startup", "cwd": self.root})
        done = self.tool(skill, "hook", "session-start", "--host", "claude", feed=feed)
        self.assertEqual(done.returncode, 0, done.stderr)
        # the hook did its job, so all it needs was read in
        self.assertIn("Caveman Comments is on", done.stdout)
        self.assertEqual(self.caches(), [])
        for argv, code in ((("status",), 0), (("scan", "."), 0), (("check", "."), 1), (("--version",), 0)):
            with self.subTest(argv=argv):
                done = self.tool(skill, *argv)
                self.assertEqual(done.returncode, code, done.stderr)
                self.assertEqual(self.caches(), [])


class OwnFolderCase(Case):
    def passes_by(self, skill, where):
        self.put("a.py")
        files, skipped = self.scanned(skill, ".")
        self.assertEqual((files, skipped), (["a.py"], []))
        done = self.tool(skill, "check", ".")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("a.py:1:", done.stdout)
        self.assertNotIn(where, done.stdout + done.stderr)

    def test_claude_install(self):
        self.install("claude")
        where = ".claude/skills/caveman-comments"
        self.passes_by(os.path.join(self.root, *where.split("/")), where)

    def test_codex_install(self):
        self.install("codex")
        where = ".agents/skills/caveman-comments"
        self.passes_by(os.path.join(self.root, *where.split("/")), where)

    def test_generic_install(self):
        # this one has no `skills` in its path, so the list from `install.py` tells
        self.install("generic")
        where = ".caveman-comments/caveman-comments"
        self.passes_by(os.path.join(self.root, *where.split("/")), where)

    def test_copy_by_hand(self):
        where = ".agents/skills/caveman-comments"
        self.passes_by(self.copy(where), where)

    def test_asked_for_by_name(self):
        where = ".claude/skills/caveman-comments"
        skill = self.copy(where)
        asked = [where, where + "/scripts", where + "/scripts/caveman.py"]
        files, skipped = self.scanned(skill, *asked)
        self.assertEqual(files, [])
        self.assertEqual([one["file"] for one in skipped], asked)
        self.assertEqual({one["why"] for one in skipped}, {"in the folder of this skill"})
        done = self.tool(skill, "check", *asked)
        self.assertEqual((done.returncode, done.stdout), (0, ""), done.stderr)
        self.assertIn("0 files checked, 3 skipped", done.stderr)

    def test_root_in_the_own_folder(self):
        skill = self.copy(".claude/skills/caveman-comments")
        files, skipped = self.scanned(skill, "--root", os.path.join(skill, "scripts"), ".")
        self.assertEqual(files, [])
        self.assertEqual(len(skipped), 1)

    def test_other_skills_are_checked(self):
        skill = self.copy(".claude/skills/caveman-comments")
        self.put(".claude/skills/other/b.py")
        files, _ = self.scanned(skill, ".")
        self.assertEqual(files, [".claude/skills/other/b.py"])

    def test_source_clone_is_checked(self):
        # laid out as in this code base: `skill/` here is source, not put there for use
        skill = self.copy("skill/caveman-comments")
        for path in (".", "skill"):
            with self.subTest(path=path):
                files, skipped = self.scanned(skill, path)
                self.assertIn("skill/caveman-comments/scripts/caveman.py", files)
                self.assertIn("skill/caveman-comments/scripts/cave/words.py", files)
                self.assertEqual(skipped, [])


class VersionCase(Case):
    def test_version(self):
        self.assertEqual(cave.__version__, "0.1.0")
        done = self.tool(SKILL, "--version")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "caveman-comments 0.1.0\n")


class OwnWordsCase(unittest.TestCase):
    def test_all_py_notes_are_strict(self):
        seen = []
        for folder, folders, names in os.walk(REPO):
            folders[:] = sorted(f for f in folders if not f.startswith(".") and f.lower() not in repo._SKIP)
            for name in sorted(names):
                if not name.endswith(".py"):
                    continue
                path = os.path.join(folder, name)
                short = os.path.relpath(path, REPO).replace(os.sep, "/")
                seen.append(short)
                with open(path, "rb") as handle:
                    data = handle.read()
                for note in survey.look(short, data, "strict").notes:
                    with self.subTest(file=short, line=note.line):
                        self.assertEqual(list(note.bad), [])
        # make sure the walk did find the code
        for name in ("install.py", "skill/caveman-comments/scripts/caveman.py", "tests/lexkit.py"):
            self.assertIn(name, seen)


if __name__ == "__main__":
    unittest.main()
