# SPDX-License-Identifier: MIT
# swap the text in notes and not one byte more. if not sure it is safe, say no.
import ast
import codecs
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import warnings

from . import protect
from .lex import comments
from .lex.hashmark import reads_itself
from .model import Comment, LexError, Refused

_BREAK = re.compile("(\r\n|\r|\n| | )")
# marks that start or end a note; new text may not gain one
_MARKS = {
    "javascript": ("//", "/*", "*/"),
    "typescript": ("//", "/*", "*/"),
    "css": ("/*", "*/"),
    "sql": ("/*", "*/"),
    "lua": ("[[", "]]", "[=", "]="),
    "powershell": ("<#", "#>"),
    "html": ("<!--", "-->", "--!>"),
}
# signs stuck to the start of the text can make it a doc note, so they stay as they were
_LEAD = re.compile(r"[*/!#-]*")
_HIDDEN = frozenset(("Cc", "Cf", "Cn", "Co", "Cs", "Zl", "Zp"))

# tools that read code and do not run it: name, flags, file end
_CHECKERS = {
    # `.cjs` makes `node` take the plain path, which just reads the code
    "javascript": ("node", ("--check",), ".cjs"),
    "shell": ("bash", ("--norc", "--noprofile", "-n"), ".sh"),
    "lua": ("luac", ("-p",), ".lua"),
}
# ask `bash` to print the code it read, with no notes. `-n` too, so it can not run a thing
_PRINT = ("--noprofile", "--norc", "--pretty-print", "-n")
_GLOBS = ("-O", "extglob")
# what a tool gets to see; things such as `NODE_OPTIONS` could make it run code
_ENV = ("HOME", "SYSTEMROOT", "SystemRoot", "TEMP", "TMP", "TMPDIR")
_WAIT = 30  # time cap, in `s`


def apply(data, lang, edits):
    # `edits` maps a spot in the list from `lex.comments` to new text
    src = _decode(data)
    found = _lex(src, lang, "file")
    for i, body in edits.items():
        if type(i) is not int or not 0 <= i < len(found):
            raise Refused(f"no comment with index {i!r}")
        if not isinstance(body, str):
            raise Refused(f"comment {i}: new body is not text")

    bodies = {}
    for i in sorted(edits):
        why = protect.reason(found[i], found, src, lang)
        if why:
            raise Refused(f"comment {i} is protected: {why}")
        bodies[i] = _fit(i, found[i].body(src), edits[i], lang)

    parts = []
    done = 0
    for i, body in bodies.items():
        parts += (src[done:found[i].body_start], body)
        done = found[i].body_end
    parts.append(src[done:])
    text = "".join(parts)

    after = _lex(text, lang, "result")
    if after != _moved(found, bodies):
        raise Refused("the change would add, drop or move a comment")
    # new text that would now be kept has gained a thing that tools or law care for
    for i in bodies:
        why = protect.reason(after[i], after, text, lang)
        if why:
            raise Refused(f"comment {i}: new body would add: {why}")

    out = text.encode("utf-8")
    if out != data:
        _same_code(bytes(data), out, lang)
    return out


def _decode(data):
    if b"\0" in data:
        raise Refused("file holds a NUL byte")
    try:
        # plain `utf-8` keeps a BOM in the text, so it goes back out as it came
        return data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise Refused(f"file is not UTF-8: {e.reason} at byte {e.start}") from e


def _lex(src, lang, what):
    try:
        return comments(src, lang)
    except LexError as e:
        raise Refused(f"cannot read the {what}: {e}") from e


def _fit(i, old, new, lang):
    # check new text on its own, and give it the line ends of the old one
    ends = _BREAK.split(old)[1::2]
    lines = _BREAK.split(new)[::2]
    if len(lines) != len(ends) + 1:
        raise Refused(f"comment {i}: new body must have {len(ends)} line breaks, not {len(lines) - 1}")
    for line in lines:
        for char in line:
            if char != "\t" and unicodedata.category(char) in _HIDDEN:
                raise Refused(f"comment {i}: control or hidden character U+{ord(char):04X}")
    body = lines[0] + "".join(end + line for end, line in zip(ends, lines[1:]))
    for mark in _MARKS.get(lang, ()):
        if body.count(mark) > old.count(mark):
            raise Refused(f"comment {i}: new body adds the comment mark {mark}")
    if _LEAD.match(body).group() != _LEAD.match(old).group():
        raise Refused(f"comment {i}: new body changes the signs at its start")
    return body


def _moved(found, bodies):
    # where each note must sit once the new text is in
    want = []
    shift = 0
    for i, c in enumerate(found):
        grow = len(bodies[i]) - (c.body_end - c.body_start) if i in bodies else 0
        want.append(Comment(
            c.start + shift, c.end + shift + grow,
            c.body_start + shift, c.body_end + shift + grow, c.kind,
        ))
        shift += grow
    return want


def _same_code(old, new, lang):
    if lang == "python":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # bytes, so a BOM and a `coding` line count as they do for `Python`
                same = ast.dump(ast.parse(old)) == ast.dump(ast.parse(new))
        except Exception as e:
            raise Refused(f"cannot parse as Python: {type(e).__name__}") from e
        if not same:
            raise Refused("the change would alter the Python code")
        return
    if lang not in _CHECKERS:
        return
    if lang == "shell":
        # we can see these two with no tool
        if old.startswith(codecs.BOM_UTF8):
            raise Refused("shell file starts with a BOM, so bash runs line 1 as a command, not as a comment")
        if reads_itself(old.decode("utf-8")):
            raise Refused("the script reads its own text, so a new comment could change what it does")
    name, flags, suffix = _CHECKERS[lang]
    path = _safe_path()
    tool = shutil.which(name, path=path)
    if not tool or not os.path.isabs(tool):
        if lang == "shell":
            raise Refused("bash was not found, so a shell change cannot be checked")
        return
    # if the old file does not pass, the tool has naught to say
    if _passes(tool, flags, suffix, old, path) and not _passes(tool, flags, suffix, new, path):
        raise Refused(f"{name} reads the old file but not the new one")
    if lang == "shell":
        _same_print(tool, old, new, path)


def _same_print(tool, old, new, path):
    # a new note must not change what `bash` reads. this can catch a bad read by `lex`.
    plain = _printed(tool, _PRINT, old, path)
    ways = [(_PRINT, plain)]
    # `extglob` code may read in two ways, so check both
    if plain is None or b"extglob" in old:
        ways.append((_PRINT + _GLOBS, _printed(tool, _PRINT + _GLOBS, old, path)))
    ways = [(flags, was) for flags, was in ways if was is not None]
    # no print of the old file means no proof, and with no proof we say no
    if not ways:
        raise Refused("bash cannot print the old file (too old a bash, a parse error or a time out), "
                      "so a shell change cannot be checked")
    for flags, was in ways:
        if _printed(tool, flags, new, path) != was:
            raise Refused("the change would alter the code as bash reads it")


def _safe_path():
    # no path parts such as `.`, which could pick up a tool from the code we read
    parts = os.environ.get("PATH", os.defpath).split(os.pathsep)
    return os.pathsep.join(p for p in parts if os.path.isabs(p))


def _passes(tool, flags, suffix, data, path):
    # true if the tool can read `data` as code
    done = _ask(tool, flags, suffix, data, path, subprocess.DEVNULL)
    return done is not None and done.returncode == 0


def _printed(tool, flags, data, path):
    # the code as `bash` prints it, or `None` if it can not
    done = _ask(tool, flags, ".sh", data, path, subprocess.PIPE)
    return done.stdout if done is not None and done.returncode == 0 else None


def _ask(tool, flags, suffix, data, path, out):
    # hand `data` to the tool as a file to read. it must not run it.
    env = {key: os.environ[key] for key in _ENV if key in os.environ}
    env.update(PATH=path, LC_ALL="C")
    try:
        with tempfile.TemporaryDirectory() as folder:
            file = os.path.join(folder, "check" + suffix)
            with open(file, "wb") as handle:
                handle.write(data)
            return subprocess.run(
                [tool, *flags, file], cwd=folder, env=env, timeout=_WAIT,
                stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
            )
    except (OSError, subprocess.SubprocessError):
        return None
