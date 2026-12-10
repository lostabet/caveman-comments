#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Put skill where host look for it. Take it out again. Host paths come from `docs/HOSTS.md`.
# Plan all first, then write. One "no" means no file gets touched.
# Main way in is `npx skills add`. This file is the spare way: no net, no Node, rule that is
# on all the time, and text for an Ollama `Modelfile`.
#
# Context hooks (`--hooks`, Claude Code only, off unless asked): copy
# `hooks/caveman_comments_context.py` next to Claude settings and add three hook entries
# (SessionStart, SubagentStart, UserPromptSubmit) to Claude `settings.json`. Those hooks only
# add the skill rules as context; they never block or check code. Owner approved just these
# three (Option 1 in `docs/ENFORCEMENT_GATE.md`). Ug no add other events here.
# Only our own entries get added or removed. Every other key and every other hook in
# `settings.json` stay, in same order. Careful: file get written back with 2-space indent, so
# its spacing may change even though its content does not.
# Codex: this tool does NOT write Codex hook files. Codex CLI 0.166.0 make user trust each hook
# with `/hooks` by hand, so writing one quietly would do nothing good. Install prints a note
# that point to `docs/INSTALL.md` instead.
import argparse
import hashlib
import json
import math
import os
import re
import secrets
import stat
import sys
from dataclasses import dataclass, field

if sys.version_info < (3, 9):
    sys.exit("install.py needs Python 3.9 or newer")

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "skills", "caveman-comments")

NAME = "caveman-comments"
AGENTS = ("antigravity", "claude", "copilot", "codex", "cursor", "windsurf", "gemini", "generic")
ALIASES = {"chatgpt": "codex", "devin": "windsurf", "ollama": "generic"}
RECORD = ".install.json"  # What we put where. Sits with skill.
NPX = "npx skills add lostabet/caveman-comments"  # The main way in.
NOT_OURS = "it may come from `{}`; keep that copy and skip install.py, or remove it first".format(NPX)
BEGIN = "<!-- caveman-comments:begin -->"
END = "<!-- caveman-comments:end -->"
_CAP = 16 * 1024 * 1024
_AGENTS_MD_CAP = 32 * 1024
_REPARSE = 0x400  # How `Windows` marks link.
_NEW = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)

# Context hook script in the clone, and the name it get in Claude's `hooks/` folder. Ug rename
# the file in the repo? Rename here too, or `--hooks` refuse with "the clone is not whole".
HOOK_NAME = "caveman_comments_context.py"
HOOK_SOURCE = os.path.join(HERE, "hooks", HOOK_NAME)
# The only events `--hooks` may add. Same three as `hooks/hooks.json`. Owner approved no others.
HOOK_EVENTS = ("SessionStart", "SubagentStart", "UserPromptSubmit")
# Seconds Claude Code wait for one hook run. Script read one small file, so 10 s is lots.
HOOK_TIMEOUT = 10
# Key in `.install.json` (per agent) that list the hooks we added. NOT "hooks": that key mean
# "made by old engine v1" and make install refuse (see `install`).
HOOK_KEY = "context_hooks"
# Chars that break a path put inside "..." in a shell command line. Path with one of these?
# Refuse, do not guess at quoting.
_SHELL_BAD = ('"', "$", "`", "\\", "\n", "\r")


class Refused(Exception):
    pass


def clean(text):
    # No sneaky screen codes from file names.
    return "".join(c if c == "\t" or c.isprintable() else repr(c)[1:-1] for c in text)


# ---- read with care ----


def _digest(data):
    # `git` may swap line ends on some hosts, so they do not count
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _read(path):
    # the bytes of a file, or `None` if there is no file
    try:
        info = os.stat(path)
        if not stat.S_ISREG(info.st_mode):
            raise Refused(path + " is not a plain file")
        with open(path, "rb") as handle:
            data = handle.read(_CAP + 1)
    except FileNotFoundError:
        if os.path.islink(path):
            raise Refused(path + " is a link to a file that is not there") from None
        return None
    except OSError as error:
        raise Refused("{} cannot be read: {}".format(path, error)) from error
    if len(data) > _CAP:
        raise Refused(path + " is too large")
    return data


def _is_link(path):
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & _REPARSE)


def _no_links(base, path):
    # a code base from some place else must not lead a write out of it
    here = base
    for part in os.path.relpath(path, base).split(os.sep):
        here = os.path.join(here, part)
        if _is_link(here):
            raise Refused(here + " is a link")


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a key is there twice")
    return out


def _no_const(text):
    raise ValueError(text + " is not `JSON`")


def _finite(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text + " is too large")
    return value


def _parse(data, path):
    # one `JSON` map, or say no. notes or a loose `,` in it mean no, too
    try:
        doc = json.loads(
            data.decode("utf-8-sig"), object_pairs_hook=_once,
            parse_constant=_no_const, parse_float=_finite,
        )
    except (ValueError, RecursionError) as error:
        raise Refused("{} cannot be parsed, so it is left as it is: {}".format(path, error)) from error
    if not isinstance(doc, dict):
        raise Refused(path + " must hold one `JSON` object")
    return doc


# ---- the plan ----


class Plan:
    def __init__(self):
        self.steps = []  # (path, new bytes or `None` to drop it, old bytes)
        self.folders = []  # to drop once blank, deep ones first
        self.notes = []

    def put(self, path, new):
        old = _read(path)
        if old == new:
            return
        if old is not None and not os.stat(path).st_mode & 0o222:
            raise Refused(path + " is read only")
        if old is None:
            up = os.path.dirname(path)
            while not os.path.lexists(up):
                up = os.path.dirname(up)
            if not os.path.isdir(up):
                raise Refused(up + " is in the way: it is not a folder")
        self.steps.append((path, new, old))

    def drop(self, path):
        self.put(path, None)

    def lines(self, dry):
        out = []
        for path, new, old in self.steps:
            verb = "delete" if new is None else "create" if old is None else "change"
            out.append("{}{} {}".format("would " if dry else "", verb, path))
        out.extend("{}remove folder {}".format("would " if dry else "", path) for path in self.folders)
        return [clean(line) for line in out]

    def run(self):
        done = []
        try:
            for path, new, old in self.steps:
                if _read(path) != old:
                    raise Refused(path + " changed while we worked")
                _set(path, new)
                done.append((path, old))
        except (OSError, Refused) as error:
            stuck = []
            for path, old in reversed(done):
                try:
                    _set(path, old)
                except OSError:
                    stuck.append(path)
            tail = "; could not put back: " + ", ".join(stuck) if stuck else "; all files were put back"
            raise Refused("write failed: {}{}".format(error, tail)) from error
        for path in self.folders:
            try:
                os.rmdir(path)
            except OSError as error:
                self.notes.append("folder not removed: {}".format(error))


def _set(path, data):
    # swap in the new file in one go, and keep who may read it
    if data is None:
        os.unlink(path)
        return
    try:
        mode = stat.S_IMODE(os.stat(path).st_mode)
    except FileNotFoundError:
        mode = None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = "{}.{}.tmp".format(path, secrets.token_hex(8))
    fd = os.open(temp, _NEW, 0o666 if mode is None else 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        if mode is not None:
            os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.lexists(temp):
            os.unlink(temp)


# ---- what goes where ----


@dataclass
class Spot:
    agent: str
    scope: str
    base: str  # Your home, or top of project.
    skill: str
    own: dict = field(default_factory=dict)  # Files we make whole: path to text.
    block: object = None  # File of yours where we add one marked part.
    stale: tuple = ()  # Files that may hold old marked part.
    notes: list = field(default_factory=list)
    usual: str = ""  # Stock skill path, when host home was moved.
    settings: str = ""  # Claude `settings.json` that `--hooks` edit. Empty for other hosts.
    hook_script: str = ""  # Where `--hooks` put the hook script. Empty for other hosts.

    def where(self):
        # Folder where rules go, if host has such file.
        paths = list(self.own) + ([self.block] if self.block else [])
        return self.rel(os.path.dirname(paths[0])) if paths else None

    def rel(self, path):
        try:
            return os.path.relpath(path, self.base).replace(os.sep, "/")
        except ValueError:
            return path  # Not on same drive.

    def safe(self, path):
        # Where to read and write your file. Link you made at home is kept.
        if self.scope == "project":
            _no_links(self.base, path)
        elif os.path.islink(path):
            return os.path.realpath(path) if os.path.exists(path) else path
        return path

    def about(self):
        # Short rule host reads at start of each chat. Project path stays relative, so file can be shared.
        where = self.rel(self.skill) if self.scope == "project" else self.skill.replace(os.sep, "/")
        return (
            "## Caveman Comments\n\n"
            "Active rule: whenever you write or change source-code comments and documentation, read `{}/SKILL.md` and write\n"
            "every explanation of the code (file headers, function descriptions, block comments, inline comments,\n"
            "docstrings, and the prose of doc comments) in that caveman style, and document the code thoroughly.\n"
            "Keep your chat replies, reasoning, commit messages, READMEs, identifiers, code, doc tags and types,\n"
            "and error messages in normal English. If the project root has `.caveman.json`\n"
            "with `\"enabled\": false`, write comments as you normally would.\n"
        ).format(where)


def _home():
    home = os.path.expanduser("~")
    if not os.path.isabs(home) or not os.path.isdir(home):
        raise Refused("cannot find your home folder")
    return os.path.normpath(home)


def _moved(var, usual):
    # a host home set by hand, and if it is not the stock one
    given = os.environ.get(var)
    if not given:
        return usual, False
    if not os.path.isabs(given):
        raise Refused(var + " must be a full path")
    given = os.path.normpath(given)
    return given, os.path.realpath(given) != os.path.realpath(usual)


def _front(head, text):
    return "---\n{}\n---\n\n{}".format(head, text) if head else text


def _find_root(start):
    # Walk up to folder with `.git`. None found? Use where you stand.
    here = start
    while not os.path.exists(os.path.join(here, ".git")):
        up = os.path.dirname(here)
        if up == here:
            return start
        here = up
    return here


def spot_for(agent, scope, project=None):
    user = scope == "user"
    if user:
        base = _home()
    else:
        base = os.path.realpath(project if project is not None else _find_root(os.getcwd()))
        if not os.path.isdir(base):
            raise Refused(base + " is not a folder")
        if base == os.path.realpath(_home()):
            raise Refused("your home folder is not a project; use `--scope user`")

    def at(*parts):
        return os.path.join(base, *parts)

    spot = Spot(agent, scope, base, "")
    note = spot.notes.append

    def skills(*parts):
        spot.skill = at(*parts, "skills", NAME)

    def rules(path, head=""):
        spot.own[path] = head  # Text filled in once skill path known.

    if agent == "claude":
        folder = at(".claude")
        if user:
            given, moved = _moved("CLAUDE_CONFIG_DIR", folder)
            if moved:
                spot.usual = os.path.join(folder, "skills", NAME)
                folder = given
                note("`CLAUDE_CONFIG_DIR` is set: all files go there. Uninstall with the same value.")
        spot.skill = os.path.join(folder, "skills", NAME)
        rules(os.path.join(folder, "rules", NAME + ".md"))
        # Claude read hooks from `settings.json` in this same folder (user: `~/.claude` or
        # `CLAUDE_CONFIG_DIR`; project: `.claude`). Used only with `--hooks`.
        spot.settings = os.path.join(folder, "settings.json")
        spot.hook_script = os.path.join(folder, "hooks", HOOK_NAME)
    elif agent == "antigravity":
        top = (".gemini", "config") if user else (".agents",)
        skills(*top)
        rules(at(*top, "rules", NAME + ".md"), "trigger: always_on")
    elif agent == "copilot":
        top = ".copilot" if user else ".github"
        skills(top)
        folder = at(top)
        if user:
            folder, _ = _moved("COPILOT_HOME", folder)
        rules(os.path.join(folder, "instructions", NAME + ".instructions.md"), 'applyTo: "**"')
    elif agent == "codex":
        skills(".agents")
        folder = base
        if user:
            folder, _ = _moved("CODEX_HOME", at(".codex"))
        plain, over = (os.path.join(folder, name) for name in ("AGENTS.md", "AGENTS.override.md"))
        spot.block, spot.stale = (over, (plain,)) if os.path.lexists(over) else (plain, (over,))
        if spot.block == over:
            note("AGENTS.override.md hides AGENTS.md, so the rule goes in the override file.")
    elif agent == "cursor":
        skills(".cursor")
        if not user:
            rules(at(".cursor", "rules", NAME + ".mdc"), "alwaysApply: true")
    elif agent == "windsurf":
        if user:
            skills(".config", "devin")
        else:
            skills(".devin")
        rules(at(".devin", "rules", NAME + ".md"), "trigger: always_on")
        note("This targets Devin Desktop (Devin Local). Legacy Cascade is not a target.")
    elif agent == "gemini":
        skills(".gemini")
        spot.block = at(".gemini", "GEMINI.md") if user else at("GEMINI.md")
    else:
        spot.skill = at("." + NAME, NAME)
        for name in ("SYSTEM.txt", "Modelfile.system"):
            spot.own[at("." + NAME, name)] = ""
    for path in list(spot.own):
        if agent != "generic":
            spot.own[path] = _front(spot.own[path], spot.about())
    return spot


def _prompt():
    # Bare chat bot cannot read files, so all rules go in one text.
    parts = []
    for name in ("SKILL.md", "references/style.md"):
        data = _read(os.path.join(SOURCE, *name.split("/")))
        if data is None:
            raise Refused("the clone is not whole: no " + name)
        text = data.decode("utf-8").replace("\r\n", "\n")
        if text.startswith("---\n"):
            text = text.split("\n---\n", 1)[1].lstrip("\n")
        parts.append(text)
    text = "\n".join(parts)
    if '"""' in text or text.endswith('"'):
        raise Refused("the rules text cannot go in a `Modelfile`")
    return text


# ---- the list of what we put ----


def _fresh():
    return {"tool": NAME, "version": 1, "files": {}, "folders": [], "agents": {}}


def _texts(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _table(value, kind):
    return isinstance(value, dict) and all(isinstance(item, kind) for item in value.values())


def _good_part(name):
    parts = name.split("/")
    return all(part not in ("", ".", "..") for part in parts) and "\\" not in name and ":" not in name


def _load_record(spot):
    path = os.path.join(spot.skill, RECORD)
    data = _read(path)
    if data is None:
        return None
    doc = _parse(data, path)
    good = (
        doc.get("tool") == NAME and doc.get("version") == 1 and set(doc) == set(_fresh())
        and _table(doc["files"], str) and all(map(_good_part, doc["files"]))
        and _texts(doc["folders"]) and _table(doc["agents"], dict)
    )
    for one in doc["agents"].values() if good else ():
        blocks = one.get("block", {})
        good = good and (
            isinstance(one.get("at", ""), str)
            and _table(one.get("own", {}), str)
            and _table(blocks, dict)
            and all(
                isinstance(b.get("digest"), str) and b.get("pad") in (0, 1, 2) and type(b.get("made")) is bool
                for b in blocks.values()
            )
            and _good_hooks(one.get(HOOK_KEY, {"commands": {}, "script": "", "created": [], "made": False}))
        )
    if not good:
        raise Refused(path + " is not a record this tool made")
    return doc


def _good_hooks(entry):
    # Shape check for the `context_hooks` part of a record. Wrong shape? Record is not ours
    # (or was edited), so `_load_record` refuse, and nothing in `settings.json` get touched.
    # commands: event name to exact command text we added. script: digest of the copied
    # hook script. created: keys we made in `settings.json` ("hooks", "hooks/<event>").
    # made: True when this tool made `settings.json` itself.
    return (
        isinstance(entry, dict) and set(entry) == {"commands", "script", "created", "made"}
        and _table(entry["commands"], str) and set(entry["commands"]) <= set(HOOK_EVENTS)
        and isinstance(entry["script"], str) and _texts(entry["created"]) and type(entry["made"]) is bool
    )


def _same_place(spot, one):
    # `claude` rules sit by the skill, so they can not stray from the list
    if spot.agent != "claude" and one.get("at") not in (None, spot.where()):
        raise Refused(
            "the rules file for {} was put in `{}`. set `CODEX_HOME` or `COPILOT_HOME` as it was then"
            .format(spot.agent, one["at"]))


def _overlap(one, two):
    one, two = (os.path.normcase(os.path.join(os.path.realpath(path), "")) for path in (one, two))
    return one.startswith(two) or two.startswith(one)


def _check_skill_folder(spot):
    if spot.scope == "project":
        _no_links(spot.base, spot.skill)
    elif _is_link(spot.skill):
        raise Refused("{} is a link; it is not ours to change. {}".format(spot.skill, NOT_OURS))


def _in_skill(spot, name):
    path = os.path.join(spot.skill, *name.split("/"))
    _no_links(spot.skill, path)
    return path


def _source_files():
    out = {}
    for folder, folders, names in os.walk(SOURCE):
        folders[:] = sorted(f for f in folders if f != "__pycache__")
        for name in sorted(names):
            if name.endswith((".pyc", ".pyo", ".tmp")) or name in (RECORD, ".DS_Store"):
                continue
            path = os.path.join(folder, name)
            out[os.path.relpath(path, SOURCE).replace(os.sep, "/")] = _read(path)
    if "SKILL.md" not in out or "references/style.md" not in out:
        raise Refused("the clone is not whole: no skill in " + SOURCE)
    return out


# ---- the marked part in a file of yours ----


def _span(text, path):
    starts, ends, at = [], [], 0
    for line in text.splitlines(keepends=True):
        word = line.lstrip("﻿").strip()
        if word == BEGIN:
            starts.append(at)
        elif word == END:
            ends.append(at + len(line))
        at += len(line)
    if not starts and not ends:
        return None
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise Refused(path + ": the caveman marks are broken; fix them by hand")
    return starts[0], ends[0]


def _part_digest(text):
    return _digest(text.strip().encode("utf-8"))


def _text_of(path):
    data = _read(path)
    if data is None:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise Refused("{} is not UTF-8, so it is left as it is".format(path)) from error


def _add_part(plan, spot, path, body, known):
    real = spot.safe(path)
    old = _text_of(real)
    text = old or ""
    eol = "\r\n" if "\r\n" in text else "\n"
    part = "{}\n{}{}\n".format(BEGIN, body, END).replace("\n", eol)
    found = _span(text, path)
    if found:
        now = text[found[0]:found[1]]
        wants = _part_digest(part)
        if _part_digest(now) not in (wants, known and known["digest"]):
            raise Refused(path + ": the caveman part was changed by hand; move your text out of it first")
        new = text if _part_digest(now) == wants else text[:found[0]] + part + text[found[1]:]
        pad = known["pad"] if known else 0
        made = known["made"] if known else False
    else:
        pad = 0 if text in ("", "﻿") else 1 if text.endswith("\n") else 2
        new = text + eol * pad + part
        made = old is None
    plan.put(real, new.encode("utf-8"))
    return {"digest": _part_digest(part), "pad": pad, "made": made}, len(new.encode("utf-8"))


def _cut_part(plan, spot, path, body, known):
    real = spot.safe(path)
    text = _text_of(real)
    if text is None:
        return
    found = _span(text, path)
    if not found:
        return
    now = text[found[0]:found[1]]
    if _part_digest(now) not in (_part_digest(BEGIN + "\n" + body + END), known and known["digest"]):
        plan.notes.append("left {}: the caveman part was changed by hand".format(path))
        return
    head, tail = text[:found[0]], text[found[1]:]
    eol = "\r\n" if "\r\n" in text else "\n"
    pad = known["pad"] if known else 0
    if not tail:
        # drop the gap we put in, so the file is as it was
        if pad and head.endswith(eol * pad):
            head = head[:-len(eol) * pad]
    elif head.endswith(eol * 2):
        head = head[:-len(eol)]
    new = head + tail
    if known and known["made"] and new in ("", "﻿"):
        plan.drop(real)
    else:
        plan.put(real, new.encode("utf-8"))


# ---- context hooks (`--hooks`, Claude Code only) ----


def _shell_path(path):
    '''Give back `path` with `/` slashes, safe to put inside "..." in a hook command.

    Claude Code run hook commands in a shell (`bash`, also Git Bash on Windows). Inside "...",
    a `"`, `$`, backtick or backslash change what the shell do, and a line break end the
    command. Path with one of those? Refuse, so no half-quoted command land in settings.

    Raises:
        Refused: path hold one of `_SHELL_BAD`. Nothing is written then.
    '''
    text = path.replace(os.sep, "/")
    if any(bad in text for bad in _SHELL_BAD):
        raise Refused("{} cannot go in a hook command: it holds a quote, `$`, backtick, backslash or line break"
                      .format(path))
    return text


def hook_command(spot, event):
    '''Make the command line Claude Code run for one context hook `event`.

    Project scope use `$CLAUDE_PROJECT_DIR` (Claude Code set it to project root), so the
    committed `.claude/settings.json` hold no path from one person's computer and work for
    every teammate. User scope use full paths. `--skill` point the script at the installed
    `SKILL.md`, because the copied script sit away from the repo layout it would guess.

    Args:
        spot: `Spot` for `claude`.
        event: one of `HOOK_EVENTS`.

    Returns:
        str: `python3 -I "<script>" EVENT --skill "<skill folder>/SKILL.md"`.

    Raises:
        Refused: a path can not be quoted safely (see `_shell_path`).
    '''
    if spot.scope == "project":
        script = "$CLAUDE_PROJECT_DIR/" + _shell_path(spot.rel(spot.hook_script))
        skill = "$CLAUDE_PROJECT_DIR/" + _shell_path(spot.rel(spot.skill))
    else:
        script = _shell_path(spot.hook_script)
        skill = _shell_path(spot.skill)
    return 'python3 -I "{}" {} --skill "{}/SKILL.md"'.format(script, event, skill)


def _hook_group(command):
    # One matcher group with one command hook, the shape Claude `settings.json` want. Same
    # dict is used to add and to find our entry again, so Ug change it in one place only.
    return {"hooks": [{"type": "command", "command": command, "timeout": HOOK_TIMEOUT}]}


def _settings_bytes(doc):
    # Write settings back: 2-space indent, keys in the order they came, non-ASCII kept as is.
    return (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _load_settings(path):
    # Give back (bytes, parsed dict). No file? (None, {}). Not one JSON object, a key twice,
    # or a comment in it? `_parse` raise Refused, so the file is never rewritten from a guess.
    data = _read(path)
    if data is None:
        return None, {}
    return data, _parse(data, path)


def _add_hooks(plan, spot, one):
    '''Plan the `--hooks` install: copy hook script, add three entries to `settings.json`.

    What change:
        - `<claude folder>/hooks/caveman_comments_context.py` made, or updated when its bytes
          still match what we put there last time.
        - `settings.json`: under `hooks`, for each of `HOOK_EVENTS`, one group with our
          command is added at the END of that event's list. Same group there already? Not
          added twice. Earlier install left a group with an older command (other path)? That
          old group of ours is taken out, so only one copy run.
    What stays: every other key, every other event, every other group, in the same order.
    File is written only when its content really change; then spacing become 2-space indent.

    Args:
        plan: `Plan` to add steps and notes to. Nothing is written here.
        spot: `Spot` for `claude`.
        one: this agent's part of `.install.json`. Its `context_hooks` entry get set.

    Raises:
        Refused: no hook script in the clone; script at target changed by hand or not ours;
            `settings.json` not parseable; `hooks` or an event in it not the JSON type
            Claude want; a path that can not be quoted. Any refusal mean NO file changes.
    '''
    source = _read(HOOK_SOURCE)
    if source is None:
        raise Refused("the clone is not whole: no hooks/" + HOOK_NAME)
    known = one.get(HOOK_KEY)
    script = spot.safe(spot.hook_script)
    old = _read(script)
    if old is None or _digest(old) != _digest(source):
        # File there and not what we wrote last time? It is somebody else's. Hands off.
        if old is not None and (not known or _digest(old) != known["script"]):
            raise Refused(spot.hook_script + " was changed by hand or is not ours; move it first")
        plan.put(script, source)

    settings = spot.safe(spot.settings)
    data, doc = _load_settings(settings)
    start = _settings_bytes(doc)
    created = set(known["created"]) if known else set()
    hooks = doc.get("hooks")
    if hooks is None:
        hooks = doc["hooks"] = {}
        created.add("hooks")
    elif not isinstance(hooks, dict):
        raise Refused(spot.settings + ": `hooks` is not a JSON object, so the file is left as it is")
    commands = {}
    for event in HOOK_EVENTS:
        groups = hooks.get(event)
        if groups is None:
            groups = hooks[event] = []
            created.add("hooks/" + event)
        elif not isinstance(groups, list):
            raise Refused("{}: `hooks.{}` is not a JSON list, so the file is left as it is".format(spot.settings, event))
        command = hook_command(spot, event)
        earlier = known["commands"].get(event) if known else None
        if earlier and earlier != command:
            groups[:] = [group for group in groups if group != _hook_group(earlier)]
        if _hook_group(command) not in groups:
            groups.append(_hook_group(command))
        commands[event] = command
    if _settings_bytes(doc) != start:
        plan.put(settings, _settings_bytes(doc))
    one[HOOK_KEY] = {"commands": commands, "script": _digest(source), "created": sorted(created),
                     "made": bool(known and known["made"]) or data is None}
    plan.notes.append(
        "{}: caveman-comments context hooks for {} are in place. Other settings and hooks in that file are kept. "
        "They need `python3` on PATH. If the Claude Code plugin is also enabled, the rules are injected twice; "
        "keep one.".format(spot.settings, ", ".join(HOOK_EVENTS)))


def _cut_hooks(plan, spot, one, targets):
    '''Plan taking out what `_add_hooks` put in. Leave everything else.

    What goes: the hook script, only when its bytes match the record; our groups in
    `settings.json`, only where the command is exactly the one recorded; event lists and the
    `hooks` key, only when we made them AND they are empty now; `settings.json` itself, only
    when we made it AND it is `{}` now.
    What stays: anything changed by hand (a note name it), and every other key and hook.

    Args:
        plan: `Plan` to add steps and notes to.
        spot: `Spot` for `claude`.
        one: this agent's part of `.install.json`. No `context_hooks`? Do nothing.
        targets: list of paths; script and settings get added, so empty folders we made can go.

    Failure: `settings.json` can not be parsed? Note say so and the file stay as it is; rest of
    uninstall still run, so a broken settings file never trap the skill on disk.
    '''
    known = one.get(HOOK_KEY)
    if not known:
        return
    targets.extend([spot.hook_script, spot.settings])
    script = spot.safe(spot.hook_script)
    old = _read(script)
    if old is not None:
        if _digest(old) == known["script"]:
            plan.drop(script)
        else:
            plan.notes.append("left {}: changed by hand".format(spot.hook_script))
    settings = spot.safe(spot.settings)
    try:
        data, doc = _load_settings(settings)
    except Refused as error:
        plan.notes.append("left the caveman-comments hooks in {}: {}".format(spot.settings, error))
        return
    if data is None:
        return
    start = _settings_bytes(doc)
    hooks = doc.get("hooks")
    missing = []
    for event, command in sorted(known["commands"].items()):
        groups = hooks.get(event) if isinstance(hooks, dict) else None
        if not isinstance(groups, list) or _hook_group(command) not in groups:
            missing.append(event)
            continue
        groups[:] = [group for group in groups if group != _hook_group(command)]
        if not groups and "hooks/" + event in known["created"]:
            del hooks[event]
    if isinstance(hooks, dict) and not hooks and "hooks" in known["created"]:
        del doc["hooks"]
    if missing:
        plan.notes.append("{}: no caveman-comments hook found for {}; nothing removed there"
                          .format(spot.settings, ", ".join(missing)))
    if known["made"] and not doc:
        plan.drop(settings)
    elif _settings_bytes(doc) != start:
        plan.put(settings, _settings_bytes(doc))


# ---- put it in ----


def _ups(path):
    while os.path.dirname(path) != path:
        path = os.path.dirname(path)
        yield path


def _made_by_others(spot, paths):
    # paths that one more run of this tool made, and that this one sits in too.
    # we note them as well, so the last one out can drop them
    near = {spot.rel(up) for path in paths for up in _ups(path) if os.path.isdir(up)}
    out = set()
    for agent in AGENTS:
        try:
            other = spot_for(agent, spot.scope, spot.base if spot.scope == "project" else None)
            record = None if other.skill == spot.skill else _load_record(other)
        except (Refused, OSError):
            continue  # a bad list there is no cause to stop here
        if record:
            out.update(near.intersection(record["folders"]))
    return out


def _tell_of_usual(plan, spot):
    if spot.usual and os.path.isfile(os.path.join(spot.usual, RECORD)):
        plan.notes.append("an install is also in {}; unset `CLAUDE_CONFIG_DIR` to uninstall that one"
                          .format(spot.usual))


def _twins(spot):
    # Skill of same name in some host spot we know, with no list from us. Some
    # host reads more than one of these, so it may load the skill two times.
    out = []
    for agent in AGENTS:
        try:
            other = spot_for(agent, spot.scope, spot.base if spot.scope == "project" else None)
        except (Refused, OSError):
            continue
        path = other.skill
        if os.path.realpath(path) == os.path.realpath(spot.skill) or path in out:
            continue
        if os.path.isfile(os.path.join(path, "SKILL.md")) and not os.path.lexists(os.path.join(path, RECORD)):
            out.append(path)
    return out


def _tell_of_twins(plan, spot):
    for path in _twins(spot):
        plan.notes.append(
            "{} also holds a caveman-comments skill that this tool did not put there (it may come from `{}`). "
            "An agent that reads both folders may load the skill twice; keep one copy.".format(path, NPX))


def install(spot, rules=True, hooks=False):
    # hooks: True add the Claude Code context hooks (`--hooks`). An earlier `--hooks` install
    # stays and get refreshed even when False, like a rule stays with `--no-rules`.
    plan = Plan()
    plan.notes.extend(spot.notes)
    _tell_of_usual(plan, spot)
    _tell_of_twins(plan, spot)
    _check_skill_folder(spot)
    if _overlap(SOURCE, spot.skill):
        raise Refused("the skill cannot be copied on top of its own source")
    record = _load_record(spot)
    fresh = record is None
    if fresh:
        if os.path.lexists(spot.skill) and (not os.path.isdir(spot.skill) or os.listdir(spot.skill)):
            raise Refused("{} is there and this tool did not put it; {}".format(spot.skill, NOT_OURS))
        record = _fresh()
    if any("hooks" in other for other in record["agents"].values()):
        raise Refused(spot.skill + " has hooks from an older build; uninstall with that build first")
    one = record["agents"].setdefault(spot.agent, {})
    _same_place(spot, one)
    if rules and spot.where() is not None:
        one["at"] = spot.where()

    files = _source_files()
    writes = []
    for name, data in files.items():
        path = _in_skill(spot, name)
        old = _read(path)
        if old is not None and _digest(old) == _digest(data):
            continue
        if old is not None and _digest(old) != record["files"].get(name):
            raise Refused(path + " was changed by hand or is not ours; move it first")
        writes.append((path, data))
    for name, known in record["files"].items():
        if name not in files:
            path = _in_skill(spot, name)
            old = _read(path)
            if old is not None and _digest(old) == known:
                plan.drop(path)
    record["files"] = {name: _digest(data) for name, data in files.items()}

    for path, text in spot.own.items():
        if not rules and spot.agent != "generic":
            break
        if spot.agent == "generic":
            text = _prompt()
            if path.endswith("Modelfile.system"):
                text = 'SYSTEM """\n{}"""\n'.format(text)
        real = spot.safe(path)
        data = text.encode("utf-8")
        old = _read(real)
        name = os.path.basename(path)
        if old is None or _digest(old) != _digest(data):
            if old is not None and _digest(old) != one.get("own", {}).get(name):
                raise Refused(path + " was changed by hand or is not ours; move it first")
            plan.put(real, data)
        one.setdefault("own", {})[name] = _digest(data)

    if rules and spot.block:
        blocks = one.setdefault("block", {})
        for path in spot.stale:
            known = blocks.pop(os.path.basename(path), None)
            _cut_part(plan, spot, path, spot.about(), known)
        name = os.path.basename(spot.block)
        blocks[name], size = _add_part(plan, spot, spot.block, spot.about(), blocks.get(name))
        if spot.agent == "codex" and size > _AGENTS_MD_CAP:
            plan.notes.append("{} is over 32 KiB; Codex may cut off the end of it".format(spot.block))

    with_hooks = hooks or HOOK_KEY in one
    if with_hooks:
        if not spot.settings:
            raise Refused("--hooks works only with --agent claude")
        _add_hooks(plan, spot, one)

    manifest = os.path.join(spot.skill, RECORD)
    made = set(record["folders"])
    paths = [manifest] + [path for path, _ in writes] + [step[0] for step in plan.steps]
    for path in paths:
        made.update(spot.rel(up) for up in _ups(path) if not os.path.lexists(up))
    used = [*spot.own, *([spot.block] if spot.block else []),
            *([spot.settings, spot.hook_script] if with_hooks else [])]
    made.update(_made_by_others(spot, paths + used))
    record["folders"] = sorted(made)

    rest = plan.steps
    plan.steps = []
    for path, data in writes:
        plan.put(path, data)
    plan.steps.extend(rest)
    plan.put(manifest, (json.dumps(record, indent=1, sort_keys=True) + "\n").encode("ascii"))
    if fresh:
        # the list goes first, so you can still take out a run that was cut short
        plan.steps.insert(0, plan.steps.pop())
    _tell(plan, spot, rules)
    return plan


def _tell(plan, spot, rules):
    note = plan.notes.append
    if spot.agent == "generic":
        note("For Ollama, add a `FROM <model>` line to a copy of Modelfile.system, then `ollama create`. "
             "For other tools, paste SYSTEM.txt as the system prompt.")
    elif not rules:
        note("`--no-rules`: nothing turns the skill on by itself; ask your agent to use it.")
    elif spot.agent == "cursor" and spot.scope == "user":
        note("Cursor has no file for user rules, so it is not active yet. Paste this in its settings:\n\n"
             + spot.about())
    else:
        note("Active now in new {} sessions. To turn it off in one project, put {{\"enabled\": false}} in "
             ".caveman.json. See docs/COMPATIBILITY.md for what was tested.".format(spot.agent))
    if spot.agent == "codex":
        # Codex has no plugin hooks any more, and each hook needs the user's trust by hand,
        # so this tool only point the way. It write NO Codex hook file.
        note("Optional context hooks for Codex are not installed by this tool: Codex CLI 0.166.0 removed "
             "`plugin_hooks`, so add the entries to `.codex/hooks.json` yourself and trust them with `/hooks`. "
             "See docs/INSTALL.md, section \"Context hooks\".")


# ---- take it out ----


def uninstall(spot):
    plan = Plan()
    _tell_of_usual(plan, spot)
    _check_skill_folder(spot)
    record = _load_record(spot)
    listed = bool(record) and spot.agent in record["agents"]
    one = record["agents"][spot.agent] if listed else {}
    _same_place(spot, one)
    # all the spots we may have made a file in, so we know what to prune at the end
    targets = [*spot.own, *spot.stale, *([spot.block] if spot.block else [])]

    for path, text in spot.own.items():
        real = spot.safe(path)
        old = _read(real)
        if old is None:
            continue
        wants = {one.get("own", {}).get(os.path.basename(path))}
        if text:
            wants.add(_digest(text.encode("utf-8")))
        if _digest(old) in wants:
            plan.drop(real)
        else:
            plan.notes.append("left {}: changed by hand or not ours".format(path))
    for path in ([spot.block] if spot.block else []) + list(spot.stale):
        _cut_part(plan, spot, path, spot.about(), one.get("block", {}).get(os.path.basename(path)))
    _cut_hooks(plan, spot, one, targets)

    manifest = os.path.join(spot.skill, RECORD)
    rest = None
    if listed:
        del record["agents"][spot.agent]
        rest = sorted(record["agents"])
        if rest:
            plan.notes.append("kept the skill folder, as it is also used by: " + ", ".join(rest))
        else:
            for name, known in sorted(record["files"].items()):
                path = _in_skill(spot, name)
                targets.append(path)
                old = _read(path)
                if old is None:
                    continue
                if _digest(old) == known:
                    plan.drop(path)
                else:
                    plan.notes.append("left {}: changed by hand".format(path))
    elif record:
        plan.notes.append("the skill folder was not put there for {}, so it stays".format(spot.agent))
    elif os.path.lexists(spot.skill):
        plan.notes.append("left {}: no record says this tool put it there. It may come from `{}`; "
                          "remove it with the tool that put it there".format(spot.skill, NPX))

    if rest is not None:
        if not rest:
            plan.drop(manifest)
            targets.append(manifest)
        _drop_folders(plan, spot, record["folders"], targets)
        if rest:
            gone = {spot.rel(path) for path in plan.folders}
            record["folders"] = [name for name in record["folders"] if name not in gone]
            plan.put(manifest, (json.dumps(record, indent=1, sort_keys=True) + "\n").encode("ascii"))
    return plan


def _drop_folders(plan, spot, made, targets):
    # drop each blank path we made, if naught of yours is left in it
    made = set(made)
    near = set()
    for path in targets:
        near.update(up for up in _ups(path) if spot.rel(up) in made)
    gone = {step[0] for step in plan.steps if step[1] is None}
    for folder in sorted(near, key=len, reverse=True):
        if os.path.isdir(folder) and not _is_link(folder):
            if all(os.path.join(folder, name) in gone for name in os.listdir(folder)):
                plan.folders.append(folder)
                gone.add(folder)


# ---- the door ----


def _parser():
    parser = argparse.ArgumentParser(
        prog="install.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Install or uninstall the Caveman Comments skill for one coding agent.\n\n"
            "Recommended: {}\n"
            "install.py is an optional alternative. Use it when you want to work offline or without Node.js,\n"
            "when you want an explicit always-on rule for your agent, or when you want a Modelfile system\n"
            "prompt for Ollama (--agent ollama).".format(NPX)
        ),
        epilog=(
            "Use one method per skills folder. install.py will not overwrite a skill folder it did not create\n"
            "(for example one from npx skills add), and its uninstall removes only what its .install.json\n"
            "lists. To switch from install.py to npx skills add, run `install.py uninstall` with the same\n"
            "--agent and --scope first."
        ),
    )
    parser.add_argument("action", nargs="?", choices=("install", "uninstall"), default="install")
    parser.add_argument(
        "--agent", required=True, choices=AGENTS + tuple(ALIASES), metavar="NAME",
        help="one of: {}; also {}".format(
            ", ".join(AGENTS), ", ".join("{} ({})".format(a, b) for a, b in sorted(ALIASES.items()))),
    )
    parser.add_argument("--scope", choices=("user", "project"), help="default: user")
    parser.add_argument("--project", metavar="DIR", help="project folder; implies --scope project")
    parser.add_argument("--no-rules", action="store_true", help="copy the skill but add no always-on rule")
    parser.add_argument(
        "--hooks", action="store_true",
        help="claude only: also add the optional context hooks (SessionStart, SubagentStart, UserPromptSubmit) "
             "to Claude's settings.json; other hooks there are kept")
    parser.add_argument("--dry-run", action="store_true", help="list what would change and change nothing")
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.project is not None and args.scope == "user":
        parser.error("--project cannot be used with --scope user")
    scope = args.scope or ("project" if args.project is not None else "user")
    if args.action == "uninstall" and (args.no_rules or args.hooks):
        parser.error("uninstall takes just --agent, --scope, --project and --dry-run")
    agent = ALIASES.get(args.agent, args.agent)
    if args.hooks and agent != "claude":
        # Only Claude Code has a settings file this tool may safely add hooks to. Codex needs
        # the user's own `/hooks` trust step, so it gets a doc pointer, not a write.
        parser.error("--hooks works only with --agent claude; for Codex see docs/INSTALL.md")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    plan = None
    try:
        spot = spot_for(agent, scope, args.project)
        plan = install(spot, not args.no_rules, args.hooks) if args.action == "install" else uninstall(spot)
        if not args.dry_run:
            plan.run()
    except (Refused, OSError) as error:
        print("install.py: " + clean(str(error)), file=sys.stderr)
        # Once writes start, fault text says what got put back.
        if plan is None:
            print("install.py: refused; nothing was changed", file=sys.stderr)
        return 1
    print("{}{} {} ({} scope: {})".format(
        "dry run: " if args.dry_run else "", args.action, agent, scope, clean(spot.base)))
    for line in plan.lines(args.dry_run):
        print("  " + line)
    if not plan.steps and not plan.folders:
        print("  no file {}".format("would change" if args.dry_run else "changed"))
    for note in plan.notes:
        print("note: " + "\n".join(clean(line) for line in note.split("\n")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
