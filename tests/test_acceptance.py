# SPDX-License-Identifier: MIT
# Act like new user: copy repo bits to clean spot, run `install.py` for real, take it out again.
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class CleanCloneCase(unittest.TestCase):
    def test_in_and_out(self):
        with tempfile.TemporaryDirectory() as top:
            clone, work, home = (os.path.join(top, name) for name in ("clone", "work", "home"))
            os.makedirs(work)
            os.makedirs(home)
            shutil.copytree(os.path.join(REPO, "skills"), os.path.join(clone, "skills"))
            shutil.copy(os.path.join(REPO, "install.py"), clone)
            env = dict(os.environ, HOME=home, USERPROFILE=home, PYTHONDONTWRITEBYTECODE="1")

            def run(*argv):
                done = subprocess.run(
                    [sys.executable, os.path.join(clone, "install.py"), *argv, "--agent", "claude", "--project", work],
                    env=env, capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 0, done.stderr)

            run("install")
            with open(os.path.join(work, ".claude", "rules", "caveman-comments.md"), encoding="utf-8") as handle:
                rule = " ".join(handle.read().split())
            self.assertIn("whenever you write or change source-code comments", rule)
            self.assertIn("chat replies", rule)
            self.assertIn("in normal English", rule)
            self.assertTrue(os.path.isfile(os.path.join(work, ".claude", "skills", "caveman-comments", "SKILL.md")))
            run("uninstall")
            self.assertEqual(os.listdir(work), [])
            self.assertEqual(os.listdir(home), [])


if __name__ == "__main__":
    unittest.main()
