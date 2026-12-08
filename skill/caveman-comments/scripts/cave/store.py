# SPDX-License-Identifier: MIT
# keep the old text of each note we change, so it can go back. if not sure, change naught.
# the rules are in `docs/ARCHITECTURE.md`.
import bisect
import contextlib
import hashlib
import json
import os
import re
import secrets
import stat
from dataclasses import dataclass

from . import edit, repo
from .lex import MODULE, comments, language_for
from .model import LexError, Refused

FOLDER = ".caveman"
NAME = "originals.json"
LIMIT = 16 * 1024 * 1024
ACTIVE = "active"
RETIRED = "retired"

_IGNORE = ".gitignore"
_LOCK = "lock"
# the count of code lines to look at on each side. try few first, more if two spots look the same
_SPANS = (3, 12, 48)
_KEYS = frozenset(("id", "file", "language", "original", "new", "span", "near", "status"))
_ID = re.compile("[0-9a-f]{16}")
_HASH = re.compile("[0-9a-f]{64}")
_BREAK = re.compile("(\r\n|\r|\n)")


@dataclass(frozen=True)
class Conflict:
    id: str
    file: str
    why: str


@dataclass(frozen=True)
class Outcome:
    restored: tuple  # the `id` of each one put back
    conflicts: tuple  # if there is one or more, no file was changed


class _View:
    # one file as the store sees it: its notes, and the code with all notes cut out

    def __init__(self, data, lang):
        try:
            self.src = data.decode("utf-8")
            self.found = comments(self.src, lang)
        except (UnicodeDecodeError, LexError) as error:
            raise Refused("cannot read the file: {}".format(error)) from error
        parts, self.spots = [], []
        size = done = 0
        for c in self.found:
            parts.append(self.src[done:c.start])
            size += len(parts[-1])
            self.spots.append(size)
            done = c.end
        parts.append(self.src[done:])
        code = "".join(parts)

        split = _BREAK.split(code)
        self.lines = split[::2]
        self.starts = [0]
        for line, end in zip(split[::2], split[1::2]):
            self.starts.append(self.starts[-1] + len(line) + len(end))
        self.full = [row for row, line in enumerate(self.lines) if line.strip()]

        # twins are notes with the same text and no code in the gap: tell which by their turn
        self.by_raw = {}
        groups = {}
        gap = last = 0
        for i, spot in enumerate(self.spots):
            if code[last:spot].strip():
                gap += 1
            last = spot
            self.by_raw.setdefault(self.raw(i), []).append(i)
            groups.setdefault((gap, self.raw(i)), []).append(i)
        self.twin = {}
        for group in groups.values():
            for turn, i in enumerate(group):
                self.twin[i] = (turn, len(group))
        self._tables = {}

    def raw(self, i):
        return self.found[i].raw(self.src)

    def mark(self, i, span):
        # a hash of the code near note `i`. notes and blank lines do not count
        spot = self.spots[i]
        row = bisect.bisect_right(self.starts, spot) - 1
        line, cut = self.lines[row], spot - self.starts[row]
        low = bisect.bisect_left(self.full, row)
        high = bisect.bisect_right(self.full, row)
        near = (
            [self.lines[r].rstrip() for r in self.full[max(0, low - span):low]],
            line[:cut].rstrip(),
            line[cut:].strip(),
            [self.lines[r].rstrip() for r in self.full[high:high + span]],
            self.twin[i],
        )
        return hashlib.sha256(json.dumps(near).encode("ascii")).hexdigest()

    def places(self, record):
        # each note that has the new text and the same code near it
        key = (record["new"], record["span"])
        if key not in self._tables:
            table = self._tables[key] = {}
            for i in self.by_raw.get(record["new"], ()):
                table.setdefault(self.mark(i, record["span"]), []).append(i)
        return self._tables[key].get(record["near"], [])

    def claims(self, records):
        # map each note spot to the slips that point at it and at just it
        out = {}
        for record in records:
            at = self.places(record)
            if len(at) == 1:
                out.setdefault(at[0], []).append(record)
        return out

    def anchor(self, i, record):
        # set `record` so that it finds note `i` and just that one
        for span in _SPANS:
            tried = dict(record, new=self.raw(i), span=span, near=self.mark(i, span))
            if self.places(tried) == [i]:
                record.update(tried)
                return True
        return False

    def body(self, i, raw):
        # the text part of an old raw note; the marks at each end must be the same as now
        c = self.found[i]
        head = self.src[c.start:c.body_start]
        tail = self.src[c.body_end:c.end]
        if len(raw) < len(head) + len(tail) or not raw.startswith(head) or not raw.endswith(tail):
            raise Refused("the old note does not have the same comment marks")
        return raw[len(head):len(raw) - len(tail)]


def _back(view, data, lang, olds):
    # put old notes back, with all the checks of `edit.apply`. `olds` maps spot to old raw
    new = edit.apply(data, lang, {i: view.body(i, raw) for i, raw in olds.items()})
    after = _View(new, lang)
    if any(after.raw(i) != raw for i, raw in olds.items()):
        raise Refused("the old note would not come back just as it was")
    return new, after


def _language(name, data):
    first = data.decode("utf-8-sig", "replace").split("\n", 1)[0]
    lang = language_for(name, first)
    if lang is None:
        raise Refused(name + ": unknown language")
    return lang


# ---- the box that holds the slips ----


def _digest(records):
    text = json.dumps(records, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a key is there twice")
    return out


def _sound(record):
    if not isinstance(record, dict) or set(record) != _KEYS:
        return False
    if type(record["span"]) is not int or record["span"] not in _SPANS:
        return False
    texts = [record[key] for key in _KEYS - {"span"}]
    if not all(isinstance(text, str) and text for text in texts):
        return False
    try:
        "".join(texts).encode("utf-8")
    except UnicodeEncodeError:
        return False
    name = record["file"]
    if "\0" in name or os.path.isabs(name) or any(part in ("", ".", "..") for part in name.split("/")):
        return False
    return bool(
        _ID.fullmatch(record["id"])
        and _HASH.fullmatch(record["near"])
        and record["language"] in MODULE
        and record["status"] in (ACTIVE, RETIRED)
    )


def _parse(data):
    bad = "{}/{}: damaged or changed by hand, so it is not used".format(FOLDER, NAME)
    try:
        doc = json.loads(data.decode("utf-8"), object_pairs_hook=_once)
        if not isinstance(doc, dict) or set(doc) != {"version", "records", "sha256"}:
            raise Refused(bad)
        records = doc["records"]
        if type(doc["version"]) is not int or doc["version"] != 1 or not isinstance(records, list):
            raise Refused(bad)
        # this finds harm or a change by hand. it is not a seal: one who can write here can forge it
        if doc["sha256"] != _digest(records):
            raise Refused(bad)
    except (ValueError, RecursionError) as error:
        raise Refused(bad) from error
    if not all(_sound(record) for record in records):
        raise Refused(bad)
    if len({record["id"] for record in records}) != len(records):
        raise Refused(bad)
    return records


class _Box:
    # the `.caveman` box, with a grip on it

    def __init__(self, folder, fd):
        self.folder, self.fd = folder, fd

    def at(self, name):
        return name if self.fd is not None else os.path.join(self.folder, name)

    def look(self, name):
        # facts on a file in the box, or `None` if it is not there
        try:
            info = os.stat(self.at(name), dir_fd=self.fd, follow_symlinks=False)
        except FileNotFoundError:
            return None
        if repo._is_link(info) or not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
            raise Refused("{}/{}: a link or not a plain file".format(FOLDER, name))
        return info

    def read(self, name, limit):
        seen = self.look(name)
        if seen is None:
            return None, None
        fd = os.open(self.at(name), repo._READ, dir_fd=self.fd)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) != (seen.st_dev, seen.st_ino):
                raise Refused("{}/{}: changed while it was read".format(FOLDER, name))
            data = handle.read(limit + 1)
        if len(data) > limit:
            raise Refused("{}/{}: too large".format(FOLDER, name))
        return data, info

    def put(self, name, data):
        # a whole new file that just you can read, moved in place in one step
        self.look(name)
        temp = "{}.{}.tmp".format(name, secrets.token_hex(8))
        fd = os.open(self.at(temp), repo._NEW, 0o600, dir_fd=self.fd)
        moved = False
        try:
            with os.fdopen(fd, "wb") as handle:
                if hasattr(os, "fchmod"):
                    os.fchmod(fd, 0o600)
                # some disks drop the mode on the floor; do not keep old text there
                if hasattr(os, "geteuid") and os.fstat(fd).st_mode & 0o077:
                    raise Refused("{}/{}: cannot keep the file to just you".format(FOLDER, name))
                handle.write(data)
                handle.flush()
                os.fsync(fd)
            os.replace(self.at(temp), self.at(name), src_dir_fd=self.fd, dst_dir_fd=self.fd)
            moved = True
        finally:
            if not moved:
                with contextlib.suppress(OSError):
                    os.unlink(self.at(temp), dir_fd=self.fd)
        if self.fd is not None:
            with contextlib.suppress(OSError):
                os.fsync(self.fd)

    def hide(self):
        # `git` must not pick up what is in here
        data = self.read(_IGNORE, 4096)[0]
        if data is None:
            self.put(_IGNORE, b"*\n")
            return
        lines = [line.strip() for line in data.splitlines()]
        if b"*" not in lines or any(line.startswith(b"!") for line in lines):
            raise Refused("{}/{}: must hide all files with `*`".format(FOLDER, _IGNORE))

    def load(self):
        data, info = self.read(NAME, LIMIT)
        if data is None:
            return []
        # a file that came in with the code base will not have this mode
        if hasattr(os, "geteuid") and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
            raise Refused("{}/{}: not yours alone (mode must be 0600)".format(FOLDER, NAME))
        return _parse(data)

    def save(self, records):
        self.hide()
        doc = {"version": 1, "records": records, "sha256": _digest(records)}
        data = (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode("ascii")
        if len(data) > LIMIT:
            raise Refused("too many records; use `purge` to drop some")
        self.put(NAME, data)


def _hold(fd):
    # one run at a time. the lock goes when the file is shut, so a crash leaves none
    try:
        import fcntl
    except ImportError:
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


@contextlib.contextmanager
def _box(root, create=False):
    # gives `None` if there is no box and none was asked for
    base = os.path.realpath(os.fspath(root))
    if not os.path.isdir(base):
        raise Refused("the root is not a folder")
    folder = os.path.join(base, FOLDER)
    fd = lock = None
    try:
        if create:
            with contextlib.suppress(FileExistsError):
                os.mkdir(folder, 0o700)
        try:
            info = os.lstat(folder)
        except FileNotFoundError:
            info = None
        if info is None:
            yield None
            return
        if repo._is_link(info) or not stat.S_ISDIR(info.st_mode):
            raise Refused(FOLDER + ": a link or not a folder")
        if repo._AT:
            fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        box = _Box(folder, fd)
        box.look(_LOCK)
        lock = os.open(box.at(_LOCK), os.O_RDWR | os.O_CREAT | repo._NOFOLLOW, 0o600, dir_fd=fd)
        try:
            _hold(lock)
        except OSError as error:
            raise Refused(FOLDER + ": some other run is using it") from error
        if create:
            box.hide()
        yield box
    except OSError as error:
        raise Refused("{}: {}".format(FOLDER, error.strerror or error)) from error
    finally:
        for held in (lock, fd):
            if held is not None:
                os.close(held)


# ---- what you can ask for ----


def _wanted(root, paths, ids):
    # a test to pick slips. `None` means all; a list with naught in it means none
    for given in (paths, ids):
        if isinstance(given, (str, bytes, os.PathLike)):
            raise Refused("`paths` and `ids` must be lists")
    names = None
    if paths is not None:
        names = []
        tops = (os.path.abspath(root), os.path.realpath(root))
        for path in paths:
            text = os.fspath(path)
            text = text.replace(os.altsep, os.sep) if os.altsep else text
            if ".." in text.split(os.sep):
                raise Refused(text + ": `..` is not allowed")
            if os.path.isabs(text):
                for top in tops:
                    if os.path.join(text, "").startswith(os.path.join(top, "")):
                        text = text[len(top):]
                        break
                else:
                    raise Refused(text + ": outside the root")
            names.append("/".join(part for part in text.split(os.sep) if part not in ("", ".")))
    keys = None if ids is None else frozenset(ids)

    def test(record):
        file = record["file"]
        if keys is not None and record["id"] not in keys:
            return False
        # the name of a path takes in all that is in it; a blank name is the root
        return names is None or any(not n or file == n or file.startswith(n + "/") for n in names)

    return test


def records(root):
    # all that is kept. a change to what you get back does not change the file
    with _box(root) as box:
        return [] if box is None else box.load()


def _record(kept, name, lang, data, new):
    # work out the slips for one change. gives the new list and the slips made or moved on.
    # the slips in `kept` may be changed, and no file is touched
    before, after = _View(data, lang), _View(new, lang)
    changed = [i for i in range(len(before.found)) if before.raw(i) != after.raw(i)]
    mine = [r for r in kept if r["file"] == name and r["language"] == lang and r["status"] == ACTIVE]
    held = before.claims(mine)
    claimed = {record["id"] for group in held.values() for record in group}

    made, gone = {}, set()
    for i in changed:
        group = held.pop(i, [])
        if len(group) > 1:
            raise Refused("comment {}: two records claim it; `retire` one first".format(i))
        if group:
            # changed once more: the first text is still the one to go back to
            record = group[0]
        else:
            record = {
                "id": secrets.token_hex(8), "file": name, "language": lang,
                "original": before.raw(i), "status": ACTIVE,
            }
        if after.raw(i) == record["original"]:
            gone.add(record["id"])
            continue
        if not after.anchor(i, record):
            raise Refused("comment {}: could not be told from its twins later".format(i))
        made[i] = record
    # old finds that now look at some spot we wrote would put back the wrong text
    for record in mine:
        if record["id"] not in claimed and set(after.places(record)) & set(changed):
            record["status"] = RETIRED
    # a change can make one note the twin of the next, so set those once more
    for i, group in held.items():
        for record in group:
            after.anchor(i, record)

    # say no now if the old text could not come back
    try:
        _back(after, new, lang, {i: record["original"] for i, record in made.items()})
    except Refused as error:
        raise Refused("could not be restored later: {}".format(error)) from error

    ids = {record["id"] for record in kept}
    kept = [record for record in kept if record["id"] not in gone]
    kept += [record for record in made.values() if record["id"] not in ids]
    return kept, list(made.values())


def _ready(root, path, edits, expect):
    # check first, so a bad ask leaves no new box.
    # if the file moves on from here, `repo.write` will say no at the end
    name = "/".join(repo._split(root, path)[1])
    data = repo.read(root, name)
    if expect is not None and data != expect:
        raise Refused(name + ": changed since it was read")
    lang = _language(name, data)
    return name, lang, data, edit.apply(data, lang, edits)


def preview(root, path, edits, expect=None):
    # say no where `preserve` would say no, but keep no slip and write no file
    name, lang, data, new = _ready(root, path, edits, expect)
    if new == data:
        return
    with _box(root) as box:
        kept = []
        if box is not None:
            if box.look(_IGNORE) is not None:
                box.hide()
            kept = box.load()
        _record(kept, name, lang, data, new)


def preserve(root, path, edits, expect=None):
    # change notes in one file as `edit.apply` would, and keep the old ones.
    # gives back the `id` of each slip made or moved on.
    # if you pass `expect`, the file must still hold just those bytes
    name, lang, data, new = _ready(root, path, edits, expect)
    if new == data:
        return []
    with _box(root, create=True) as box:
        kept = box.load()
        old = [dict(record) for record in kept]
        kept, made = _record(kept, name, lang, data, new)
        # slips first: if the run dies half way, the old text is not lost
        box.save(kept)
        try:
            repo.write(root, name, data, new)
        except BaseException:
            box.save(old)
            raise
        return [record["id"] for record in made]


def _plan(root, name, active, chosen):
    # plan one file. gives the old and new bytes, or the list of what is wrong
    try:
        data = repo.read(root, name)
        lang = _language(name, data)
        view = _View(data, lang)
    except Refused as error:
        return None, [Conflict(r["id"], name, str(error)) for r in chosen]
    held = view.claims(r for r in active if r["language"] == lang)
    olds, bad = {}, []
    for record in chosen:
        at = view.places(record) if record["language"] == lang else []
        if not at:
            why = "no comment has the new text with the same code near it"
        elif len(at) > 1:
            why = "more than one place matches"
        elif len(held[at[0]]) > 1:
            why = "two records claim the same comment"
        else:
            olds[at[0]] = record["original"]
            continue
        bad.append(Conflict(record["id"], name, why))
    if bad:
        return None, bad
    try:
        new, after = _back(view, data, lang, olds)
    except Refused as error:
        return None, [Conflict(r["id"], name, str(error)) for r in chosen]
    # the ones we leave in place may have lost a twin, so set them once more
    for i, group in held.items():
        if i not in olds:
            for record in group:
                after.anchor(i, record)
    return (data, new), []


def restore(root, paths=None, ids=None):
    # put old notes back. if one can not go back, no file is changed
    test = _wanted(root, paths, ids)
    with _box(root) as box:
        if box is None:
            return Outcome((), ())
        kept = box.load()
        chosen = [r for r in kept if r["status"] == ACTIVE and test(r)]
        if not chosen:
            return Outcome((), ())
        plans, conflicts = [], []
        for name in sorted({r["file"] for r in chosen}):
            active = [r for r in kept if r["file"] == name and r["status"] == ACTIVE]
            files = [r for r in chosen if r["file"] == name]
            plan, bad = _plan(root, name, active, files)
            conflicts += bad
            if plan:
                plans.append((name, *plan))
        if conflicts:
            return Outcome((), tuple(conflicts))

        for record in chosen:
            record["status"] = RETIRED
        done = []
        name = None
        try:
            for name, data, new in plans:
                repo.write(root, name, data, new)
                done.append((name, data, new))
            name = None
            box.save(kept)
        except BaseException as error:
            stuck = _undo(root, done)
            if not isinstance(error, Refused):
                raise
            conflicts = [
                Conflict(r["id"], r["file"], str(error))
                for r in chosen if (name is None or r["file"] == name) and r["file"] not in stuck
            ]
            conflicts += [
                Conflict(r["id"], r["file"], "old text is back in the file but could not be undone")
                for r in chosen if r["file"] in stuck
            ]
            return Outcome((), tuple(conflicts))
        return Outcome(tuple(r["id"] for r in chosen), ())


def _undo(root, done):
    # gives the files that could not be put as they were
    stuck = set()
    for name, data, new in done:
        try:
            repo.write(root, name, new, data)
        except Refused:
            stuck.add(name)
    return stuck


def retire(root, paths=None, ids=None):
    # keep the slip, but do not put it back from now on
    test = _wanted(root, paths, ids)
    with _box(root) as box:
        if box is None:
            return []
        kept = box.load()
        hit = [r for r in kept if r["status"] == ACTIVE and test(r)]
        for record in hit:
            record["status"] = RETIRED
        if hit:
            box.save(kept)
        return [r["id"] for r in hit]


def purge(root, paths=None, ids=None):
    # drop slips for good, be they `active` or `retired`
    test = _wanted(root, paths, ids)
    with _box(root) as box:
        if box is None:
            return []
        kept = box.load()
        stay = [r for r in kept if not test(r)]
        if len(stay) != len(kept):
            box.save(stay)
        return [r["id"] for r in kept if test(r)]
