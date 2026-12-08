#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# the one door for a bot or a man at a shell. the rules are in `docs/ARCHITECTURE.md`.
# the text in a note is not run, and it does not make a path or a shell line.
import argparse
import difflib
import hashlib
import json
import os
import stat
import sys

# a run must not leave `.pyc` files in your code base, so this goes first
sys.dont_write_bytecode = True

from cave import __version__, config, edit, hooks, repo, store, survey, words  # noqa: E402
from cave.model import Refused  # noqa: E402

OK = 0
FOUND = 1  # bad words, a clash, or a change we said no to
FAILED = 2  # could not do the job at all

_EDITS_CAP = 16 * 1024 * 1024
_MISSING = "this path does not exist"
_BAD_NAME = 123  # how `Windows` says no file can have such a name


def _say(text):
    print("caveman: " + survey.clean(text), file=sys.stderr)


def _show(doc):
    # plain `ASCII`, so no odd char gets to the screen
    print(json.dumps(doc, indent=1, ensure_ascii=True))


class _Run:
    def __init__(self, root):
        # paths you type are read from `--root` if you give it, else from where you are
        self.here = os.path.abspath(root) if root is not None else os.getcwd()
        self.root = os.path.abspath(root) if root is not None else survey.find_root(os.getcwd())
        if not os.path.isdir(self.root):
            raise Refused("the root is not a folder")
        self.base = os.path.realpath(self.root)

    def full(self, path):
        return os.path.join(self.here, path)

    def rules(self):
        cfg = config.load(self.root)
        # strict mode takes no terms, so a bad term file does not stop it
        terms = words.load_terms(self.root) if cfg.mode == "practical" else frozenset()
        return cfg, terms


# ---- which files ----


def _parts(run, path):
    # the names from the root down to `path`; none means the root
    full = run.full(path)
    if os.altsep:
        full = full.replace(os.altsep, os.sep)
    # `a/../b` may not mean `b` once links are in play
    if ".." in full.split(os.sep):
        raise Refused(path + ": `..` is not allowed")
    for top in (run.root, run.base):
        if os.path.join(full, "").startswith(os.path.join(top, "")):
            return [part for part in full[len(top):].split(os.sep) if part not in ("", ".")]
    raise Refused(path + ": outside the root")


def _is_missing(full):
    # a link is a thing that is there, so we do not look at where it points
    try:
        os.lstat(full)
    except (FileNotFoundError, NotADirectoryError):
        return True
    except OSError as error:
        # it may well be there, so let the read say what is wrong
        return getattr(error, "winerror", None) == _BAD_NAME
    return False


def _own_folder():
    # the `stat` of the spot this skill runs from, if it was put there for use.
    # in a clone of its source it is code of yours, so that gives `None`
    top = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    in_skills = os.path.basename(os.path.dirname(top)).lower() == "skills"
    # `install.py` leaves this list in each spot it fills
    if in_skills or os.path.isfile(os.path.join(top, ".install.json")):
        return os.stat(top)
    return None


def _is_own(path, own):
    if own is None:
        return False
    try:
        return os.path.samestat(os.stat(path), own)
    except OSError:
        return False


def _in_own(path, own):
    # is `path` that spot, or in it?
    while not _is_own(path, own):
        up = os.path.dirname(path)
        if up == path:
            return False
        path = up
    return True


def _files(run, paths, skipped, missing):
    # root based names of all files asked for, each one once.
    # a path you typed that is not there goes in `missing`, too
    own = _own_folder()
    out = {}
    for path in paths:
        if _is_missing(run.full(path)):
            if path not in missing:
                missing.append(path)
                skipped.append({"file": path, "why": _MISSING})
            continue
        try:
            parts = _parts(run, path)
            full = os.path.join(run.base, *parts)
            if _in_own(full, own):
                raise Refused("in the folder of this skill")
            if not os.path.isdir(full):
                if not parts:
                    raise Refused(path + ": not a file")
                out["/".join(parts)] = None
                continue
            if os.path.realpath(full) != full:
                raise Refused("a link is in the path")
            if any(part.lower() in repo._SKIP for part in parts):
                raise Refused("in a vendored, build or tool folder")
        except Refused as error:
            skipped.append({"file": path, "why": str(error)})
            continue

        def lost(error):
            skipped.append({"file": error.filename, "why": error.strerror or str(error)})

        for folder, folders, names in os.walk(full, onerror=lost):
            folders[:] = sorted(
                f for f in folders
                if f.lower() not in repo._SKIP and not _is_own(os.path.join(folder, f), own)
            )
            for name in sorted(names):
                found = os.path.join(folder, name)
                if survey.is_source(found, name):
                    out[os.path.relpath(found, run.base).replace(os.sep, "/")] = None
    return list(out)


def _survey(run, paths, cfg, terms, skipped, missing):
    # give each file that is safe to work on; note the rest in `skipped`
    for name in _files(run, paths, skipped, missing):
        try:
            data = repo.read(run.root, name)
            seen = survey.look(name, data, cfg.mode, terms)
        except Refused as error:
            skipped.append({"file": name, "why": str(error)})
            continue
        yield name, data, seen


def _rules_shown(cfg):
    return {
        "enabled": cfg.enabled, "mode": cfg.mode,
        "existing": cfg.existing, "enforcement": cfg.enforcement,
    }


def _off(cfg):
    if cfg.active:
        return False
    _say("off for this code base ({} has `enabled`: false)".format(config.PROJECT_FILE))
    return True


# ---- look ----


def _scan(run, args):
    cfg, terms = run.rules()
    files, skipped, missing = [], [], []
    if not _off(cfg):
        for name, data, seen in _survey(run, args.paths, cfg, terms, skipped, missing):
            if not seen.notes:
                continue
            files.append({
                "file": name,
                "language": seen.lang,
                "sha256": hashlib.sha256(data).hexdigest(),
                "comments": [
                    {
                        "index": note.index, "line": note.line, "kind": note.kind,
                        "body": note.body, "violations": [list(bad) for bad in note.bad],
                    }
                    for note in seen.notes
                ],
            })
    _show({"rules": _rules_shown(cfg), "files": files, "skipped": skipped})
    for path in missing:
        _say("skipped {}: {}".format(path, _MISSING))
    return FAILED if missing else OK


def _check(run, args):
    cfg, terms = run.rules()
    if _off(cfg):
        return OK
    skipped, missing = [], []
    count = checked = 0
    for name, _, seen in _survey(run, args.paths, cfg, terms, skipped, missing):
        checked += 1
        for note in seen.notes:
            for word, why in note.bad:
                count += 1
                print(survey.clean("{}:{}: comment {}: `{}`: {}".format(name, note.line, note.index, word, why)))
    for skip in skipped:
        _say("skipped {}: {}".format(skip["file"], skip["why"]))
    _say("{} mode: {} bad in {} files checked, {} skipped".format(cfg.mode, count, checked, len(skipped)))
    # a path that is not there beats bad words: you did not get what you asked for
    if missing:
        return FAILED
    return FOUND if count else OK


# ---- change ----


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a key is there twice")
    return out


def _shape(thing, keys, what):
    if not isinstance(thing, dict) or set(thing) != set(keys):
        raise Refused("{} must have just these keys: {}".format(what, ", ".join(keys)))


def _load_edits(run, source):
    # gives a list of (name, hash, {spot: new text})
    try:
        if source == "-":
            data = sys.stdin.buffer.read(_EDITS_CAP + 1)
        else:
            path = run.full(source)
            if not stat.S_ISREG(os.stat(path).st_mode):
                raise Refused(source + ": not a regular file")
            with open(path, "rb") as handle:
                data = handle.read(_EDITS_CAP + 1)
        if len(data) > _EDITS_CAP:
            raise Refused("the edits are too large")
        doc = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_once)
    except (OSError, ValueError, RecursionError) as error:
        raise Refused("cannot read the edits: {}".format(error)) from error

    _shape(doc, ("files",), "the edits")
    if not isinstance(doc["files"], list):
        raise Refused("`files` must be a list")
    out, seen = [], set()
    for entry in doc["files"]:
        _shape(entry, ("file", "sha256", "edits"), "each file")
        if not all(isinstance(entry[key], str) for key in ("file", "sha256")):
            raise Refused("`file` and `sha256` must be text")
        if not isinstance(entry["edits"], list):
            raise Refused("`edits` must be a list")
        name = "/".join(repo._split(run.root, entry["file"])[1])
        if name in seen:
            raise Refused(name + ": listed twice")
        seen.add(name)
        edits = {}
        for item in entry["edits"]:
            _shape(item, ("index", "body"), "each edit")
            spot = item["index"]
            if type(spot) is not int or not isinstance(item["body"], str):
                raise Refused(name + ": `index` must be a whole number and `body` must be text")
            if spot in edits:
                raise Refused("{}: comment {} is listed twice".format(name, spot))
            edits[spot] = item["body"]
        out.append((name, entry["sha256"], edits))
    return out


def _plan(run, cfg, terms, name, digest, edits):
    # check one file in full. gives the old and new bytes and the count of notes
    # with new text, or says no
    data = repo.read(run.root, name)
    if hashlib.sha256(data).hexdigest() != digest:
        raise Refused("changed since `scan`; scan it once more")
    seen = survey.look(name, data, cfg.mode, terms)
    new = edit.apply(data, seen.lang, edits)
    # `edit.apply` said yes, so each spot is one that may be changed
    old = {note.index: note.body for note in seen.notes}
    bad = []
    count = 0
    for spot, body in sorted(edits.items()):
        if body != old[spot]:
            count += 1
            for word, why in words.check(body, cfg.mode, terms, seen.names):
                bad.append("comment {}: `{}`: {}".format(spot, word, why))
    if bad:
        raise Refused("breaks the {} word rules: {}".format(cfg.mode, "; ".join(bad)))
    if new != data:
        if len(new) > repo.LIMIT:
            raise Refused("the new text is larger than 1 MiB")
        if not os.stat(os.path.join(run.base, *name.split("/"))).st_mode & 0o222:
            raise Refused("read only")
        if cfg.existing == "preserve":
            store.preview(run.root, name, edits, expect=data)
    return data, new, count


def _diff(name, old, new):
    lines = (data.decode("utf-8-sig").splitlines() for data in (old, new))
    for line in difflib.unified_diff(*lines, "a/" + name, "b/" + name, lineterm=""):
        print(survey.clean(line))


def _apply(run, args):
    cfg, terms = run.rules()
    if _off(cfg):
        return FOUND
    # this is the whole point of `leave`, so no flag gets past it
    if cfg.existing == "leave":
        _say("`existing` is `leave`: comments that are there stay as they are. "
             "set `convert` or `preserve` in {} to change them".format(config.PROJECT_FILE))
        return FOUND

    plans, refused = [], []
    for name, digest, edits in _load_edits(run, args.edits):
        try:
            data, new, count = _plan(run, cfg, terms, name, digest, edits)
        except (Refused, OSError) as error:
            refused.append((name, str(error)))
            continue
        if new != data:
            plans.append((name, edits, data, new, count))
    # one bad file means no file is changed
    if refused:
        for name, why in refused:
            _say("refused {}: {}".format(name, why))
        _say("no file was changed")
        return FOUND

    if args.dry_run:
        for name, _, data, new, _count in plans:
            _diff(name, data, new)
        _say("dry run: {} comments in {} files would change; no file was changed".format(
            sum(plan[4] for plan in plans), len(plans)))
        return OK

    applied, failed = [], []
    for name, edits, data, new, count in plans:
        done = {"file": name, "comments": count}
        try:
            if cfg.existing == "preserve":
                done["ids"] = store.preserve(run.root, name, edits, expect=data)
            else:
                repo.write(run.root, name, data, new)
        except Refused as error:
            # stop here, and tell just what was done and what was not
            failed.append({"file": name, "why": str(error)})
            break
        applied.append(done)
    left = [plan[0] for plan in plans[len(applied) + len(failed):]]
    _show({"existing": cfg.existing, "applied": applied, "failed": failed, "not_tried": left})
    return FOUND if failed else OK


# ---- the old text ----


def _picks(run, args):
    # what to act on. a bad name must not look like a win, so each one must be known
    paths = [run.full(path) for path in args.paths]
    ids = args.id or []
    # make these first: `..` and a path out of the root get a no with no look at the slips
    tests = [store._wanted(run.root, [full], None) for full in paths]
    if paths or ids:
        kept = store.records(run.root)
        # a file may be gone, as long as a slip has its name
        bad = [
            "{}: no record and no such path".format(path)
            for path, full, test in zip(args.paths, paths, tests)
            if not any(map(test, kept)) and _is_missing(full)
        ]
        have = {record["id"] for record in kept}
        bad += ["--id {}: no record has this id".format(key) for key in ids if key not in have]
        if bad:
            for line in dict.fromkeys(bad):
                _say(line)
            raise Refused("no file or record was changed")
    return {"paths": paths or None, "ids": args.id}


def _restore(run, args):
    # you can get the old text back in all six sets of rules, and when off, too
    out = store.restore(run.root, **_picks(run, args))
    _show({
        "restored": list(out.restored),
        "conflicts": [{"id": c.id, "file": c.file, "why": c.why} for c in out.conflicts],
    })
    return FOUND if out.conflicts else OK


def _retire(run, args):
    _show({"retired": store.retire(run.root, **_picks(run, args))})
    return OK


def _purge(run, args):
    _show({"purged": store.purge(run.root, **_picks(run, args))})
    return OK


def _status(run, args):
    cfg = config.load(run.root)
    doc = {"root": run.base, "rules": _rules_shown(cfg), "source": cfg.source}
    code = OK
    try:
        files = {}
        total = {store.ACTIVE: 0, store.RETIRED: 0}
        for record in store.records(run.root):
            one = files.setdefault(record["file"], dict.fromkeys(total, 0))
            one[record["status"]] += 1
            total[record["status"]] += 1
        doc["records"] = dict(total, files=files)
    except Refused as error:
        doc["records"] = {"error": str(error)}
        code = FAILED
    _show(doc)
    return code


def _parser():
    # `--root` may come in front of the verb or past it
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--root", default=argparse.SUPPRESS, metavar="DIR",
        help="project root; relative paths are then read from it",
    )
    parser = argparse.ArgumentParser(
        prog="caveman.py", parents=[common], description="Caveman code comments.",
    )
    parser.add_argument("--version", action="version", version="caveman-comments " + __version__)
    subs = parser.add_subparsers(dest="verb", required=True)

    def verb(name, run, text):
        sub = subs.add_parser(name, parents=[common], help=text, description=text)
        sub.set_defaults(run=run)
        return sub

    verb("scan", _scan, "list comments that may be rewritten, as JSON").add_argument(
        "paths", nargs="+", metavar="PATH")
    verb("check", _check, "report word rule violations; exit 1 if any").add_argument(
        "paths", nargs="+", metavar="PATH")
    apply = verb("apply", _apply, "rewrite comments as listed in an edits file")
    apply.add_argument("edits", metavar="EDITS.json", help="edits file, or - for stdin")
    apply.add_argument("--dry-run", action="store_true", help="show the diff and change nothing")
    for name, run, text in (
        ("restore", _restore, "put original comments back"),
        ("retire", _retire, "keep records but stop restoring them"),
        ("purge", _purge, "delete preservation records for good"),
    ):
        sub = verb(name, run, text)
        sub.add_argument("paths", nargs="*", metavar="PATH", help="files or folders; none means all")
        sub.add_argument("--id", action="append", help="just this record; may be given more than once")
    verb("status", _status, "show active rules and preservation records")
    # here just so `--help` lists it. `main` hands it off, so this does not read it
    subs.add_parser("hook", help="run as a host hook; see docs/HOOKS.md")
    return parser


def _is_hook(argv):
    at = 0
    if argv[:1] == ["--root"]:
        at = 2
    elif argv and argv[0].startswith("--root="):
        at = 1
    return argv[at:at + 1] == ["hook"]


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # a hook must not end in code 2 on a bad line, as hosts read that as "block"
    if _is_hook(argv):
        return hooks.main(argv)
    args = _parser().parse_args(argv)
    # a screen that can not show a char gets its code, not a crash
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    try:
        return args.run(_Run(getattr(args, "root", None)), args)
    except (Refused, OSError) as error:
        _say(str(error))
        return FAILED


if __name__ == "__main__":
    sys.exit(main())
