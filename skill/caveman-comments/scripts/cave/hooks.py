# SPDX-License-Identifier: MIT
# hooks for the hosts: tell the bot the rules, and check the notes it just wrote.
# each host shape here is one that `docs/HOSTS.md` names, but for the patch head lines.
# a hook must not break a chat, so all that goes wrong ends in `{}` and code 0.
# how it acts is set down in `docs/HOOKS.md`.
import contextlib
import hashlib
import json
import os
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import time
from collections import Counter
from dataclasses import dataclass

from . import config, repo, survey, words
from .lex import comments
from .model import LexError, Refused

EVENTS = {
    "claude": ("session-start", "subagent-start", "post-tool"),
    "codex": ("session-start", "subagent-start", "post-tool"),
    "copilot": ("session-start", "subagent-start", "post-tool", "stop"),
    "antigravity": ("session-start", "pre-invocation", "post-tool", "stop"),
    "cursor": ("session-start", "file-edit", "post-tool"),
    "devin": ("session-start",),
    "gemini": ("session-start",),
}
ALIASES = {"windsurf": "devin"}
USAGE = "usage: caveman.py [--root DIR] hook EVENT --host HOST [--opt-in]\n" + "\n".join(
    "  {}: {}".format(host, ", ".join(events)) for host, events in sorted(EVENTS.items())
)
STATE_ENV = "CAVEMAN_STATE_DIR"

# the key that names one chat, for each host
_SESSION = {
    "claude": ("session_id",),
    "codex": ("session_id",),
    "copilot": ("sessionId", "session_id"),
    "antigravity": ("conversationId",),
    "cursor": ("conversation_id",),
    "devin": ("session_id",),
    "gemini": ("session_id",),
}
_NAMES = {"session-start": "SessionStart", "subagent-start": "SubagentStart", "post-tool": "PostToolUse"}
_INPUT_CAP = 16 * 1024 * 1024
_STATE_CAP = 4 * 1024 * 1024
_STATE_AGE = 14 * 24 * 3600
_TWICE = 10  # two starts this close, in `secs`, are one start
_LOCK_WAIT = 5
_SEED_FILES = 200
_SEED_NAMES = 4000
_SEED_TIME = 8
_LINES = 20
_KEPT = 100


# ---- what the host says it did ----


@dataclass(frozen=True)
class What:
    before: object = None  # the whole old text, if we know it for sure
    spans: object = None  # (start, end) of the text put in, if known
    old: str = ""  # the text that was cut out
    whole: bool = False  # this call wrote all of the file


def _find_all(src, part):
    out, at = [], src.find(part)
    while at >= 0:
        out.append((at, at + len(part)))
        at = src.find(part, at + len(part))
    return out


def _swap(old, new):
    # one find and put: build the old text back, if there is just one way to
    def how(src):
        out, put = old, new
        if put not in src and "\r\n" in src:
            out, put = (text.replace("\r\n", "\n").replace("\n", "\r\n") for text in (out, put))
        if not put:
            # a pure cut adds no note
            return What(spans=(), old=out)
        spans = _find_all(src, put)
        if not spans:
            return What()
        if len(spans) == 1:
            return What(before=src.replace(put, out, 1), spans=tuple(spans), old=out)
        return What(spans=tuple(spans), old=out)

    return how


def _append(text):
    def how(src):
        if not text or not src.endswith(text):
            return What()
        return What(before=src[:-len(text)], spans=((len(src) - len(text), len(src)),))

    return how


def _made(src):
    return What(before="")


def _wrote(src):
    return What(whole=True)


def _unknown(src):
    return What()


def _patch(text):
    # the files in one `apply_patch` text: {path: [is new, hunks, is odd]}
    files, now, inside = {}, None, False
    for line in text.split("\n"):
        line = line[:-1] if line.endswith("\r") else line
        if line == "*** Begin Patch":
            inside, now = True, None
        elif not inside:
            continue
        elif line == "*** End Patch":
            inside = False
        elif line.startswith("*** Add File: "):
            now = line[len("*** Add File: "):]
            files[now] = [True, [], False]
        elif line.startswith("*** Update File: "):
            now = line[len("*** Update File: "):]
            files.setdefault(now, [False, [], False])
            files[now][1].append([])
        elif line.startswith("*** Delete File: "):
            files.pop(line[len("*** Delete File: "):], None)
            now = None
        elif line.startswith("*** Move to: ") and now in files:
            moved = line[len("*** Move to: "):]
            files[moved] = files.pop(now)
            now = moved
        elif line == "*** End of File" or now not in files or files[now][0]:
            continue
        elif line.startswith("@@"):
            files[now][1].append([])
        elif line[:1] in ("", " ", "+", "-"):
            files[now][1][-1].append((line[:1] or " ", line[1:]))
        else:
            files[now][2] = True
    return files


def _unpatch(hunks, odd):
    # find each hunk in the new text, and put the old lines back
    def how(src):
        lines = src.split("\n")
        bare = [line[:-1] if line.endswith("\r") else line for line in lines]
        starts = [0]
        for line in lines:
            starts.append(starts[-1] + len(line) + 1)
        swaps, spans, cut, sure, floor = [], [], [], not odd, 0
        for hunk in hunks:
            if all(sign == " " for sign, _ in hunk):
                continue
            cut.extend(text for sign, text in hunk if sign == "-")
            post = [text for sign, text in hunk if sign != "-"]
            size = len(post)
            found = [i for i in range(floor, len(bare) - size + 1) if bare[i:i + size] == post] if post else []
            if len(found) != 1:
                sure = False
                added = {text for sign, text in hunk if sign == "+" and text.strip()}
                spans.extend((starts[i], starts[i] + len(lines[i])) for i, text in enumerate(bare) if text in added)
                continue
            at = found[0]
            floor = at + size
            swaps.append((at, size, [text for sign, text in hunk if sign != "+"]))
            row = at
            for sign, _ in hunk:
                if sign == "+":
                    spans.append((starts[row], starts[row] + len(lines[row])))
                if sign != "-":
                    row += 1
        before = None
        if sure:
            for at, size, pre in reversed(swaps):
                bare[at:at + size] = pre
            before = "\n".join(bare)
        return What(before=before, spans=tuple(spans), old="\n".join(cut))

    return how


def _text(thing, key):
    value = thing.get(key) if isinstance(thing, dict) else None
    return value if isinstance(value, str) else None


def _edits(host, payload):
    # each (path, how) for one tool call. an odd shape gives naught
    if host == "claude":
        # one host reads these same hook files but sends this key; its own hook does the job
        if "tool_result" in payload and "tool_response" not in payload:
            return []
        args = payload.get("tool_input")
        path = _text(args, "file_path")
        if not path:
            return []
        if payload.get("tool_name") == "Write":
            return [(path, _wrote)]
        old, new = _text(args, "old_string"), _text(args, "new_string")
        if payload.get("tool_name") == "Edit" and old is not None and new is not None:
            # with `replace_all` at more than one spot, the old text is not sure
            return [(path, _swap(old, new))]
        return []
    if host == "codex":
        text = _text(payload.get("tool_input"), "command")
        if payload.get("tool_name") != "apply_patch" or not text:
            return []
        return [
            (path, _made if new else _unpatch(hunks, odd))
            for path, (new, hunks, odd) in _patch(text).items()
        ]
    if host == "antigravity":
        call = payload.get("toolCall")
        if payload.get("error") or not isinstance(call, dict):
            return []
        args = call.get("args")
        path = _text(args, "Path")
        if not path:
            return []
        if call.get("name") == "write_file":
            if args.get("Append") is True:
                return [(path, _append(_text(args, "Content") or ""))]
            return [(path, _made if args.get("Overwrite") is False else _wrote)]
        if call.get("name") == "edit_file":
            old, new = _text(args, "Target"), _text(args, "Replacement")
            if old is not None and new is not None:
                return [(path, _swap(old, new))]
            return [(path, _unknown)]
        return []
    if host == "cursor":
        path = _text(payload, "file_path")
        return [(path, _unknown)] if path else []
    return []


# ---- `git`, just to read ----


def _in_git(folder):
    while True:
        if os.path.lexists(os.path.join(folder, ".git")):
            return True
        up = os.path.dirname(folder)
        if up == folder:
            return False
        folder = up


def _git(root, folder, *args):
    program = shutil.which("git")
    # a `git` that sits in the code base is not one to trust
    if not program or not os.path.isabs(program) or os.path.realpath(program).startswith(os.path.join(root, "")):
        return None
    env = {key: value for key, value in os.environ.items() if key not in repo._DROP}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    env["GIT_NO_LAZY_FETCH"] = "1"  # no net
    try:
        done = subprocess.run(
            [program, "-c", "core.fsmonitor=false", *args],
            cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def _head(root, name):
    # the file as last saved in `git`, or `None`
    folder, last = os.path.split(os.path.join(root, *name.split("/")))
    if not _in_git(folder):
        return None
    return _git(root, folder, "cat-file", "blob", "HEAD:./" + last)


def _stamp(root, name):
    try:
        info = os.lstat(os.path.join(root, *name.split("/")))
    except OSError:
        return None
    return [info.st_mtime_ns, info.st_size]


def _wanted(root, name):
    parts = name.split("/")
    if any(part.lower() in repo._SKIP for part in parts[:-1]):
        return False
    return survey.is_source(os.path.join(root, *parts), parts[-1])


def _dirty(root):
    # source files not the same as in `git`, new ones first; `None` if `git` can not say
    if not _in_git(root):
        return None
    loose = _git(root, root, "ls-files", "-z", "--modified", "--others", "--exclude-standard")
    staged = _git(root, root, "diff", "--cached", "--name-only", "--relative", "--no-ext-diff", "-z")
    if loose is None or staged is None:
        return None
    found = {os.fsdecode(name) for name in (loose + staged).split(b"\0") if name}
    stamped = [(name, _stamp(root, name)) for name in found if _wanted(root, name)]
    stamped = sorted((pair for pair in stamped if pair[1]), key=lambda pair: (-pair[1][0], pair[0]))
    return [name for name, _ in stamped]


def _walk(root):
    # all source files, for a code base with no `git`. the flag says if we saw it all
    out, seen = [], 0
    for folder, folders, files in os.walk(root):
        folders[:] = sorted(f for f in folders if f.lower() not in repo._SKIP)
        for name in sorted(files):
            seen += 1
            if seen > _SEED_NAMES or len(out) > _SEED_FILES:
                return out, False
            full = os.path.join(folder, name)
            if survey.is_source(full, name):
                out.append(os.path.relpath(full, root).replace(os.sep, "/"))
        seen += len(folders)
        if seen > _SEED_NAMES:
            return out, False
    return out, True


# ---- what we keep from one hook run to the next ----


def _state_home():
    given = os.environ.get(STATE_ENV)
    if not given:
        if os.name == "nt":
            base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        else:
            base = os.environ.get("XDG_STATE_HOME") or ""
            if not os.path.isabs(base):
                base = os.path.join(os.path.expanduser("~"), ".local", "state")
        given = os.path.join(base, "caveman-comments")
    if not os.path.isabs(given):
        return None
    os.makedirs(given, mode=0o700, exist_ok=True)
    info = os.lstat(given)
    if not stat.S_ISDIR(info.st_mode) or (hasattr(os, "geteuid") and info.st_uid != os.geteuid()):
        return None
    return given


def _lock(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT | repo._NOFOLLOW, 0o600)
    end = time.monotonic() + _LOCK_WAIT
    while True:
        try:
            try:
                import fcntl
            except ImportError:
                import msvcrt

                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            if time.monotonic() > end:
                os.close(fd)
                raise
            time.sleep(0.05)


def _fresh():
    return {"seen": {}, "seeded": None, "pending": [], "held": [], "told": {}, "stamps": {}}


def _load(path):
    out = _fresh()
    try:
        fd = os.open(path, repo._READ)
        with os.fdopen(fd, "rb") as handle:
            found = json.loads(handle.read(_STATE_CAP).decode("ascii"))
    except (OSError, ValueError, RecursionError):
        return out
    if isinstance(found, dict):
        for key, blank in out.items():
            value = found.get(key)
            if key == "seeded":
                out[key] = value if type(value) is bool else None
            elif type(value) is type(blank):
                out[key] = value
    return out


def _save(path, state):
    temp = "{}.{}.tmp".format(path, secrets.token_hex(8))
    fd = os.open(temp, repo._NEW, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(json.dumps(state).encode("ascii"))
        os.replace(temp, path)
    finally:
        with contextlib.suppress(OSError):
            os.unlink(temp)


@contextlib.contextmanager
def _state(root, session):
    # with no chat name, or no safe spot to write, the state just lives for this run
    path = lock = None
    if session:
        try:
            home = _state_home()
            if home:
                key = hashlib.sha256("{}\0{}".format(root, session).encode("utf-8", "surrogatepass")).hexdigest()
                lock = _lock(os.path.join(home, key + ".lock"))
                path = os.path.join(home, key + ".json")
        except OSError as error:
            _note("no state: {}".format(error))
    try:
        state = _load(path) if path else _fresh()
        yield state
        if path:
            try:
                _save(path, state)
            except OSError as error:
                _note("state not saved: {}".format(error))
    finally:
        if lock is not None:
            os.close(lock)


def _prune():
    with contextlib.suppress(OSError):
        home = _state_home()
        if not home:
            return
        old = time.time() - _STATE_AGE
        for name in os.listdir(home):
            if name.endswith((".json", ".lock", ".tmp")):
                with contextlib.suppress(OSError):
                    path = os.path.join(home, name)
                    if os.lstat(path).st_mtime < old:
                        os.unlink(path)


# ---- check one file ----


def _key(body):
    # a note moved or set in more is still the same note
    return "\n".join(line.strip() for line in body.split("\n")).strip()


def _id(key):
    return hashlib.sha256(key.encode("utf-8", "surrogatepass")).hexdigest()


def _keys(text, lang):
    # the count of each note in a text, or `None` if it can not be read
    try:
        if isinstance(text, bytes):
            text = text.decode("utf-8")
        return Counter(_id(_key(c.body(text))) for c in comments(text, lang))
    except (LexError, UnicodeDecodeError, RecursionError):
        return None


class _File:
    # one file as it is now: all its notes, and the ones that break the rules

    def __init__(self, root, name, cfg, terms):
        data = repo.read(root, name)
        seen = survey.look(name, data, cfg.mode, terms)
        self.name, self.lang = name, seen.lang
        self.src = data.decode("utf-8")
        self.found = comments(self.src, seen.lang)
        self.all = Counter(_id(_key(c.body(self.src))) for c in self.found)
        self.bad = {}
        for note in seen.notes:
            if note.bad:
                self.bad.setdefault(_id(_key(note.body)), []).append(note)

    def marks(self):
        return {key: len(notes) for key, notes in self.bad.items()}

    def touches(self, note, spans):
        c = self.found[note.index]
        return any(c.start < end and start < c.end for start, end in spans or ())


def _fresh_notes(root, file, what, state):
    # {hash: count of new ones}, and if we are sure of it
    if what.before is not None:
        base = _keys(what.before, file.lang)
        if base is not None:
            return file.all - base, True
    head = _head(root, file.name)
    saved = None if head is None else _keys(head, file.lang)
    if what.spans is not None:
        near = Counter()
        for key, notes in file.bad.items():
            for note in notes:
                c = file.found[note.index]
                if file.touches(note, what.spans) and file.src[c.start:c.end] not in what.old:
                    near[key] += 1
        return (near if saved is None else near & (file.all - saved)), False
    seeded = state["seeded"] is True
    if saved is not None:
        return file.all - saved, seeded
    # not in `git`. old notes are known if the start of the chat took a look
    if seeded:
        return Counter(file.all), True
    return (Counter(file.all) if what.whole else Counter()), False


def _check(root, name, how, cfg, terms, state):
    try:
        file = _File(root, name, cfg, terms)
    except Refused:
        return []  # out of bounds, or not sure how to read it
    what = how(file.src)
    fresh, sure = _fresh_notes(root, file, what, state)
    told = state["seen"].get(name)
    told = told if isinstance(told, dict) else {}
    out = []
    for key, notes in file.bad.items():
        count = min(fresh[key], len(notes) - told.get(key, 0))
        if count <= 0:
            continue
        # pick the ones in the new text first, then the last ones
        order = sorted(notes, key=lambda note: (file.touches(note, what.spans), note.line))
        for note in order[-count:]:
            out.append({
                "file": name, "id": key, "line": note.line, "sure": sure,
                "bad": [[word[:40], why] for word, why in note.bad[:8]],
            })
    # all that is bad here now is old news from this point on
    state["seen"][name] = file.marks()
    stamp = _stamp(root, name)
    if stamp:
        state["stamps"][name] = stamp
    return sorted(out, key=lambda found: found["line"])


def _seed(root, cfg, terms, state):
    # note what is bad as the chat starts, so it is not laid at the feet of the bot
    names = _dirty(root)
    whole = True
    if names is None:
        if _in_git(root):
            names, whole = [], False
        else:
            names, whole = _walk(root)
    stop = time.monotonic() + _SEED_TIME
    for count, name in enumerate(names):
        if count >= _SEED_FILES or time.monotonic() > stop:
            whole = False
            break
        try:
            file = _File(root, name, cfg, terms)
        except Refused:
            continue
        if file.bad:
            state["seen"][name] = file.marks()
        state["stamps"][name] = _stamp(root, name)
    state["seeded"] = whole


def _alive(root, found, cfg, terms):
    # drop a find if the note has been fixed since, and get its line as of now
    files, out, used = {}, [], Counter()
    for item in found:
        name = item["file"]
        if name not in files:
            try:
                files[name] = _File(root, name, cfg, terms)
            except Refused:
                files[name] = None
        notes = files[name].bad.get(item["id"], []) if files[name] else []
        at = used[name, item["id"]]
        if at < len(notes):
            used[name, item["id"]] += 1
            out.append(dict(item, line=notes[-1 - at].line))
    return sorted(out, key=lambda item: (item["file"], item["line"]))


# ---- what we say ----


def _listed(found, room):
    lines = [
        "- {}:{}: {}".format(
            item["file"], item["line"],
            ", ".join("`{}` ({})".format(word, why) for word, why in item["bad"]),
        )
        for item in found[:room]
    ]
    if len(found) > room:
        lines.append("- and {} more".format(len(found) - room))
    return [survey.clean(line)[:300] for line in lines]


def _report(found, hold):
    # one head for each mode, as two roots may not have the same one
    groups = {}
    for item in found:
        groups.setdefault(item["mode"], []).append(item)
    head = "Caveman Comments: new or changed comments break the `{}` word rules."
    if hold:
        head = (
            "Caveman Comments: `enforcement` is `strict`. These new or changed comments break the "
            "`{}` word rules and need a rewrite before the work is done."
        )
    out = []
    for mode, items in groups.items():
        # the groups share the room; a short one leaves what it does not use
        room = max(_LINES // len(groups), _LINES - (len(found) - len(items)))
        out.extend([head.format(mode), *_listed(items, room)])
    out.append("Words are one syllable; code names go in backticks. Each comment is reported once.")
    return "\n".join(out)


def _quoted(path):
    # `path` as one shell word, or `None` if we can not be sure of it
    if survey.clean(path) != path:
        return None
    odd = '"$`%' if os.name == "nt" else '"$`\\!'
    if not any(char in path for char in odd):
        return '"{}"'.format(path)
    return None if os.name == "nt" else shlex.quote(path)


def _rules(root, host, cfg):
    script = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "caveman.py")
    run = '"{}" "{}"'.format(sys.executable or "python3", script)
    out = [
        "Caveman Comments is on in `{}`: mode `{}`, existing `{}`, enforcement `{}`.".format(
            os.path.basename(root), cfg.mode, cfg.existing, cfg.enforcement),
        "New and changed source comments are written as caveman speech: short blunt statements, "
        "concrete words, no filler, and technically true.",
        "Every word has one syllable, with no exceptions." if cfg.mode == "strict" else
        "Every word has one syllable; listed technical terms and acronyms also pass.",
        "Code names go in backticks and are not checked.",
        {
            "leave": "Comments that were already there stay as they are.",
            "convert": "Old comments may be rewritten with `scan` and `apply`; the old text is not kept.",
            "preserve": "Old comments may be rewritten with `scan` and `apply`, which keeps the old "
                        "text for `restore`.",
        }[cfg.existing],
        "Licence, tool directive, doc tag, TODO and URL comments and commented-out code stay as they are.",
        "A comment that cannot be made both short and true stays in plain English.",
    ]
    # name the root, as the shell may not be in it when this is run
    spot = _quoted(root)
    if spot:
        out.append("Command line checker: {} --root {} check PATH".format(run, spot))
        out.append("The checker reads a relative PATH from the `--root` folder.")
    else:
        out.append("Command line checker, run in the project folder: {} check PATH".format(run))
    if "post-tool" not in EVENTS[host]:
        out.append("No hook checks edits in this host; the checker is run by hand after comments change.")
    return "\n".join(survey.clean(line) for line in out)


def _context(host, event, text):
    if host == "antigravity":
        return {"injectSteps": [{"userMessage": text}]}
    if host == "copilot":
        return {"additionalContext": text}
    if host == "cursor":
        return {"additional_context": text}
    return {"hookSpecificOutput": {"hookEventName": _NAMES[event], "additionalContext": text}}


# ---- each kind of call ----


def _folder(path):
    if isinstance(path, str) and "\0" not in path and os.path.isabs(path) and os.path.isdir(path):
        return os.path.abspath(path)
    return None


class _Call:
    def __init__(self, host, event, payload, root, opt_in):
        self.host, self.event, self.payload = host, event, payload
        self.cwd = _folder(payload.get("cwd")) or os.getcwd()
        self.session = next((v for v in (_text(payload, key) for key in _SESSION[host]) if v), None)
        spots = payload.get({"antigravity": "workspacePaths", "cursor": "workspace_roots"}.get(host, ""))
        spots = [s for s in map(_folder, spots if isinstance(spots, list) else []) if s]
        if root is not None:
            spots = [os.path.abspath(root)]
        spots = spots or [self.cwd]
        self.spots = {spot: survey.find_root(spot) for spot in spots}
        # just the roots where the rules say a hook may act
        self.rules = {}
        for top in dict.fromkeys(self.spots.values()):
            try:
                cfg = config.load(top)
                if cfg.enforcement == "off" or not cfg.active or (opt_in and cfg.enabled is not True):
                    continue
                terms = words.load_terms(top) if cfg.mode == "practical" else frozenset()
            except Refused as error:
                _note(str(error))
                continue
            self.rules[top] = (cfg, terms)

    def place(self, path):
        # the root that holds `path`, and its name from there
        if "\0" in path:
            return None
        full = path if os.path.isabs(path) else os.path.join(self.cwd, path)
        # a spot may be reached by a link; links down in the root are still not let in
        for spot, top in self.spots.items():
            head = os.path.join(spot, "")
            if full.startswith(head) and not full.startswith(os.path.join(top, "")):
                full = os.path.join(os.path.realpath(spot), full[len(head):])
        for top in sorted(self.rules, key=len, reverse=True):
            try:
                return top, "/".join(repo._split(top, full)[1])
            except Refused:
                continue
        return None

    def start(self):
        texts = []
        who = _text(self.payload, "agent_id") or _text(self.payload, "agentId")
        if self.event == "session-start":
            who = _text(self.payload, "source") or ""
            _prune()
        for top, (cfg, terms) in self.rules.items():
            with _state(top, self.session) as state:
                if self.event == "session-start" and state["seeded"] is None and "post-tool" in EVENTS[self.host]:
                    _seed(top, cfg, terms, state)
                if who is not None:
                    # the same hook set up twice should speak once
                    mark = "{}:{}:{}".format(self.host, self.event, who)
                    last = state["told"].get(mark)
                    now = time.time()
                    if isinstance(last, float) and 0 <= now - last < _TWICE:
                        continue
                    state["told"][mark] = now
            texts.append(_rules(top, self.host, cfg))
        if not texts:
            return {}
        return _context(self.host, self.event, "\n\n".join(texts))

    def targets(self):
        # {root: [(name, how)]}
        out = {}
        if self.host == "copilot":
            # we do not know what `toolArgs` holds for it, so ask `git` what changed
            if self.payload.get("toolName") in ("edit", "create"):
                for top in self.rules:
                    out[top] = [(name, _unknown) for name in _dirty(top) or ()]
            return out
        for path, how in _edits(self.host, self.payload):
            placed = self.place(path)
            if placed:
                out.setdefault(placed[0], []).append((placed[1], how))
        return out

    def after(self):
        now, hold, soft = [], [], []
        for top, edits in self.targets().items():
            cfg, terms = self.rules[top]
            with _state(top, self.session) as state:
                if self.host == "copilot":
                    edits = [
                        (name, how) for name, how in edits
                        if state["stamps"].get(name) != _stamp(top, name)
                    ][:_SEED_FILES]
                found = []
                for name, how in edits:
                    found.extend(_check(top, name, how, cfg, terms, state))
                if not found:
                    continue
                strict = cfg.enforcement == "strict"
                if self.host in ("antigravity", "cursor"):
                    state["pending"] = (state["pending"] + found)[-_KEPT:]
                if strict and self.host in ("antigravity", "copilot"):
                    state["held"] = (state["held"] + [f for f in found if f["sure"]])[-_KEPT:]
                for item in self.shown(top, found):
                    now.append(item)
                    (hold if strict and item["sure"] else soft).append(item)
        if self.host in ("antigravity", "cursor") or not now:
            return {}  # told at the next step that can take text
        if self.host == "copilot":
            return _context(self.host, self.event, _report(now, False))
        out = _context(self.host, self.event, _report(soft, False)) if soft else {}
        if hold:
            out.update({"decision": "block", "reason": _report(hold, True)})
        return out

    def drain(self, box):
        # take what is kept in `box` for this chat, less what has since been fixed
        out = []
        for top, (cfg, terms) in self.rules.items():
            if box == "held" and cfg.enforcement != "strict":
                continue
            with _state(top, self.session) as state:
                items = [i for i in state[box] if _is_find(i)]
                state[box] = []
                found = _alive(top, items, cfg, terms)
            if found:
                out.extend(self.shown(top, found))
        return out

    def shown(self, top, found):
        # each find takes the mode of its root as of now, so old state needs none.
        # with two or more roots, a short name does not say which one
        mode, many = self.rules[top][0].mode, len(self.rules) > 1
        return [
            dict(item, mode=mode, file=os.path.join(top, item["file"]) if many else item["file"])
            for item in found
        ]

    def flush(self):
        found = self.drain("pending")
        if not found:
            return {}
        return _context(self.host, self.event, _report(found, False))

    def stop(self):
        # once we have made the bot go on, do not do it twice in a row
        busy = self.payload.get("continuationActive" if self.host == "antigravity" else "stop_hook_active")
        found = self.drain("held")
        if busy or not found:
            return {}
        word = "continue" if self.host == "antigravity" else "block"
        return {"decision": word, "reason": _report(found, True)}


def _is_find(item):
    return (
        isinstance(item, dict)
        and isinstance(item.get("file"), str)
        and isinstance(item.get("id"), str)
        and isinstance(item.get("bad"), list)
    )


def run(host, event, payload, root=None, opt_in=False):
    # what to say back to one hook call, as a `dict`
    host = ALIASES.get(host, host)
    if event not in EVENTS.get(host, ()) or not isinstance(payload, dict):
        return {}
    call = _Call(host, event, payload, root, opt_in)
    if not call.rules:
        return {}
    if event in ("session-start", "subagent-start"):
        return call.start()
    if event == "pre-invocation" or (host == "cursor" and event == "post-tool"):
        return call.flush()
    if event == "stop":
        return call.stop()
    return call.after()


# ---- the door ----


def _note(text):
    with contextlib.suppress(OSError, ValueError):
        print("caveman: " + survey.clean(text), file=sys.stderr)


def _args(argv):
    host = event = root = None
    opt_in = False
    rest = iter(argv)
    for arg in rest:
        name, joined, value = arg.partition("=")
        if name in ("--host", "--root"):
            value = value if joined else next(rest, None)
            if name == "--host":
                host = value
            else:
                root = value
        elif arg == "--opt-in":
            opt_in = True
        elif arg == "hook":
            continue
        elif event is None and not arg.startswith("-"):
            event = arg
        else:
            raise Refused("unknown argument: " + arg)
    host = ALIASES.get(host, host)
    if host not in EVENTS or event not in EVENTS[host]:
        raise Refused("no hook for host {!r} and event {!r}".format(host, event))
    return host, event, root, opt_in


def main(argv):
    # `argv` is the whole line past the script name. the code is 0 come what may
    if "-h" in argv or "--help" in argv:
        print(USAGE)
        return 0
    out = {}
    try:
        host, event, root, opt_in = _args(argv)
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        data = stream.read(_INPUT_CAP + 1)
        if len(data) > _INPUT_CAP:
            raise Refused("the hook input is too large")
        if isinstance(data, bytes):
            data = data.decode("utf-8-sig")
        out = run(host, event, json.loads(data), root, opt_in)
    except Exception as error:  # noqa: BLE001
        _note("hook skipped: {}: {}".format(type(error).__name__, error))
    with contextlib.suppress(OSError, ValueError):
        # plain `ASCII`, so no odd char gets to the host
        print(json.dumps(out, ensure_ascii=True))
    return 0
