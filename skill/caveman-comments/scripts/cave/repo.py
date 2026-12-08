# SPDX-License-Identifier: MIT
# the one door to files in a code base. if a path breaks a rule, say no.
# the rules are in `docs/ARCHITECTURE.md`.
import contextlib
import errno
import os
import secrets
import shutil
import stat
import subprocess

from . import protect
from .lex import comments, language_for
from .model import LexError, Refused

LIMIT = 1024 * 1024

# skip code from some one else, and the junk a build spits out
_SKIP = frozenset((
    ".git", ".hg", ".svn", ".caveman",
    "node_modules", "bower_components", "jspm_packages", "web_modules", "pods", "carthage",
    "vendor", "vendored", "third_party", "third-party", "thirdparty", "3rdparty",
    "site-packages", "dist-packages", "__pypackages__", "venv", ".venv",
    "build", "_build", "dist", "out", "target", "obj", "deriveddata", "coverage",
    "__pycache__", ".cache", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", ".nox",
    ".next", ".nuxt", ".svelte-kit", ".output", ".gradle", ".terraform",
))

# with this, we keep a grip on each step down, so a swap in mid walk can not trick the code
_AT = (
    hasattr(os, "O_DIRECTORY")
    and hasattr(os, "O_NOFOLLOW")
    and {os.open, os.stat, os.rename, os.unlink} <= os.supports_dir_fd
)
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_BINARY = getattr(os, "O_BINARY", 0)
# do not hang on a pipe
_READ = os.O_RDONLY | _NOFOLLOW | _BINARY | getattr(os, "O_NONBLOCK", 0)
_NEW = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW | _BINARY
_REPARSE = 0x400  # how `Windows` marks a link or a joint
_ACL = "system.posix_acl_access"

# these would point `git` at a place we did not ask for, or change how it reads a path
_DROP = frozenset((
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
    "GIT_NAMESPACE", "GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS",
    "GIT_ICASE_PATHSPECS", "GIT_TRACE", "GIT_TRACE2", "GIT_TRACE2_EVENT", "GIT_TRACE2_PERF",
))


def _split(root, path):
    # the true root, and the names that lead from it down to the file
    root, path = os.fspath(root), os.fspath(path)
    if not isinstance(root, str) or not isinstance(path, str) or "\0" in root + path:
        raise Refused("bad path")
    # half of a char pair on its own can not name a file, and would make `os` calls crash
    try:
        os.fsencode(root + path)
    except UnicodeEncodeError as error:
        raise Refused("bad path") from error
    base = os.path.realpath(root)
    if not os.path.isdir(base):
        raise Refused("the root is not a folder")
    rest = path.replace(os.altsep, os.sep) if os.altsep else path
    if os.path.isabs(rest):
        for top in (os.path.abspath(root), base):
            head = os.path.join(top, "")
            if rest.startswith(head):
                rest = rest[len(head):]
                break
        else:
            raise Refused(path + ": outside the root")
    elif rest.startswith(os.sep):
        # `Windows` since 3.13 does not call `/a` a full path, but it is not one from the root
        raise Refused(path + ": outside the root")
    parts = rest.split(os.sep)
    if parts[-1] in ("", "."):
        raise Refused(path + ": not a file name")
    # `a/../b` may not mean `b` once links are in play, so no `..` at all
    if ".." in parts:
        raise Refused(path + ": `..` is not allowed")
    parts = [part for part in parts if part not in ("", ".")]
    # `Windows` has side streams, and drops a last dot or space from a name
    if os.name == "nt" and any(":" in part or part[-1] in ". " for part in parts):
        raise Refused(path + ": odd file name")
    if parts[-1].lower() == ".git" or any(part.lower() in _SKIP for part in parts[:-1]):
        raise Refused(path + ": in a vendored, build or tool folder")
    return base, parts


def _is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & _REPARSE)


def _same(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid, info.st_nlink)


class _Spot:
    # one file, seen from the place that holds it

    def __init__(self, base, parts, folder, fd):
        self.base, self.parts, self.folder, self.fd = base, parts, folder, fd
        self.name = parts[-1]
        self.shown = "/".join(parts)

    def at(self, name):
        # what to hand to `os` calls, with `dir_fd`
        return name if self.fd is not None else os.path.join(self.folder, name)

    def look(self):
        info = os.stat(self.at(self.name), dir_fd=self.fd, follow_symlinks=False)
        if _is_link(info):
            raise Refused(self.shown + ": is a link")
        if not stat.S_ISREG(info.st_mode):
            raise Refused(self.shown + ": not a regular file")
        # a hard link may share its text with a file out of bounds
        if info.st_nlink > 1:
            raise Refused(self.shown + ": has more than one hard link")
        if info.st_size > LIMIT:
            raise Refused(self.shown + ": larger than 1 MiB")
        return info

    def load(self):
        seen = self.look()
        fd = os.open(self.at(self.name), _READ, dir_fd=self.fd)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or (info.st_dev, info.st_ino) != (seen.st_dev, seen.st_ino):
                raise Refused(self.shown + ": changed while it was read")
            data = handle.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise Refused(self.shown + ": larger than 1 MiB")
        return data, info


@contextlib.contextmanager
def _spot(root, path):
    # walk down from the root one name at a time; no step may be a link
    base, parts = _split(root, path)
    shown = "/".join(parts)
    fd = None
    try:
        folder = base
        if _AT:
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            fd = os.open(base, flags)
        for part in parts[:-1]:
            folder = os.path.join(folder, part)
            info = os.stat(part if _AT else folder, dir_fd=fd, follow_symlinks=False)
            if _is_link(info):
                raise Refused(shown + ": a link is in the path")
            if not stat.S_ISDIR(info.st_mode):
                raise Refused(shown + ": the path goes through a non folder")
            if _AT:
                down = os.open(part, flags, dir_fd=fd)
                os.close(fd)
                fd = down
        yield _Spot(base, parts, folder, fd)
    except OSError as error:
        raise Refused("{}: {}".format(shown, error.strerror or error)) from error
    finally:
        if fd is not None:
            os.close(fd)


def _git(program, top, *args):
    # ask `git` a yes or no thing. it just reads: no locks, and no hook of its own to run
    env = {key: value for key, value in os.environ.items() if key not in _DROP}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        done = subprocess.run(
            [program, "-c", "core.fsmonitor=false", *args],
            cwd=top, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise Refused("could not run `git` to see what is ignored") from error
    if done.returncode not in (0, 1):
        why = done.stderr.decode("utf-8", "replace").strip()
        raise Refused("`git` could not say what is ignored: " + why)
    return done.returncode == 0


def _not_ignored(spot):
    # ask each `git` tree that holds the file: the one at the root or up from it,
    # and each one down in the root
    full = os.path.join(spot.base, *spot.parts)
    tops = []
    here = os.path.dirname(full)
    while True:
        if os.path.lexists(os.path.join(here, ".git")):
            tops.insert(0, here)
            if len(here) <= len(spot.base):
                break
        up = os.path.dirname(here)
        if up == here:
            break
        here = up
    if not tops:
        return
    program = shutil.which("git")
    # a `git` that sits in the code base is not one to trust
    if not program or not os.path.isabs(program) or os.path.realpath(program).startswith(os.path.join(spot.base, "")):
        raise Refused(spot.shown + ": no safe `git` to see what is ignored")
    for top, target in zip(tops, tops[1:] + [full]):
        # with `./` in front, a name that starts with `:` is just a name, not a spell
        name = "./" + os.path.relpath(target, top).replace(os.sep, "/")
        # match the rules first, then let off a tracked file by its true name.
        # left to its own, `git` can take `[a].py` to mean a tracked `a.py`
        if _git(program, top, "check-ignore", "-q", "--no-index", "--", name):
            if not _git(program, top, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", name):
                raise Refused(spot.shown + ": ignored by `git`")


def _not_made(spot, data):
    # the mark has to be in a true note, so the same words in a string do not count
    try:
        src = data.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise Refused(spot.shown + ": not `UTF-8` text") from error
    lang = language_for(spot.name, src.split("\n", 1)[0])
    if lang is None:
        raise Refused(spot.shown + ": unknown language")
    try:
        found = comments(src, lang)
    except LexError as error:
        raise Refused("{}: cannot be lexed: {}".format(spot.shown, error)) from error
    if protect.generated(found, src, lang):
        raise Refused(spot.shown + ": marked as generated")


def _checked(spot):
    spot.look()
    _not_ignored(spot)
    data, info = spot.load()
    _not_made(spot, data)
    return data, info


def read(root, path):
    # the bytes of one file that is safe to work on
    with _spot(root, path) as spot:
        return _checked(spot)[0]


def _copy_tags(spot, fd):
    # more tags on the file, such as who else may use it
    old = os.open(spot.at(spot.name), _READ, dir_fd=spot.fd)
    try:
        try:
            names = os.listxattr(old)
        except OSError as error:
            if error.errno in (errno.ENOTSUP, errno.EOPNOTSUPP):
                return
            raise
        # the place may hand a new file rights that the old one did not have
        if _ACL not in names and _ACL in os.listxattr(fd):
            os.removexattr(fd, _ACL)
        for name in names:
            value = os.getxattr(old, name)
            try:
                os.setxattr(fd, name, value)
            except OSError as error:
                # no harm if the new file got the same one on its own
                if name not in os.listxattr(fd) or os.getxattr(fd, name) != value:
                    raise Refused(spot.shown + ": cannot keep a file tag") from error
    finally:
        os.close(old)


def _keep(spot, fd, temp, info):
    # the new file must end up with the same boss, tags and mode as the old one
    now = os.fstat(fd)
    if (now.st_uid, now.st_gid) != (info.st_uid, info.st_gid):
        try:
            os.fchown(fd, info.st_uid, info.st_gid)
        except OSError as error:
            raise Refused(spot.shown + ": cannot keep the file owner") from error
    if hasattr(os, "listxattr"):
        _copy_tags(spot, fd)
    # last, as `fchown` can strip mode bits
    mode = stat.S_IMODE(info.st_mode)
    if hasattr(os, "fchmod"):
        os.fchmod(fd, mode)
    else:
        os.chmod(os.path.join(spot.folder, temp), mode)


def write(root, path, old, new):
    # swap in `new`, but just if the file still holds `old`
    if len(new) > LIMIT:
        raise Refused("{}: the new text is larger than 1 MiB".format(path))
    with _spot(root, path) as spot:
        data, info = _checked(spot)
        changed = spot.shown + ": changed since it was read"
        if data != old:
            raise Refused(changed)
        # a swap would get past this, but the mode says hands off
        if not info.st_mode & 0o222:
            raise Refused(spot.shown + ": read only")
        if new == old:
            return
        # write a whole new file next to the old one, then move it on top in one step
        temp = ".caveman-{}.tmp".format(secrets.token_hex(8))
        fd = os.open(spot.at(temp), _NEW, 0o600, dir_fd=spot.fd)
        moved = False
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(new)
                handle.flush()
                _keep(spot, fd, temp, info)
                os.fsync(fd)
            # look once more, as late as we can
            again, now = spot.load()
            if again != old or _same(now) != _same(info):
                raise Refused(changed)
            os.replace(spot.at(temp), spot.at(spot.name), src_dir_fd=spot.fd, dst_dir_fd=spot.fd)
            moved = True
        finally:
            if not moved:
                with contextlib.suppress(OSError):
                    os.unlink(spot.at(temp), dir_fd=spot.fd)
        if spot.fd is not None:
            # the move is done; a bad flush at the end can not take it back
            with contextlib.suppress(OSError):
                os.fsync(spot.fd)
