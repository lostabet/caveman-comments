# SPDX-License-Identifier: MIT
# find `<!-- -->` notes in `HTML`. when in doubt, raise `LexError`.
# we walk tags the way the web spec does, so marks in tags or raw text are not notes.
import re

from ..model import Comment, LexError

_LONE_CR = re.compile("\r(?!\n)")
_FLAGS = re.ASCII | re.IGNORECASE
_END = r"(?=[\t\n\f\r />])"  # what must come next for a tag name to count

_NAME = re.compile(r"[^\t\n\f\r />]+")
_SPACE = re.compile(r"[\t\n\f\r ]*")
_KEY = re.compile(r"[^\t\n\f\r />=]+")
_BARE = re.compile(r"[^\t\n\f\r >]*")
_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
_DEEP = 200  # nest past this and we give up

# in these, `<!--` is plain text
_RAW = frozenset("script style textarea title xmp iframe noembed noframes noscript plaintext".split())

# `script` text has its own three states; a `</script>` in the third does not end it
_PLAIN = re.compile("<!--|</script" + _END, _FLAGS)
_HIDDEN = re.compile("-->|</?script" + _END, _FLAGS)
_TWICE = re.compile("-->|</script" + _END, _FLAGS)

_ROOTS = frozenset(("svg", "math"))
# in `svg` or `math`, these tags turn `HTML` rules back on for what they hold
_POINTS = frozenset("foreignobject desc title mi mo mn ms mtext annotation-xml".split())
_ENDS = {name: re.compile("</" + name + _END, _FLAGS) for name in _RAW | _POINTS}
# these tags break out of `svg` or `math`
_BREAK = frozenset(
    "b big blockquote body br center code dd div dl dt em embed font h1 h2 h3 h4 h5 h6 head hr i img li "
    "listing menu meta nobr ol p pre ruby s small span strong strike sub sup table tt u ul var".split()
)

# marks of page build tools; a `<!--` in a pair of them may be code
_MARK = re.compile(r"\{\{|\{%|\{#|\}\}|%\}|#\}")
_PAIR = {"{{": "}}", "{%": "%}", "{#": "#}"}

_COND = re.compile(r"\s*\[\s*(?:if|endif)\b|[\s\S]*<!\[", _FLAGS)
# the one old `IE` form we know: all of it sits in one note
_COND_HID = re.compile(r"\[if [^\[\]<>]+\]>[\s\S]*<!\[endif\]", _FLAGS)


def comments(src, lang):
    if lang != "html":
        raise LexError(f"no lexer for {lang}")
    if "\0" in src:
        _fail(src, src.index("\0"), "NUL character")
    hit = _LONE_CR.search(src)
    if hit:
        _fail(src, hit.start(), "carriage return with no line feed")
    return _Page(src).walk()


def _fail(src, pos, why):
    line = src.count("\n", 0, pos) + 1
    raise LexError(f"line {line}: {why}")


class _Page:
    def __init__(self, src):
        self.src = src
        self.found = []
        self.want = None  # end mark of the build tool pair we are in
        self.stack = []  # tags we are in, from the first `svg` or `math` down
        self.lost = None  # [root, root count, point count] when we lose track
        self.picks = 0  # `select` tags not yet shut

    def fail(self, pos, why):
        _fail(self.src, pos, why)

    def walk(self):
        src = self.src
        i = 0
        while i < len(src):
            j = src.find("<", i)
            if j < 0:
                break
            self.text(i, j)
            if src.startswith("<!--", j):
                i = self.note(j)
                continue
            c = src[j + 1:j + 2]
            if c == "!":
                i = self.bang(j)
            elif c == "?":
                i = self.ask(j)
            elif c == "%":
                self.fail(j, "server code mark `<%`")
            elif c == "/":
                i = self.end_tag(j)
            elif c.isascii() and c.isalpha():
                i = self.start_tag(j)
            else:
                i = j + 1  # a lone `<` is text
        return self.found

    def text(self, start, stop):
        for hit in _MARK.finditer(self.src, start, stop):
            mark = hit.group()
            if self.want is None:
                self.want = _PAIR.get(mark)
            elif mark == self.want:
                self.want = None

    def note(self, i):
        src = self.src
        if self.want is not None:
            self.fail(i, "comment mark in template code")
        # `<!-->` and `<!--->` end at once, which is most times a slip
        if src.startswith((">", "->"), i + 4):
            self.fail(i, "malformed comment")
        stop = src.find("-->", i + 4)
        if stop < 0:
            self.fail(i, "unterminated comment")
        end = stop + 3
        if src.find("--!>", i + 4, end) >= 0:
            self.fail(i, "comment closed with `--!>`")
        if src.find("<!--", i + 4, end) >= 0:
            self.fail(i, "`<!--` inside a comment")
        body = src[i + 4:stop]
        if _COND.match(body):
            # old `IE` runs what is in here, so we must not change it
            if not (_COND_HID.fullmatch(body) and body.count("<![") == 1):
                self.fail(i, "conditional comment")
        else:
            self.found.append(Comment(i, end, i + 4, stop, "block"))
        return end

    def bang(self, i):
        src = self.src
        if src.startswith("<![CDATA[", i):
            # in plain `HTML` this ends at the first `>`, not at `]]>`
            if self.lost or not self.stack:
                self.fail(i, "CDATA outside `svg` or `math`")
            stop = src.find("]]>", i + 9)
            if stop < 0:
                self.fail(i, "unterminated CDATA")
            return stop + 3
        if src[i + 2:i + 9].translate(_LOWER) == "doctype":
            stop = src.find(">", i + 9)
            if stop < 0:
                self.fail(i, "unterminated doctype")
            if "<" in src[i + 9:stop] or "[" in src[i + 9:stop]:
                self.fail(i, "doctype with inner rules")
            return stop + 1
        self.fail(i, "malformed `<!` construct")

    def ask(self, i):
        src = self.src
        # just the `xml` line at the top; the rest may be host code
        if i == (1 if src.startswith("﻿") else 0) and src.startswith("<?xml ", i):
            stop = src.find(">", i)
            if stop > 0 and src[stop - 1] == "?" and "<" not in src[i + 1:stop]:
                return stop + 1
        self.fail(i, "processing instruction or server code")

    def tag(self, i, name_at):
        # read one tag; give its name, where it ends, and if it ends with `/>`
        src = self.src
        hit = _NAME.match(src, name_at)
        name = hit.group().translate(_LOWER)
        if any(c in name for c in "<\"'"):
            self.fail(i, "malformed tag name")
        k = hit.end()
        while True:
            k = _SPACE.match(src, k).end()
            if k >= len(src):
                self.fail(i, "unterminated tag")
            if src[k] == ">":
                return name, k + 1, False
            if src[k] == "/":
                if src.startswith(">", k + 1):
                    return name, k + 2, True
                k += 1
                continue
            key = _KEY.match(src, k)
            if key is None or any(c in key.group() for c in "<\"'"):
                self.fail(k, "malformed attribute")
            k = _SPACE.match(src, key.end()).end()
            if not src.startswith("=", k):
                continue
            k = _SPACE.match(src, k + 1).end()
            quote = src[k:k + 1]
            if quote in ('"', "'"):
                stop = src.find(quote, k + 1)
                if stop < 0:
                    self.fail(k, "unterminated attribute value")
                k = stop + 1
                if src[k:k + 1] not in ("", " ", "\t", "\n", "\f", "\r", "/", ">"):
                    self.fail(k, "text stuck to a quoted value")
            else:
                bare = _BARE.match(src, k)
                if not bare.group() or any(c in bare.group() for c in "<\"'`"):
                    self.fail(k, "malformed attribute value")
                k = bare.end()

    def end_tag(self, i):
        src = self.src
        c = src[i + 2:i + 3]
        if not c:
            return i + 2  # `</` at the end of the file is text
        if not (c.isascii() and c.isalpha()):
            self.fail(i, "malformed end tag")
        name, stop, _ = self.tag(i, i + 2)
        if name == "select" and self.picks:
            self.picks -= 1
        if self.lost:
            root, roots, points = self.lost
            if name == root:
                roots -= 1
            elif name in _POINTS:
                points -= 1
            # all shut, so we are back in plain `HTML`
            self.lost = [root, roots, points] if roots > 0 or points > 0 else None
        elif self.stack:
            if name in self.stack:
                while self.stack.pop() != name:
                    pass
            else:
                # it may shut a tag that holds the `svg`
                self.lose()
        return stop

    def lose(self, points=0):
        root = self.stack[0]
        self.lost = [root, self.stack.count(root), points]
        self.stack = []

    def leaf(self, name, i):
        # true if the tag holds no `<` at all, so each way to read it is the same
        j = self.src.find("<", i)
        return j >= 0 and _ENDS[name].match(self.src, j) is not None

    def start_tag(self, i):
        name, stop, shut = self.tag(i, i + 1)
        if name == "frameset":
            self.fail(i, "`frameset` page")
        if self.stack or self.lost:
            self.other_tag(i, name, stop, shut)
            return stop
        if name == "select":
            self.picks += 1
        if name in _ROOTS:
            if self.picks:
                self.fail(i, "`svg` or `math` in `select`")
            if not shut:
                self.stack = [name]
            return stop
        if name not in _RAW:
            return stop
        # web tools may drop some of these tags in `select`
        if self.picks and name not in ("script", "textarea") and not self.leaf(name, stop):
            self.fail(i, f"`{name}` with markup in `select`")
        if name == "plaintext":
            return len(self.src)  # the rest of the file is text
        end = self.raw_end(name, stop)
        if name == "noscript":
            self.noscript(stop, end)
        return end

    def other_tag(self, i, name, stop, shut):
        # a start tag in `svg` or `math`, or where we lost track
        if name == "plaintext" and self.lost:
            self.fail(i, "`plaintext` near `svg` or `math`")
        if name in _RAW or name in _POINTS:
            # `/>` shuts a tag in `svg`, but plain `HTML` pays it no heed
            if (self.lost or not shut) and not self.leaf(name, stop):
                if name in _RAW:
                    self.fail(i, f"`{name}` with markup in `svg` or `math`")
                if self.lost:
                    self.lost[2] += 1
                else:
                    self.stack.append(name)
                    self.lose(points=1)
                return
        if self.lost:
            if shut:
                return
            if name == self.lost[0]:
                self.lost[1] += 1
            elif name in _POINTS:
                self.lost[2] += 1
        elif name in _BREAK:
            self.lose()
        elif not shut:
            if len(self.stack) >= _DEEP:
                self.fail(i, "`svg` or `math` nest too deep")
            self.stack.append(name)

    def raw_end(self, name, i):
        # where the end tag of a raw text tag starts
        if name == "script":
            return self.script_end(i)
        hit = _ENDS[name].search(self.src, i)
        if hit is None:
            self.fail(i, f"unterminated `{name}`")
        return hit.start()

    def script_end(self, i):
        src = self.src
        want = _PLAIN
        while True:
            hit = want.search(src, i)
            if hit is None:
                self.fail(i, "unterminated `script`")
            mark = hit.group()
            i = hit.end()
            if want is _PLAIN:
                if mark != "<!--":
                    return hit.start()
                want = _HIDDEN
                i = hit.start() + 2  # so that `<!-->` ends it at once
            elif mark == "-->":
                want = _PLAIN
            elif want is _TWICE:
                want = _HIDDEN
            elif mark[1] == "/":
                return hit.start()
            else:
                want = _TWICE

    def noscript(self, i, end):
        # with scripts off this is read as tags, so both ways must end at the same spot
        src = self.src
        for mark in ("<!", "<?", "<%"):
            at = src.find(mark, i, end)
            if at >= 0:
                self.fail(at, "markup in `noscript` that may be a comment")
        while True:
            j = src.find("<", i, end)
            if j < 0:
                return
            k = j + 2 if src.startswith("/", j + 1) else j + 1
            c = src[k:k + 1]
            if not (c.isascii() and c.isalpha()):
                i = j + 1
                continue
            name, i, _ = self.tag(j, k)
            if k == j + 1 and name in _RAW:
                if name in ("noscript", "plaintext"):
                    self.fail(j, f"`{name}` in `noscript`")
                i = self.raw_end(name, i)
            if i > end:
                self.fail(j, "tag runs past the end of `noscript`")
