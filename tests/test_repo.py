# SPDX-License-Identifier: MIT
import glob
import io
import os
import shutil
import socket
import stat
import subprocess
import tempfile
import tokenize
import types
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
from cave import repo, words
from cave.model import Refused

TEXT = b"# a note\nx = 1\n"
NEW = b"# new note\nx = 1\n"
GIT = shutil.which("git")


class RepoCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        self.top = os.path.realpath(hold.name)
        self.root = os.path.join(self.top, "root")
        os.mkdir(self.root)
        # keep the true home and its `git` set up out of the tests
        env = mock.patch.dict(os.environ, {
            "HOME": self.top,
            "XDG_CONFIG_HOME": self.top,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": self.top,
        })
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("GIT_CONFIG_GLOBAL", None)

    def path(self, name):
        return os.path.join(self.root, *name.split("/"))

    def put(self, name, data=TEXT):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)
        return path

    def get(self, path):
        with open(path, "rb") as handle:
            return handle.read()

    def no(self, name, why, root=None):
        # both doors must say no, and the file must stay as it was
        root = root or self.root
        with self.assertRaisesRegex(Refused, why):
            repo.read(root, name)
        with self.assertRaisesRegex(Refused, why):
            repo.write(root, name, TEXT, NEW)

    def yes(self, name, root=None):
        root = root or self.root
        self.assertEqual(repo.read(root, name), TEXT)
        repo.write(root, name, TEXT, NEW)
        self.assertEqual(repo.read(root, name), NEW)


class PlainCase(RepoCase):
    def test_read_and_write(self):
        self.put("a.py")
        self.yes("a.py")

    def test_deep_and_dot_paths(self):
        self.put("a/b/c.py")
        for name in ("a/b/c.py", "./a/b/c.py", "a//b/./c.py", self.path("a/b/c.py")):
            with self.subTest(name=name):
                self.assertEqual(repo.read(self.root, name), TEXT)

    def test_root_may_be_a_link(self):
        self.put("a.py")
        link = os.path.join(self.top, "link")
        os.symlink(self.root, link)
        self.assertEqual(repo.read(link, "a.py"), TEXT)
        self.assertEqual(repo.read(link, os.path.join(link, "a.py")), TEXT)
        self.assertEqual(repo.read(link, self.path("a.py")), TEXT)

    def test_script_with_no_end_part(self):
        self.put("run", b"#!/bin/sh\necho hi\n")
        self.assertTrue(repo.read(self.root, "run"))

    def test_bom_and_crlf_stay(self):
        data = b"\xef\xbb\xbf# a note\r\nx = 1\r\n"
        path = self.put("a.py", data)
        self.assertEqual(repo.read(self.root, "a.py"), data)
        repo.write(self.root, "a.py", data, data.replace(b"a note", b"my note"))
        self.assertEqual(self.get(path), data.replace(b"a note", b"my note"))

    def test_missing(self):
        # each `os` words this its own way
        said = "No such file|cannot find"
        self.no("gone.py", said)
        self.no("gone/a.py", said)
        self.assertFalse(os.path.exists(self.path("gone.py")))

    def test_bad_root(self):
        self.put("a.py")
        self.no("a.py", "not a folder", root=self.path("a.py"))
        self.no("a.py", "not a folder", root=os.path.join(self.top, "gone"))

    def test_unknown_or_unsure_text(self):
        for name, data, why in (
            ("a.txt", TEXT, "unknown language"),
            ("a", TEXT, "unknown language"),
            ("a.py", b"x = (\n", "cannot be lexed"),
            ("b.py", b"# \xff\n", "UTF-8"),
        ):
            with self.subTest(name=name):
                self.put(name, data)
                with self.assertRaisesRegex(Refused, why):
                    repo.read(self.root, name)


class TraversalCase(RepoCase):
    def setUp(self):
        super().setUp()
        self.outside = os.path.join(self.top, "out.py")
        with open(self.outside, "wb") as handle:
            handle.write(TEXT)

    def tearDown(self):
        self.assertEqual(self.get(self.outside), TEXT)

    def test_dots(self):
        self.put("a/b.py")
        for name in ("../out.py", "a/../../out.py", "a/../a/b.py", self.root + "/../out.py"):
            with self.subTest(name=name):
                self.no(name, "not allowed")

    def test_absolute_outside(self):
        self.no(self.outside, "outside the root")
        os.mkdir(self.root + "-more")
        self.no(self.root + "-more/a.py", "outside the root")

    def test_not_a_file_name(self):
        self.put("a.py")
        for name in ("", ".", "a.py/", "a.py/."):
            with self.subTest(name=name):
                self.no(name, "not a file name")
        self.no("a.py\0", "bad path")
        self.no(b"a.py", "bad path")


class LinkCase(RepoCase):
    def both(self):
        # run with the tight walk, and with the plain walk
        for held in sorted({repo._AT, False}):
            with self.subTest(held=held), mock.patch.object(repo, "_AT", held):
                yield held

    def test_file_link(self):
        real = self.put("real.py")
        os.symlink(real, self.path("a.py"))
        for _ in self.both():
            self.no("a.py", "is a link")
        self.assertTrue(os.path.islink(self.path("a.py")))
        self.assertEqual(self.get(real), TEXT)

    def test_dead_link(self):
        os.symlink("gone.py", self.path("a.py"))
        self.no("a.py", "is a link")

    def test_folder_link_at_each_depth(self):
        real = self.put("real/b/c.py")
        os.symlink(self.path("real"), self.path("first"))
        os.symlink(self.path("real/b"), self.path("real/second"))
        for _ in self.both():
            for name in ("first/b/c.py", "real/second/c.py"):
                self.no(name, "link is in the path")
        self.assertEqual(self.get(real), TEXT)

    def test_link_out_of_the_root(self):
        away = os.path.join(self.top, "away")
        os.mkdir(away)
        with open(os.path.join(away, "a.py"), "wb") as handle:
            handle.write(TEXT)
        os.symlink(away, self.path("d"))
        self.no("d/a.py", "link is in the path")

    def test_hard_link(self):
        real = os.path.join(self.top, "out.py")
        with open(real, "wb") as handle:
            handle.write(TEXT)
        os.link(real, self.path("a.py"))
        self.no("a.py", "hard link")

    def test_plain_walk_works(self):
        self.put("a/b.py")
        with mock.patch.object(repo, "_AT", False):
            self.yes("a/b.py")
        self.assertEqual(os.listdir(self.path("a")), ["b.py"])


class KindCase(RepoCase):
    def test_folder(self):
        os.mkdir(self.path("a.py"))
        self.no("a.py", "not a regular file")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "no pipes here")
    def test_pipe_does_not_hang(self):
        os.mkfifo(self.path("a.py"))
        self.no("a.py", "not a regular file")

    @unittest.skipUnless(hasattr(socket, "AF_UNIX"), "no such socket here")
    def test_socket(self):
        with socket.socket(socket.AF_UNIX) as sock:
            try:
                sock.bind(self.path("a.py"))
            except OSError as error:
                self.skipTest(str(error))
            self.no("a.py", "not a regular file")

    def test_file_used_as_folder(self):
        self.put("a.py")
        self.no("a.py/b.py", "non folder")


class SizeCase(RepoCase):
    def fill(self, size):
        return b"#" + b"a" * (size - 2) + b"\n"

    def test_at_the_limit(self):
        self.assertEqual(repo.LIMIT, 1048576)
        data = self.fill(repo.LIMIT)
        self.put("a.py", data)
        self.assertEqual(repo.read(self.root, "a.py"), data)

    def test_past_the_limit(self):
        self.put("a.py", self.fill(repo.LIMIT + 1))
        self.no("a.py", "larger than 1 MiB")

    def test_new_text_past_the_limit(self):
        path = self.put("a.py")
        with self.assertRaisesRegex(Refused, "larger than 1 MiB"):
            repo.write(self.root, "a.py", TEXT, self.fill(repo.LIMIT + 1))
        self.assertEqual(self.get(path), TEXT)


class FolderCase(RepoCase):
    def test_skipped_folders(self):
        for name in ("node_modules/a.py", "vendor/a.py", "third_party/x/a.py", "build/a.py",
                     "dist/a.py", "src/target/a.py", "Build/a.py", ".venv/lib/a.py",
                     "__pycache__/a.py", ".git/hooks/a.py", ".caveman/a.py"):
            with self.subTest(name=name):
                self.put(name)
                self.no(name, "vendored, build or tool folder")
                self.no(self.path(name), "vendored, build or tool folder")

    def test_git_pointer_file(self):
        self.put(".git", b"gitdir: x\n")
        self.no(".git", "vendored, build or tool folder")

    def test_near_names_are_fine(self):
        # a file may bear the name of such a place, and so may part of a name
        for name in ("build.py", "builder/a.py", "my-dist/a.py", ".github/a.py"):
            with self.subTest(name=name):
                self.put(name)
                self.yes(name)


class MadeCase(RepoCase):
    def test_marked(self):
        for name, data in (
            ("a.py", b"# @generated\nx = 1\n"),
            ("b.py", b"#!/usr/bin/env python\n# Code generated by `protoc`. DO NOT EDIT.\n"),
            ("c.js", b"// @generated\nlet a = 1;\n"),
            ("d.js", b"/* This file is automatically generated. */\n"),
            ("e.sql", b"-- AUTO-GENERATED, do not edit\nSELECT 1;\n"),
            ("f.html", b"<!-- Generated by a tool -->\n<p></p>\n"),
            ("g.py", b"\xef\xbb\xbf# @generated\n"),
        ):
            with self.subTest(name=name):
                path = self.put(name, data)
                with self.assertRaisesRegex(Refused, "marked as generated"):
                    repo.read(self.root, name)
                with self.assertRaisesRegex(Refused, "marked as generated"):
                    repo.write(self.root, name, data, NEW)
                self.assertEqual(self.get(path), data)

    def test_mark_in_a_string_does_not_count(self):
        data = b'MARK = r"@generated"  # find the mark\n'
        self.put("a.py", data)
        self.assertEqual(repo.read(self.root, "a.py"), data)

    def test_late_mark_does_not_count(self):
        data = b"x = 1\n" * 40 + b"# @generated\n"
        self.put("a.py", data)
        self.assertEqual(repo.read(self.root, "a.py"), data)

    def test_own_code_is_not_marked(self):
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        paths = glob.glob(os.path.join(here, "skill", "**", "*.py"), recursive=True)
        paths += glob.glob(os.path.join(here, "tests", "*.py"))
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(path=os.path.basename(path)):
                data = self.get(path)
                spot = types.SimpleNamespace(name=os.path.basename(path), shown=path)
                if data:
                    repo._not_made(spot, data)


class ChangedCase(RepoCase):
    def test_old_does_not_match(self):
        path = self.put("a.py", b"x = 2\n")
        with self.assertRaisesRegex(Refused, "changed since it was read"):
            repo.write(self.root, "a.py", TEXT, NEW)
        self.assertEqual(self.get(path), b"x = 2\n")

    def late(self, act):
        # some one else acts when the new file is made, and the move has yet to come
        path = self.put("a.py")
        real = repo._keep

        def keep(*args):
            real(*args)
            act(path)

        with mock.patch.object(repo, "_keep", keep):
            with self.assertRaises(Refused):
                repo.write(self.root, "a.py", TEXT, NEW)
        self.assertEqual(os.listdir(self.root), ["a.py"])
        return path

    def test_late_edit(self):
        path = self.late(lambda path: self.put("a.py", b"x = 2\n"))
        self.assertEqual(self.get(path), b"x = 2\n")

    @unittest.skipIf(os.name == "nt", "`Windows` has no such mode bits")
    def test_late_mode_change(self):
        path = self.late(lambda path: os.chmod(path, 0o700))
        self.assertEqual(self.get(path), TEXT)

    def test_late_link(self):
        def swap(path):
            away = os.path.join(self.top, "away.py")
            os.rename(path, away)
            os.symlink(away, path)

        path = self.late(swap)
        self.assertTrue(os.path.islink(path))
        self.assertEqual(self.get(path), TEXT)


class ModeCase(RepoCase):
    @unittest.skipIf(os.name == "nt", "`Windows` has no such mode bits")
    def test_mode_kept(self):
        for mode in (0o600, 0o644, 0o755, 0o664, 0o640):
            with self.subTest(mode=oct(mode)):
                path = self.put("a.py")
                os.chmod(path, mode)
                repo.write(self.root, "a.py", TEXT, NEW)
                self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), mode)
                os.unlink(path)

    @unittest.skipUnless(hasattr(os, "getuid"), "no file owners here")
    def test_owner_is_set_back(self):
        # a true swap of boss needs rights a test may not have, so watch the call
        spot = types.SimpleNamespace(shown="a.py", folder=self.root, name="a.py", fd=None)
        info = types.SimpleNamespace(st_uid=os.getuid() + 1, st_gid=os.getgid() + 1, st_mode=0o100640)
        with tempfile.TemporaryFile() as handle:
            with mock.patch.object(os, "fchown") as chown, mock.patch.object(repo, "_copy_tags"):
                repo._keep(spot, handle.fileno(), "t", info)
            chown.assert_called_once_with(handle.fileno(), info.st_uid, info.st_gid)
            self.assertEqual(stat.S_IMODE(os.fstat(handle.fileno()).st_mode), 0o640)

    @unittest.skipUnless(hasattr(os, "getuid"), "no file owners here")
    def test_owner_that_can_not_be_kept(self):
        info = types.SimpleNamespace(st_uid=os.getuid() + 1, st_gid=os.getgid(), st_mode=0o100644)
        spot = types.SimpleNamespace(shown="a.py")
        with tempfile.TemporaryFile() as handle:
            with mock.patch.object(os, "fchown", side_effect=PermissionError):
                with self.assertRaisesRegex(Refused, "owner"):
                    repo._keep(spot, handle.fileno(), "t", info)

    @unittest.skipUnless(hasattr(os, "setxattr"), "no file tags here")
    def test_tags_kept(self):
        path = self.put("a.py")
        try:
            os.setxattr(path, "user.note", b"hi")
        except OSError as error:
            self.skipTest(str(error))
        repo.write(self.root, "a.py", TEXT, NEW)
        self.assertEqual(os.getxattr(path, "user.note"), b"hi")

    def test_read_only(self):
        path = self.put("a.py")
        os.chmod(path, 0o444)
        self.assertEqual(repo.read(self.root, "a.py"), TEXT)
        with self.assertRaisesRegex(Refused, "read only"):
            repo.write(self.root, "a.py", TEXT, NEW)
        self.assertEqual(self.get(path), TEXT)


class AtomicCase(RepoCase):
    @unittest.skipIf(os.name == "nt", "`Windows` will not swap out a file that is held open")
    def test_new_file_takes_the_place(self):
        path = self.put("a.py")
        with open(path, "rb") as old:
            before = os.fstat(old.fileno()).st_ino
            repo.write(self.root, "a.py", TEXT, NEW)
            # one who was in mid read still sees the whole old text
            self.assertEqual(old.read(), TEXT)
        self.assertNotEqual(os.stat(path).st_ino, before)
        self.assertEqual(os.listdir(self.root), ["a.py"])

    def test_same_text_is_no_write(self):
        path = self.put("a.py")
        before = os.stat(path)
        repo.write(self.root, "a.py", TEXT, TEXT)
        self.assertEqual(os.stat(path).st_ino, before.st_ino)
        self.assertEqual(os.stat(path).st_mtime_ns, before.st_mtime_ns)

    def test_failure_leaves_no_mess(self):
        path = self.put("a.py")
        for call, error, want in (
            ("fsync", OSError("disk full"), Refused),
            ("replace", OSError("no"), Refused),
            ("replace", KeyboardInterrupt(), KeyboardInterrupt),
        ):
            with self.subTest(call=call, error=error):
                with mock.patch.object(os, call, side_effect=error):
                    with self.assertRaises(want):
                        repo.write(self.root, "a.py", TEXT, NEW)
                self.assertEqual(self.get(path), TEXT)
                self.assertEqual(os.listdir(self.root), ["a.py"])


@unittest.skipUnless(GIT, "no `git` here")
class GitCase(RepoCase):
    def git(self, *args, at=None):
        subprocess.run(
            [GIT, "-c", "user.name=t", "-c", "user.email=t", "-c", "protocol.file.allow=always", *args],
            cwd=at or self.root, check=True, capture_output=True,
        )

    def setUp(self):
        super().setUp()
        self.git("init", "-q")

    def test_ignored_and_not(self):
        self.put(".gitignore", b"secret.py\nlogs/\n*.sh\n!keep.sh\n")
        for name in ("secret.py", "logs/a.py", "logs/deep/a.py", "x.sh"):
            with self.subTest(name=name):
                self.put(name)
                self.no(name, "ignored by `git`")
        for name in ("a.py", "keep.sh"):
            with self.subTest(name=name):
                self.put(name)
                self.yes(name)

    def test_tracked_file_is_not_ignored(self):
        self.put("a.py")
        self.git("add", "a.py")
        self.put(".gitignore", b"a.py\n")
        self.yes("a.py")

    def test_odd_names(self):
        self.put("a.py")
        self.git("add", "a.py")
        self.put(".gitignore", b"\\[a].py\n:b.py\n-c.py\n")
        # `Windows` can not name a file with `:` in it
        names = ("[a].py", "-c.py") if os.name == "nt" else ("[a].py", ":b.py", "-c.py")
        for name in names:
            with self.subTest(name=name):
                self.put(name)
                self.no(name, "ignored by `git`")
        names = ("e f.py", "[id].py") if os.name == "nt" else ("*.py", ":(top)d.py", "e f.py", "[id].py")
        for name in names:
            with self.subTest(name=name):
                self.put(name)
                self.yes(name)

    def test_info_exclude(self):
        self.put(".git/info/exclude", b"a.py\n")
        self.put("a.py")
        self.no("a.py", "ignored by `git`")

    def test_root_below_the_tree_top(self):
        self.put(".gitignore", b"sub/a.py\n")
        self.put("sub/a.py")
        self.put("sub/b.py")
        sub = self.path("sub")
        self.no("a.py", "ignored by `git`", root=sub)
        self.yes("b.py", root=sub)

    def test_nested_tree(self):
        self.put("lib/a.py")
        self.put("lib/b.py")
        self.git("init", "-q", at=self.path("lib"))
        self.put("lib/.gitignore", b"b.py\n")
        self.yes("lib/a.py")
        self.no("lib/b.py", "ignored by `git`")
        # now the big tree shuts out the whole small one
        self.put(".gitignore", b"lib/\n")
        with self.assertRaisesRegex(Refused, "ignored by `git`"):
            repo.read(self.root, "lib/a.py")

    def test_sub_module(self):
        away = os.path.join(self.top, "away")
        os.mkdir(away)
        self.git("init", "-q", at=away)
        with open(os.path.join(away, "a.py"), "wb") as handle:
            handle.write(TEXT)
        self.git("add", "a.py", at=away)
        self.git("commit", "-qm", "a", at=away)
        self.git("submodule", "add", "-q", away, "mod")
        self.yes("mod/a.py")

    def test_broken_tree_means_no(self):
        self.put("a.py")
        self.put(".git/config", b"[core\n")
        self.no("a.py", "could not say")

    def test_no_git_program_means_no(self):
        self.put("a.py")
        with mock.patch.object(shutil, "which", return_value=None):
            self.no("a.py", "no safe `git`")

    def test_git_in_the_code_base_is_not_run(self):
        self.put("a.py")
        for found in (self.path("git"), "./git"):
            with self.subTest(found=found), mock.patch.object(shutil, "which", return_value=found):
                self.no("a.py", "no safe `git`")

    def test_stray_env_does_not_steer(self):
        self.put(".gitignore", b"a.py\n")
        self.put("a.py")
        away = os.path.join(self.top, "away")
        os.mkdir(away)
        self.git("init", "-q", at=away)
        stray = {"GIT_DIR": os.path.join(away, ".git"), "GIT_WORK_TREE": away, "GIT_LITERAL_PATHSPECS": "1"}
        with mock.patch.dict(os.environ, stray):
            self.no("a.py", "ignored by `git`")

    def snap(self):
        out = {}
        for folder, _, names in os.walk(self.path(".git")):
            for name in names + ["."]:
                path = os.path.join(folder, name)
                data = b"" if name == "." else self.get(path)
                out[path] = (os.stat(path).st_mtime_ns, data)
        return out

    def test_never_a_git_write(self):
        self.put("a.py")
        self.put("b.py")
        self.put(".gitignore", b"b.py\nc.py\n")
        self.git("add", "-f", "a.py", "b.py")
        # a code base can name a tool for `git` to run; it must not run
        flag = os.path.join(self.top, "ran")
        hook = self.put("hook.sh", "#!/bin/sh\ntouch '{}'\n".format(flag).encode())
        os.chmod(hook, 0o755)
        self.git("config", "core.fsmonitor", hook)
        # an old time stamp is what makes `git` want to write its list back
        os.utime(self.path("a.py"), (1, 1))
        before = self.snap()
        seen = []
        real = subprocess.run

        def spy(args, **kwargs):
            seen.append((args, kwargs["env"]))
            return real(args, **kwargs)

        with mock.patch.object(subprocess, "run", spy):
            self.yes("a.py")
            self.yes("b.py")
        self.assertEqual(self.snap(), before)
        self.assertFalse(os.path.exists(flag))
        used = set()
        for args, env in seen:
            self.assertEqual(args[1:3], ["-c", "core.fsmonitor=false"])
            used.add(next(arg for arg in args[3:] if not arg.startswith("-")))
            self.assertEqual(env["GIT_OPTIONAL_LOCKS"], "0")
        self.assertEqual(used, {"check-ignore", "ls-files"})


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (repo.__file__, __file__):
            with open(path, "rb") as handle:
                data = handle.read()
            for token in tokenize.tokenize(io.BytesIO(data).readline):
                if token.type != tokenize.COMMENT or "SPDX" in token.string or "noqa" in token.string:
                    continue
                with self.subTest(path=os.path.basename(path), line=token.start[0]):
                    self.assertEqual(words.check(token.string[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
