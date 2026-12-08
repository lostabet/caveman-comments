# SPDX-License-Identifier: MIT
# find `#` notes in shell, `YAML`, `TOML` and `PowerShell`. when in doubt, raise `LexError`.
import re

from ..model import Comment, LexError
from . import _tool

_LONE_CR = re.compile("\r(?!\n)")
_DEEP = 60  # nest past this and we give up


def comments(src, lang):
    lex = {"shell": _shell, "yaml": _yaml, "toml": _toml, "powershell": _powershell}.get(lang)
    if lex is None:
        raise LexError(f"no lexer for {lang}")
    # tools do not all read these the same way
    if "\0" in src:
        _fail(src, src.index("\0"), "NUL character")
    hit = _LONE_CR.search(src)
    if hit:
        _fail(src, hit.start(), "carriage return with no line feed")
    return lex(src, _top(src))


def _top(src):
    # where the code starts: past a BOM and the `#!` line
    i = 1 if src.startswith("﻿") else 0
    if src.startswith("#!", i):
        # the first `#!` line tells the host what to run; leave it be
        i = _line_end(src, i)
    return i


def _fail(src, pos, why):
    line = src.count("\n", 0, pos) + 1
    raise LexError(f"line {line}: {why}")


def _line_end(src, i):
    # where the text of this line stops, with no `\r\n`
    stop = src.find("\n", i)
    if stop < 0:
        return len(src)
    return stop - 1 if stop > i and src[stop - 1] == "\r" else stop


def _next_line(src, i):
    stop = src.find("\n", i)
    return len(src) if stop < 0 else stop + 1


def _line_note(src, i, found):
    stop = _line_end(src, i)
    found.append(Comment(i, stop, i + 1, stop, "line"))
    return stop


# ---- shell ----

_SH_RUN = re.compile(r"[^ \t\r\n#\\'\"`$()<>;&|\[]+")
# `case` or `esac`, with line joins let in, as the shell drops them
_SH_CASE = re.compile(
    r"(?:c(?:\\\n)*a(?:\\\n)*s(?:\\\n)*e|e(?:\\\n)*s(?:\\\n)*a(?:\\\n)*c)(?:\\\n)*(?=[ \t\r\n;&|()<>]|$)"
)
_SH_PICK = re.compile(r"(?:[ \t]|\\\n)*[)|]")
# a bare word, line joins and all
_SH_WORD = re.compile(r"(?:[^ \t\r\n;&|()<>\\'\"`$]|\\\n)+(?=[ \t\r\n;&|()<>]|$)")
# words that change how what comes next is read, by what they do
_SH_JOIN = frozenset(("then", "do", "else", "elif"))  # a `cmd` comes next
_SH_SHUT = frozenset(("fi", "done", "}"))  # a block ends
_SH_LEAD = frozenset(("if", "while", "until", "time", "!", "{"))  # a `cmd` comes next, if one may start here
_SH_ODD = frozenset(("coproc", "function", "for", "select", "in"))  # we can not tell what comes next
_SH_KEYS = _SH_JOIN | _SH_SHUT | _SH_LEAD | _SH_ODD | {"case", "esac", "[[", "]]"}
_SH_SET = re.compile(r"[A-Za-z_]\w*(?:\+?=|\[)")
# the one `function` head we trust, up to its `{`
_SH_NAMED = re.compile(r"function[ \t]+[A-Za-z_][A-Za-z0-9_:.-]*(?:[ \t]*\([ \t]*\))?[ \t]*\{(?=[ \t\r\n])")
_SH_ANSI = re.compile(r"'[^'\\]*(?:\\[\s\S][^'\\]*)*'")
_SH_REDIR = re.compile(r"<>|<&|>&|>>|>\||<|>")
_SH_FUNC = re.compile(r"\([ \t]*\)")
_SH_HERE = re.compile(
    r"<<(-?)[ \t]*(?:'([^'\r\n]+)'|\"([^\"\\\r\n$`]+)\"|(\\?)([A-Za-z_][A-Za-z0-9_.-]*))"
    r"(?=[ \t\r\n;&|<>)]|$)"
)
_SH_TICK = re.compile(r"[^`\\]*(?:\\[\s\S][^`\\]*)*`")
_SH_COUNT = re.compile(r"\$\{?#")
_SH_ESCAPE = re.compile(r"\\[\s\S]")
_SH_ALIAS = re.compile(r"\\?alias(?=[ \t]|\\\n)")
# a code for one char in `$'...'`
_SH_CODE = re.compile(r"\\(?:x([0-9A-Fa-f]{1,2})|([0-7]{1,3})|u([0-9A-Fa-f]{1,4})|U0{0,4}([0-9A-Fa-f]{1,4}))")
_SH_DASH = "sh and dash do not read (( as bash does"
_SH_SPLIT = re.compile(r"[\n;&|]")  # ends a `cmd`
_SH_MARKS = frozenset("\n;&|<>")  # these end a `cmd`, or move its text in or out


# where we are in a `cmd`. `case`, `esac` and `[[` all go by this:
#   "start": a `cmd` may start here, so a key word is a key word
#   "end": a block just shut, so just words such as `then` may come
#   `arg`: past the name of a plain `cmd`, so a key word is just text
#   `unsure`: we can not tell


def _after_word(src, i, at):
    # where we are once a word that is not a key word starts at `i`
    if at == "arg":
        return at
    if at == "start" and src[i] != "-" and not _SH_SET.match(src, i):
        return "arg"
    return "unsure"  # as in `time -p`, `x=1` or a word past a block


def _after_key(key, at):
    if at == "arg":
        return at
    if key in _SH_JOIN and at in ("start", "end"):
        return "start"
    if key in _SH_SHUT and at in ("start", "end"):
        return "end"
    if key in _SH_LEAD and at == "start":
        return "start"
    return "unsure"


class _Shell:
    def __init__(self, src, posix=False):
        self.src = src
        self.posix = posix  # read as `sh` does, where `$'` is not one mark
        self.split = None  # spot of a `$'` that `sh` ends in a new place
        self.found = []
        self.docs = []  # `heredoc` text due at the next line end: (end word, tabs, raw, word stop)
        self.held = 0  # docs due past the end of the `$(` we are in
        self.depth = 0
        self.subs = 0
        self.peek = False  # true: just find where a thing ends
        self.sums = 0  # count of `((` we are in
        self.aliased = None  # spot of the first `alias` word
        self.quiet = []  # spans of text the shell takes as it is: (start, stop)
        self.dull = []  # spots of marks that are just text there, as in `"a;b"`
        self.nests = []  # spans of `$(` and back ticks with more than one `cmd`
        # true if the `#!` line asks for `sh` or `dash`
        top = src[1:] if src.startswith("﻿") else src
        self.sh = top.startswith("#!") and _tool(top.split("\n", 1)[0]) in ("sh", "dash")

    def look(self):
        # a spare lex, to find where a thing ends with no marks left on this one
        side = _Shell(self.src, self.posix)
        side.depth, side.peek = self.depth, True
        return side

    def fail(self, pos, why):
        _fail(self.src, pos, why)

    def span(self, start, stop):
        # a quote and such may not cross a line end while a doc is due
        if (self.docs or self.held) and self.src.find("\n", start, stop) >= 0:
            self.fail(start, "line end while a heredoc is due")
        return stop

    def plain(self, i):
        # the char at `i` is just text, so it ends no `cmd` and feeds in no file
        if self.src[i] in _SH_MARKS:
            self.dull.append(i)

    def nest(self, start, stop):
        if _SH_SPLIT.search(self.src, start, stop):
            self.nests.append((start, stop))

    def deeper(self, pos):
        self.depth += 1
        if self.depth > _DEEP:
            self.fail(pos, "nested too deep")

    def read_docs(self, i, crlf):
        src, n = self.src, len(self.src)
        for end, tabs, raw, word_stop in self.docs:
            # some shells keep a `\r` as part of a word and some drop it. say no
            # where the two would end the doc in not the same place
            if crlf and not src.startswith("\r\n", word_stop):
                self.fail(word_stop, "carriage return and heredoc")
            parts = []  # lines the shell glues to one
            begin = i
            while True:
                if i >= n:
                    self.fail(n, "heredoc has no end")
                head = i
                stop = src.find("\n", i)
                stop = n if stop < 0 else stop
                line = src[i:stop]
                i = stop + 1
                has_cr = line.endswith("\r")
                bare = line[:-1] if has_cr else line
                if has_cr != crlf and stop < n and (bare.lstrip("\t") if tabs else bare) == end:
                    self.fail(stop, "carriage return and heredoc")
                if has_cr and not raw and bare.endswith("\\"):
                    self.fail(stop, "carriage return and heredoc")
                if crlf:
                    line = bare
                test = line.lstrip("\t") if tabs else line
                if test == end:
                    if parts:
                        self.fail(stop, "cannot tell where heredoc ends")
                    if raw:
                        self.quiet.append((begin, head))
                    break
                if self.shut_early(test, end):
                    self.fail(stop, "cannot tell where heredoc ends")
                more = not raw and (len(line) - len(line.rstrip("\\"))) % 2 == 1
                if more:
                    parts.append(line[:-1])
                elif parts:
                    # the end word may be cut in two by a line join
                    whole = "".join(parts) + line
                    if tabs:
                        whole = whole.replace("\t", "")
                    if whole == end or self.shut_early(whole, end):
                        self.fail(stop, "cannot tell where heredoc ends")
                    parts = []
        self.docs = []
        return min(i, n)

    def shut_early(self, text, end):
        # in `$(`, some `bash` ends a doc at the end word if a `)` comes late in the line
        return bool(self.subs) and text.startswith(end) and ")" in text[len(end):]

    def alias(self, i):
        # the shell may paste `alias` text in as code, so it must be whole by its own self
        src, n = self.src, len(self.src)
        while i < n:
            if src[i] in " \t":
                i += 1
                continue
            if src.startswith("\\\n", i):
                i += 2
                continue
            if src[i] in "\r\n;&|<>()#":
                return
            start, word = i, []
            while i < n and src[i] not in " \t\r\n;&|<>()":
                c = src[i]
                if c == "\\":
                    word.append(src[i + 1:i + 2].replace("\n", ""))
                    i += 2
                elif c == "'":
                    stop = src.find("'", i + 1)
                    if stop < 0:
                        self.fail(i, "string has no end")
                    word.append(src[i + 1:stop])
                    i = stop + 1
                elif c == '"':
                    stop = self.look().quoted(i + 1)
                    word.append(re.sub(r'\\([$`"\\\n])', r"\1", src[i + 1:stop - 1]))
                    i = stop
                elif c == "`":
                    stop = self.look().tick(i + 1)
                    word.append(src[i:stop])
                    i = stop
                elif c == "$":
                    if src.startswith("$'", i) and "\\" in src[i:self.look().dollar(i, False)]:
                        self.fail(i, "cannot read alias value")
                    if src.startswith(("$'", '$"'), i):
                        i += 1
                        continue
                    stop = self.look().dollar(i, False)
                    word.append(src[i:stop])
                    i = stop
                else:
                    word.append(c)
                    i += 1
            _, mark, value = "".join(word).partition("=")
            if mark and not _whole_code(value):
                self.fail(start, "alias value is not whole code")

    def command(self, i, kind, test=False):
        # read code from `i`. `kind` says what led here; gives the spot past the end.
        src, n = self.src, len(self.src)
        plain = kind in ("top", "sub", "paren")  # key words count just in these
        gap = True  # true: a `#` here starts a note. false: it does not. none: not sure
        at = "start"  # see the list up top
        inner = test  # this `(` sits in a `[[`, so no `]]` may be in it
        cases = 0
        self.deeper(i)
        while i < n:
            c = src[i]
            if c in " \t":
                gap = True
                i += 1
                continue
            if c == "\n" or c == "\r":
                crlf = c == "\r"
                i += 2 if crlf else 1
                if self.held:
                    self.fail(i - 1, "line end while a heredoc is due")
                if self.docs:
                    i = self.read_docs(i, crlf)
                gap, at = True, "start"
                continue
            if c == "#":
                if gap is None or (gap and (test or kind == "glob")):
                    self.fail(i, "cannot tell if # starts a comment")
                if gap:
                    i = _line_note(src, i, self.found)
                else:
                    i += 1
                continue
            if plain and gap is not False and not self.peek:
                word = _SH_ALIAS.match(src, i)
                if word:
                    self.alias(word.end())
                if self.aliased is None and c in "a\\'\"$" and _says_alias(src, i):
                    self.aliased = i
            if c == "\\":
                nxt = src[i + 1:i + 2]
                if nxt in ("", "\r"):
                    self.fail(i, "stray backslash")
                if nxt == "\n":
                    # the two lines join, so `gap` stays as it was
                    if i and src[i - 1] in "<>$();&|":
                        self.fail(i, "mark split by a line join")
                else:
                    if gap is not False:
                        at = _after_word(src, i, at)
                    gap = False
                i += 2
                continue
            if plain and gap is not False:
                word = _SH_CASE.match(src, i)
                if word:
                    self.case_word(word, gap, at, test, cases)
            if gap and plain:
                hit = _SH_WORD.match(src, i)
                key = hit.group().replace("\\\n", "") if hit else None
                if key in _SH_KEYS:
                    if key != hit.group():
                        self.fail(i, "key word split by a line join")
                    named = None
                    if key == "function" and at == "start" and not test and not self.subs:
                        named = _SH_NAMED.match(src, i)
                    if named:
                        hit = named
                    elif test:
                        if key == "]]":
                            # in a match rule, `]]` may be just text
                            if inner or src[i - 1] == "|":
                                self.fail(i, "cannot tell if ]] ends the [[")
                            test, at = False, "end"
                    elif key == "[[":
                        if at == "start":
                            test = True
                        elif at != "arg":
                            self.fail(i, "cannot tell if [[ is a key word")
                    elif key in ("case", "esac"):
                        # `case_word` said no to all spots we are not sure of
                        if at == "start":
                            if key == "case":
                                cases, at = cases + 1, "unsure"
                            else:
                                if not cases:
                                    self.fail(i, "stray esac")
                                cases, at = cases - 1, "end"
                    else:
                        at = _after_key(key, at)
                    i = hit.end()
                    gap = False
                    continue
            if gap is not False and c not in "()<>;&|":
                at = _after_word(src, i, at)
            if c == "'":
                stop = src.find("'", i + 1)
                if stop < 0:
                    self.fail(i, "string has no end")
                self.quiet.append((i, stop + 1))
                i = self.span(i, stop + 1)
                gap = False
            elif c == '"':
                i = self.quoted(i + 1)
                gap = False
            elif c == "`":
                i = self.tick(i + 1)
                gap = False
            elif c == "$":
                i = self.dollar(i, False)
                gap = False
            elif c == "(":
                prev = src[i - 1] if i else ""
                if prev == "!" and src.startswith("((", i):
                    # a glob to some, `!` and then math to the rest
                    self.fail(i, "cannot tell what !(( means")
                if self.sh and src.startswith("((", i):
                    self.fail(i, _SH_DASH)
                if kind == "glob":
                    i = self.command(i + 1, "glob")  # in a glob, all `(` are glob
                    gap = None
                elif gap is False and prev and prev in "?*+@!":
                    i = self.command(i + 1, "glob")
                    gap, at = None, "unsure" if at == "start" else at
                elif gap is False and prev == "=" and not test:
                    i = self.command(i + 1, "array")
                    gap = None
                elif src.startswith("((", i) and (gap or at == "start"):
                    i = self.math(i + 2)
                    gap, at = None, {"start": "end", "end": "unsure"}.get(at, at)
                elif test and gap is False:
                    i = self.command(i + 1, "glob")  # part of a match rule, as in `^(a|b)`
                elif gap is False:
                    hit = _SH_FUNC.match(src, i)
                    if not hit:
                        self.fail(i, "unknown use of (")
                    i = hit.end()
                    gap, at = True, "start"
                else:
                    # past `()` or a `case` pick a `cmd` starts; past a group in `( )` none may
                    empty = _SH_FUNC.match(src, i)
                    i = self.command(i + 1, "paren", test)
                    gap, at = True, "start" if empty or cases else "end"
            elif c == ")":
                if cases:
                    gap, at = True, "start"  # ends a `case` pick
                    i += 1
                    continue
                if kind == "top":
                    self.fail(i, "stray )")
                if test and not inner:
                    self.fail(i, "[[ has no end")
                self.depth -= 1
                return i + 1
            elif c in "<>":
                if src.startswith("<<<", i):
                    i += 3
                elif src.startswith("<<", i):
                    hit = _SH_HERE.match(src, i)
                    if test or kind == "glob" or not hit:
                        self.fail(i, "cannot read heredoc")
                    tabs, one, two, slash, bare = hit.groups()
                    self.docs.append((one or two or bare, bool(tabs), bare is None or bool(slash), hit.end()))
                    i = hit.end()
                elif src.startswith("(", i + 1):
                    if gap is not False:
                        at = _after_word(src, i, at)
                    i = self.sub(i + 2)
                    gap = False
                    continue
                else:
                    i = _SH_REDIR.match(src, i).end()
                gap, at = None, at if at == "arg" else "unsure"
            elif c in ";&|":
                gap, at = True, "start"
                i += 1
            elif c == "[":
                # `x[` may start a key, as may a lone `[` in a list
                if (kind == "array" and gap is not False) or self.past_name(i):
                    i = self.square(i + 1)
                else:
                    i += 1
                gap = False
            else:
                i = _SH_RUN.match(src, i).end()
                gap = False
        if kind != "top":
            self.fail(n, "( has no end")
        if cases:
            self.fail(n, "case has no esac")
        if self.docs:
            self.fail(n, "heredoc has no end")
        return n

    def case_word(self, word, gap, at, test, cases):
        # a `case` we miss, or one we count when we should not, moves the end of a `$(`.
        src, i = self.src, word.start()
        text = word.group()
        if "\\" in text:
            self.fail(i, "key word split by a line join")
        if not test and at in ("end", "unsure"):
            self.fail(i, f"cannot tell if {text} is a key word")
        sure = bool(gap) and at == "start" and not test
        if text == "case":
            if sure and _SH_PICK.match(src, word.end()):
                self.fail(i, "cannot tell if case is a key word")
            if not sure and self.subs:
                self.fail(i, "cannot tell if case is a key word")
        elif sure:
            j = i
            while j and src[j - 1] in " \t\r\n\\":
                j -= 1
            if j and src[j - 1] == "|":
                self.fail(i, "cannot tell if esac is a key word")
        elif cases and self.subs:
            self.fail(i, "cannot tell if esac is a key word")

    def past_name(self, i):
        # true if the text just left of `i` may end a name
        src = self.src
        while src.endswith("\\\n", 0, i):
            i -= 2
        return i > 0 and (src[i - 1] == "_" or src[i - 1].isalnum())

    def square(self, i):
        # past the `[` in `x[`. as a `cmd` name the shell reads on to the `]`, blanks, `#` and all.
        # in the rest of the spots it does not. so say no to all that the two would read in not the same way.
        src, n = self.src, len(self.src)
        start = i - 1
        level = 1
        gap = False
        while i < n:
            c = src[i]
            if c in " \t":
                gap = True
                i += 1
                continue
            if src.startswith("\\\n", i):
                i += 2
                continue
            if c in "\r\n;&|<>()" or (c == "#" and gap):
                self.fail(i, "cannot tell what is in [")
            gap = False
            if c == "[":
                level += 1
                i += 1
            elif c == "]":
                level -= 1
                i += 1
                if not level:
                    return i
            elif c == "\\":
                i += 2
            elif c == "'":
                stop = src.find("'", i + 1)
                if stop < 0:
                    self.fail(i, "string has no end")
                i = self.span(i, stop + 1)
            elif c == '"':
                i = self.quoted(i + 1)
            elif c == "`":
                i = self.tick(i + 1)
            elif c == "$":
                i = self.dollar(i, False)
            else:
                i += 1
        self.fail(start, "[ has no end")

    def sub(self, i):
        # code in `$(` or `<(`: docs in it must end in it
        outer, self.docs = self.docs, []
        self.held += len(outer)
        self.subs += 1
        start = i - 2
        i = self.command(i, "sub")
        self.nest(start, i)
        if self.docs:
            self.fail(i, "heredoc has no end")
        self.subs -= 1
        self.held -= len(outer)
        self.docs = outer
        return i

    def dollar(self, i, quoted):
        src = self.src
        nxt = src[i + 1:i + 2]
        if src.startswith("$((", i):
            if self.sh:
                self.fail(i, _SH_DASH)
            return self.math(i + 3)
        if nxt == "(":
            return self.sub(i + 2)
        if nxt == "{":
            return self.brace(i + 2, quoted)
        if nxt == "[" or src.startswith("\\\n", i + 1):
            self.fail(i, "unknown use of $")
        if nxt == "'" and not quoted:
            if self.posix:
                return i + 1  # a lone `$`, then a plain quote
            hit = _SH_ANSI.match(src, i + 1)
            if not hit:
                self.fail(i, "string has no end")
            if self.split is None and "\\'" in _SH_ESCAPE.findall(hit.group()):
                self.split = i
            self.quiet.append((i, hit.end()))
            return self.span(i, hit.end())
        if nxt == '"' and not quoted:
            return self.quoted(i + 2)
        # `$#`, `$$`, `$?` and such take two
        if nxt and nxt in "#?$!*@-0123456789":
            return i + 2
        return i + 1

    def quoted(self, i):
        src, n = self.src, len(self.src)
        start = i - 1
        self.deeper(start)
        while i < n:
            c = src[i]
            if c == '"':
                self.depth -= 1
                return self.span(start, i + 1)
            if c == "\\":
                i += 2
            elif c == "`":
                i = self.tick(i + 1)
            elif c == "$" and src[i + 1:i + 2] not in ('"', "'"):
                i = self.dollar(i, True)
            else:
                self.plain(i)
                i += 1
        self.fail(start, "string has no end")

    def brace(self, i, quoted):
        # past `${`: a `#` in here is not a note, as in `${#x}` and `${x#y}`
        src, n = self.src, len(self.src)
        start = i - 2
        if src[i:i + 1] in ("", " ", "\t", "\r", "\n", "|"):
            self.fail(start, "unknown use of ${")
        self.deeper(start)
        while i < n:
            c = src[i]
            if c == "}":
                self.depth -= 1
                text = src[start:i]
                # `bash` may count these to find the `))`, and then read the rest as code
                if self.sums and ("(" in text or ")" in text):
                    self.fail(start, "( or ) in ${ inside ((")
                return self.span(start, i + 1)
            if c == "\\":
                i += 2
            elif c == "'":
                stop = src.find("'", i + 1)
                if quoted or stop < 0:
                    self.fail(i, "cannot tell what ' means here")
                for j in range(i + 1, stop):
                    self.plain(j)
                i = stop + 1
            elif c == '"':
                i = self.quoted(i + 1)
            elif c == "`":
                i = self.tick(i + 1)
            elif c == "$":
                if quoted and src[i + 1:i + 2] == "'":
                    self.fail(i, "cannot tell what ' means here")
                i = self.dollar(i, quoted)
            elif c in "<>" and src.startswith("(", i + 1):
                self.fail(i, "cannot read this ${")
            else:
                self.plain(i)
                i += 1
        self.fail(start, "${ has no end")

    def math(self, i):
        # past `((`: here `<<` is a shift and `#` sets a base
        src, n = self.src, len(self.src)
        start = i - 2
        level = 0
        self.deeper(start)
        self.sums += 1
        while i < n:
            c = src[i]
            if c == ")":
                if level:
                    level -= 1
                elif src.startswith("))", i):
                    self.depth -= 1
                    self.sums -= 1
                    return self.span(start, i + 2)
                else:
                    self.fail(i, "cannot tell math from a subshell")
            elif c == "(":
                level += 1
            elif c == "\\":
                i += 2
                continue
            elif c == '"':
                i = self.quoted(i + 1)
                continue
            elif c == "`":
                i = self.tick(i + 1)
                continue
            elif c == "$":
                i = self.dollar(i, False)
                continue
            elif c == "'" or (c == "#" and src[i - 1] in " \t\n;("):
                self.fail(i, "cannot tell math from a subshell")
            elif c == "c" and src[i - 1] in " \t\n;&|(" and _SH_CASE.match(src, i):
                self.fail(i, "cannot tell math from a subshell")
            self.plain(i)
            i += 1
        self.fail(start, "(( has no end")

    def tick(self, i):
        # the first bare back tick ends it; notes and docs in it are too odd to read
        hit = _SH_TICK.match(self.src, i)
        if not hit:
            self.fail(i - 1, "back tick has no end")
        text = hit.group()
        if self.sh and "((" in text:
            self.fail(i - 1, _SH_DASH)
        if "#" in _SH_COUNT.sub("", text) or "<<" in text:
            self.fail(i - 1, "cannot read back tick text with # or <<")
        self.nest(i - 1, hit.end())
        return self.span(i - 1, hit.end())


def _whole_code(text):
    # true if `text` can be put in as code and not change how the rest is read
    if "<<" in text:
        return False
    try:
        return not _shell(text, 0)
    except LexError:
        return False


def _char(found):
    hex2, octal, hex4, hex8 = found.groups()
    return chr(int(octal, 8) if octal else int(hex2 or hex4 or hex8, 16))


def _says_alias(src, i):
    # true if the word at `i` means `alias` once its quote marks are gone
    word = ""
    while "alias".startswith(word):
        if src.startswith("\\\n", i):
            i += 2
            continue
        c = src[i:i + 1]
        if c in ("", " ", "\t", "\r", "\n", ";", "&", "|", "<", ">", "(", ")"):
            return word == "alias"
        if c == "\\":
            word += src[i + 1:i + 2]
            i += 2
        elif c == "'":
            stop = src.find("'", i + 1)
            if stop < 0:
                return False
            word += src[i + 1:stop]
            i = stop + 1
        elif c == '"':
            stop = i + 1
            while stop < len(src) and src[stop] != '"':
                stop += 2 if src[stop] == "\\" else 1
            word += re.sub(r'\\([$`"\\\n])', r"\1", src[i + 1:stop]).replace("\n", "")
            i = stop + 1
        elif src.startswith("$'", i):
            hit = _SH_ANSI.match(src, i + 1)
            if not hit:
                return False
            word += _SH_CODE.sub(_char, hit.group()[1:-1])
            i = hit.end()
        elif src.startswith('$"', i):
            i += 1
        elif c in "$`":
            return False
        else:
            word += c
            i += 1
    return False


# a use of the name of the script, as a whole path
_SH_SELF = r"\$(?:0|BASH_SOURCE\b|\{(?:0|BASH_SOURCE(?:\[[^\]\n]*\])?)(?::?[-=?][^}\n]*)?\})(?![/\w.-])"
# tools that read a file, and so can see its notes
_SH_READS = re.compile(
    r"(?<![\w$.{-])(?:cat|sed|head|tail|cut|perl|mapfile|readarray|[ef]?grep|[gmn]?awk)(?![\w.=/-])"
)


def _recast(src, start, cuts, nests):
    # `src` from `start`, with each cut `(start, stop, new text)` made.
    # each span in `nests` moves to its own line and leaves `_`, so the `cmd` round it stays whole.
    marks = cuts + [(a, b, None) for a, b in nests]
    marks.sort(key=lambda mark: (mark[0], -mark[1]))
    marks.append((len(src), len(src), ""))
    out = []
    open_ = [(len(src), [])]  # spans we are in: (stop, parts)
    done = start
    for a, b, put in marks:
        while len(open_) > 1 and open_[-1][0] <= a:
            stop, parts = open_.pop()
            out.append("".join(parts) + src[done:stop])
            done = stop
        if a < done:
            continue
        parts = open_[-1][1]
        parts.append(src[done:a])
        if put is None:
            parts.append("_")
            open_.append((b, []))
            done = a
        else:
            parts.append(put)
            done = b
    out.append("".join(open_[0][1]) + src[done:])
    return "\n".join(out)


def reads_itself(src):
    # true if the script may hand its own file to a tool that reads text.
    # then new text in a note may change what the script does.
    start = _top(src)
    lex = _Shell(src)
    try:
        lex.command(start, "top")
        cuts = [(c.start, c.end, "") for c in lex.found]
        for a, b in lex.quiet:
            # keep a plain word such as `'sed'`; the rest may not count, as in `awk '{print $0}'`
            word = src[a:b].lstrip("$").strip("'")
            cuts.append((a, b, word if re.fullmatch(r"[\w./-]*", word) else "_"))
        cuts += ((i, i + 1, "_") for i in lex.dull)
        nests = lex.nests
    except LexError:
        cuts, nests = [], []  # look at all of it
    # read it twice: as it stands, and with each `$(` with two or more `cmd`s moved out
    text = _recast(src, start, cuts, [])
    if nests:
        text += "\n" + _recast(src, start, cuts, nests)
    text = text.replace("\\\n", "")
    text = re.sub(r"\\(.)", lambda m: "_" if m[1] in "$;&|\"'\\" else m[1], text)
    # what `dirname` gives is not the script
    text = re.sub(r"\$\(\s*dirname\b(?:[^()\n]|\$\([^()\n]*\))*\)", "_", text)
    text = re.sub(r">&|&>", ">", text.replace('"', ""))
    # names that were set to the path of the script
    names = re.findall(
        r"\b([A-Za-z_]\w*)=(?:\$\((?:readlink|realpath)\b[^()\n]*?)?" + _SH_SELF + r"\)?(?=[\s;&|)]|$)", text
    )
    me = _SH_SELF
    if names:
        me += r"|\$(?:(?:{0})\b|\{{(?:{0})\}})(?![/\w.-])".format("|".join(set(names)))
    # `< $0` feeds the file in, with a tool there or not
    if re.search(r"(?<!<)<>?[ \t]*(?:\$\((?:readlink|realpath)\b[^()\n]*?)?(?:" + me + ")", text):
        return True
    me = re.compile(me)
    for part in _SH_SPLIT.split(text):
        tool = _SH_READS.search(part)
        if tool and me.search(part, tool.end()):
            return True
    return False


def _shell(src, i):
    hit = src.replace("\\\n", "").find("expand_aliases")
    if hit >= 0:
        # then a name may stand for all sorts of text, quote marks and all
        _fail(src, hit, "script turns on `expand_aliases`")
    lex = _Shell(src)
    lex.command(i, "top")
    if lex.split is not None:
        _check_posix(src, i, lex)
    if lex.aliased is not None:
        # `sh` and `posix` mode swap in `alias` text, and `bash` does not show that when it prints
        bare = re.sub(r"\\\n|[\\'\"]", "", src)
        if lex.sh or "posix" in bare.lower() or "expand_aliases" in bare:
            _fail(src, lex.aliased, "cannot tell what an `alias` may stand for")
    return lex.found


def _check_posix(src, i, lex):
    # `sh` ends `$'a\'` at the `\'`. each note we found must be a note to `sh`, too
    other = _Shell(src, posix=True)
    try:
        other.command(i, "top")
    except LexError:
        _fail(src, lex.split, "cannot tell where $' ends")
    starts = {c.end: c.start for c in other.found}
    for note in lex.found:
        if starts.get(note.end, note.end) > note.start:
            _fail(src, lex.split, "cannot tell where $' ends")


# ---- `YAML` ----

_Y_MARK = re.compile(r"(?:---|\.\.\.)(?=[ \t\r\n]|$)")
_Y_MARK_IN = re.compile(r"\n(?:---|\.\.\.)(?=[ \t\r\n]|$)")
_Y_SPACES = re.compile(" *")
_Y_BLANK = re.compile("[ \t]*")
_Y_NOTE = re.compile(r"[ \t]#")
_Y_KEY_IN = re.compile(r":(?:[ \t]|$)")
_Y_PLAIN = re.compile(r":(?=[ \t]|$)|[ \t]#")
_Y_FLOW_PLAIN = re.compile(r":(?=[ \t,\[\]{}]|$)|[,\[\]{}]|[ \t]#")
_Y_REF = re.compile(r"[&*][^ \t\r\n\[\]{},]+")
_Y_TAG = re.compile(r"!<[^>\s]*>|![^ \t\r\n\[\]{},<]*")
_Y_QUOTED = {
    '"': re.compile(r'"[^"\\]*(?:\\[\s\S][^"\\]*)*"'),
    "'": re.compile(r"'[^']*(?:''[^']*)*'"),
}
_Y_HEAD = re.compile(r"[|>](?:([1-9])[+-]?|[+-]([1-9])?)?")
_Y_ODD_BREAK = re.compile("[\x85  ]")


class _Yaml:
    def __init__(self, src, start):
        self.src = src
        self.found = []
        self.pos = start  # start of the next line to read
        self.bom = 1 if src.startswith("﻿") else 0
        self.owner = -1  # `col` of the last key, `-` or `?`
        self.wants = True  # a node may start on its own line
        self.flow = []  # `[` and `{` not yet shut
        self.flow_plain = False  # a bare word in `[` or `{` ran to the line end
        self.floor = None  # lines more deep than this go on with bare text
        self.done = False  # that bare text is done, so no line more deep may come

    def fail(self, pos, why):
        _fail(self.src, pos, why)

    def run(self):
        src, n = self.src, len(self.src)
        hit = _Y_ODD_BREAK.search(src)
        if hit:
            self.fail(hit.start(), "odd line break character")
        while self.pos < n:
            begin = max(self.pos, self.bom)
            stop = _line_end(src, begin)
            self.pos = _next_line(src, begin)
            self.line(begin, stop)
        if self.flow:
            self.fail(n, f"{self.flow[-1]} has no end")
        return self.found

    def line(self, begin, stop):
        src = self.src
        spaces = _Y_SPACES.match(src, begin, stop).end() - begin
        i = _Y_BLANK.match(src, begin, stop).end()
        if i == stop:
            return
        if _Y_MARK.match(src, begin, stop):
            if self.flow:
                self.fail(begin, "document mark in a flow")
            self.floor = None
            self.owner = -1
            self.wants = src[begin] == "-"
            if not self.wants:
                rest = _Y_BLANK.match(src, begin + 3, stop).end()
                if rest < stop and src[rest] != "#":
                    self.fail(rest, "text past the end mark")
            self.scan(begin, begin + 3, stop)
            return
        if src[i] == "#":
            _line_note(src, i, self.found)
            self.done = True
            return
        if self.flow:
            if self.flow_plain and src[i] not in ",]}:":
                self.fail(i, "bare word over two lines in a flow")
            self.scan(begin, i, stop)
            return
        if self.floor is not None and spaces > self.floor:
            if self.done:
                self.fail(i, "line is too deep")
            note = _Y_NOTE.search(src, i, stop)
            end = note.start() if note else stop
            if _Y_KEY_IN.search(src[i:end].rstrip()):
                self.fail(i, "key in the midst of bare text")
            if note:
                _line_note(src, note.start() + 1, self.found)
                self.done = True
            return
        self.floor = None
        if i != begin + spaces:
            self.fail(i, "tab used to set depth")
        if spaces == 0 and src[i] == "%":
            note = _Y_NOTE.search(src, i, stop)
            if note:
                _line_note(src, note.start() + 1, self.found)
            return
        self.scan(begin, i, stop)

    def scan(self, begin, i, stop):
        # read the marks and nodes on one line, from `i`
        src = self.src
        node = None  # `col` where this node starts
        last = None  # the node just read: "plain", "closed" or none
        lead = True  # no key, `-` or `?` yet on this line
        wanted = self.wants
        long_node = False  # the node did start on a line up from here
        noted = False
        while True:
            i = _Y_BLANK.match(src, i, stop).end()
            if i >= stop:
                break
            c = src[i]
            col = i - begin
            nxt = src[i + 1] if i + 1 < stop else " "
            if c == "#":
                if i != begin and src[i - 1] not in " \t":
                    self.fail(i, "cannot tell if # starts a comment")
                _line_note(src, i, self.found)
                noted = True
                break
            if self.flow:
                if c in "]}":
                    if self.flow[-1] != ("[" if c == "]" else "{"):
                        self.fail(i, f"stray {c}")
                    self.flow.pop()
                    last = "closed"
                    i += 1
                    continue
                if c == ",":
                    last = None
                    i += 1
                    continue
                if c == ":" and (last == "closed" or nxt in " \t,[]{}"):
                    last = None
                    i += 1
                    continue
                if c == "?" and nxt in " \t":
                    i += 1
                    continue
            else:
                if c == ":" and nxt in " \t":
                    if long_node:
                        self.fail(i, "key over two lines")
                    self.owner = col if node is None else node
                    self.wants = True
                    node = last = None
                    lead = False
                    i += 1
                    continue
                if last is None and c in "-?" and nxt in " \t":
                    if node is not None:
                        self.fail(i, f"stray {c}")
                    self.owner = col
                    self.wants = True
                    lead = False
                    i += 1
                    continue
            if last is not None:
                self.fail(i, "text past the end of a node")
            if node is None:
                node = col
            if c in "&*":
                hit = _Y_REF.match(src, i, stop)
                if not hit:
                    self.fail(i, f"stray {c}")
                i = hit.end()
                if c == "*":
                    last = "closed"
                    self.wants = False
            elif c == "!":
                hit = _Y_TAG.match(src, i, stop)
                if not hit or (hit.end() < stop and src[hit.end()] not in " \t,[]{}"):
                    self.fail(i, "cannot read tag")
                i = hit.end()
            elif c in "\"'":
                hit = _Y_QUOTED[c].match(src, i)
                if not hit:
                    self.fail(i, "string has no end")
                if _Y_MARK_IN.search(src, i, hit.end()):
                    self.fail(i, "document mark in a string")
                i = hit.end()
                if src.find("\n", hit.start(), i) >= 0:
                    long_node = True
                    begin = src.rfind("\n", 0, i) + 1
                    stop = _line_end(src, i)
                    self.pos = _next_line(src, i)
                last = "closed"
                self.wants = False
            elif c in "[{":
                # `{{` and `{%` mean a page to be filled in, not true `YAML`
                if c == "{" and nxt in "{%#":
                    self.fail(i, "looks like a template")
                self.flow.append(c)
                self.wants = False
                i += 1
            elif c in "|>" and not self.flow:
                if not wanted and lead or not self.wants or (lead and col <= self.owner):
                    self.fail(i, f"stray {c}")
                self.block(i, stop)
                return
            elif c in ",]}|>@`%" or (c in "-?:" and (nxt in " \t" or (self.flow and nxt in ",[]{}"))):
                self.fail(i, f"stray {c}")
            else:
                hit = (_Y_FLOW_PLAIN if self.flow else _Y_PLAIN).search(src, i, stop)
                i = hit.start() if hit else stop
                last = "plain"
                self.wants = False
        if self.flow:
            self.flow_plain = last == "plain"
            return
        if lead and last is not None and not long_node and node is not None:
            if not wanted or node <= self.owner:
                self.fail(begin, "node in a spot where none may be")
        if last == "plain":
            self.floor = self.owner
            self.done = noted

    def block(self, i, stop):
        # a `|` or `>` block: its lines are text, `#` and all
        src, n = self.src, len(self.src)
        head = _Y_HEAD.match(src, i, stop)
        rest = _Y_BLANK.match(src, head.end(), stop).end()
        if rest < stop:
            if src[rest] != "#" or rest == head.end():
                self.fail(i, "cannot read block header")
            _line_note(src, rest, self.found)
        step = head.group(1) or head.group(2)
        deep = None
        if step:
            if self.owner < 0:
                self.fail(i, "cannot tell how deep the block is")
            deep = self.owner + int(step)
        blank = 0
        pos = self.pos
        while pos < n:
            end = _line_end(src, pos)
            spaces = _Y_SPACES.match(src, pos, end).end() - pos
            text = _Y_BLANK.match(src, pos, end).end()
            if text == end and (deep is None or spaces < deep):
                if text != pos + spaces:
                    self.fail(pos, "tab used to set depth")
                blank = max(blank, spaces)
            elif text != end:
                if spaces == 0 and _Y_MARK.match(src, pos, end):
                    break
                if src[pos + spaces] == "\t" and (deep is None or spaces < deep):
                    self.fail(pos, "tab used to set depth")
                if deep is None:
                    if spaces <= self.owner:
                        break
                    if blank > spaces:
                        self.fail(pos, "cannot tell how deep the block is")
                    deep = spaces
                elif spaces < deep:
                    if spaces > self.owner and src[pos + spaces] != "#":
                        self.fail(pos, "cannot tell where the block ends")
                    break
            pos = _next_line(src, pos)
        self.pos = pos
        self.wants = False
        self.floor = self.owner
        self.done = True


def _yaml(src, i):
    return _Yaml(src, i).run()


# ---- `TOML` ----

_T_PLAIN = re.compile(r"[A-Za-z0-9_+\-.:=,\[\]{} \t\r\n]+")
_T_STR = {
    '"': re.compile(r'"[^"\\\r\n]*(?:\\[^\r\n][^"\\\r\n]*)*"'),
    "'": re.compile(r"'[^'\r\n]*'"),
    '"""': re.compile(r'"""[^"\\]*(?:(?:\\[\s\S]|"(?!""))[^"\\]*)*"""'),
    "'''": re.compile(r"'''[^']*(?:'(?!'')[^']*)*'''"),
}


def _toml(src, i):
    found = []
    n = len(src)
    top = 1 if src.startswith("﻿") else 0
    while i < n:
        c = src[i]
        if c == "#":
            i = _line_note(src, i, found)
            continue
        if c in "\"'":
            if i > top and src[i - 1] not in " \t\n=[{,.":
                _fail(src, i, "quote in an odd spot")
            long = src.startswith(c * 3, i)
            hit = _T_STR[c * 3 if long else c].match(src, i)
            if not hit:
                _fail(src, i, "string has no end")
            i = hit.end()
            if long:
                # up to two more quote marks may end the text
                more = 0
                while src.startswith(c, i):
                    more += 1
                    i += 1
                if more > 2:
                    _fail(src, i, "too many quote marks")
            continue
        hit = _T_PLAIN.match(src, i)
        if not hit:
            _fail(src, i, "unknown character")
        i = hit.end()
    return found


# ---- `PowerShell` ----

# `PowerShell` reads bent marks as quotes too
_P_CURLY = {"'": "‘’‚‛", '"': "“”„"}
_P_ANY_CURLY = _P_CURLY["'"] + _P_CURLY['"']
_P_SINGLE = re.compile(r"'[^']*(?:''[^']*)*'")
_P_BRACE = re.compile(r"\$\{[^`{}\"'\r\n]+\}")
_P_VAR = re.compile(r"\$(?:[$?^]|\w[\w:]*)?")
_P_HERE = re.compile(r"@[\"'][ \t]*\r?\n")
_P_SIGNED = re.compile(r"^# SIG # Begin signature block", re.M | re.I)
_P_SHUT = {"(": ")", "{": "}", "[": "]"}


class _Power:
    def __init__(self, src):
        self.src = src
        self.found = []
        self.depth = 0

    def fail(self, pos, why):
        _fail(self.src, pos, why)

    def code(self, i, nested):
        # `nested`: we are in a `$(` that sits in a string
        src, n = self.src, len(self.src)
        stack = []
        # what we are in: none (a `#` starts a note), "word" (bare word) or "odd" (not sure)
        word = None
        start = i
        self.depth += 1
        if self.depth > _DEEP:
            self.fail(i, "nested too deep")
        while i < n:
            c = src[i]
            if c in " \t\r\n;|,":
                word = None
                i += 1
            elif src.startswith("<#", i):
                stop = src.find("#>", i + 2)
                if word is not None or nested or stop < 0:
                    self.fail(i, "cannot read block comment")
                self.found.append(Comment(i, stop + 2, i + 2, stop, "block"))
                i = stop + 2
            elif c == "#":
                if word == "word":
                    i += 1
                elif word is None and not nested:
                    i = _line_note(src, i, self.found)
                else:
                    self.fail(i, "cannot tell if # starts a comment")
            elif c == "`":
                nxt = src[i + 1:i + 2]
                if nxt == "":
                    self.fail(i, "stray back tick")
                if nxt in ("\r", "\n"):
                    if word is not None:
                        self.fail(i, "cannot tell if the line goes on")
                    i = _next_line(src, i)
                else:
                    word = word or "word"
                    i += 2
            elif c == "@" and src[i + 1:i + 2] in ('"', "'"):
                i = self.here(i)
                word = "odd"
            elif c == "'":
                hit = _P_SINGLE.match(src, i)
                if not hit or any(q in hit.group() for q in _P_CURLY["'"]):
                    self.fail(i, "cannot tell where string ends")
                i = hit.end()
                word = "odd"
            elif c == '"':
                i = self.quoted(i + 1)
                word = "odd"
            elif c in _P_ANY_CURLY:
                self.fail(i, "curly quote mark in code")
            elif word is None and src.startswith("--%", i):
                # the rest of the line goes to the tool as raw text, but a pipe
                # or chain mark ends that in some of its forms
                stop = _line_end(src, i)
                if "|" in src[i:stop] or "&&" in src[i:stop]:
                    self.fail(i, "cannot tell where --% ends")
                i = stop
            elif src.startswith("${", i):
                hit = _P_BRACE.match(src, i)
                if not hit:
                    self.fail(i, "cannot read ${")
                i = hit.end()
                word = "odd"
            elif src.startswith(("$(", "@(", "@{"), i):
                stack.append(_P_SHUT[src[i + 1]])
                i += 2
                word = None
            elif c in "({":
                stack.append(_P_SHUT[c])
                i += 1
                word = None
            elif c == "[":
                stack.append("]")
                i += 1
                word = "odd"
            elif c in ")}]":
                if not stack:
                    if nested and c == ")":
                        self.depth -= 1
                        return i + 1
                    self.fail(i, f"stray {c}")
                if stack.pop() != c:
                    self.fail(i, f"stray {c}")
                i += 1
                word = "odd"
            elif c == "$":
                i = _P_VAR.match(src, i).end()
                word = "odd"
            elif c.isalpha() or c in "_\\/":
                word = word or "word"
                i += 1
            elif c.isdigit() or c in ".-:?*~":
                word = word or "odd"
                i += 1
            else:
                word = "odd"
                i += 1
        if nested or stack:
            self.fail(start if nested else n, "bracket has no end")
        return n

    def quoted(self, i):
        src, n = self.src, len(self.src)
        start = i - 1
        while i < n:
            c = src[i]
            if c == '"':
                if not src.startswith('"', i + 1):
                    return i + 1
                i += 2
            elif c == "`":
                i += 2
            elif src.startswith("$(", i):
                i = self.code(i + 2, True)
            elif src.startswith("${", i):
                hit = _P_BRACE.match(src, i)
                if not hit:
                    self.fail(i, "cannot read ${")
                i = hit.end()
            elif c in _P_CURLY['"']:
                self.fail(i, "curly quote mark in string")
            else:
                i += 1
        self.fail(start, "string has no end")

    def here(self, i):
        # a here string ends at a line that starts with its quote mark and `@`
        src, n = self.src, len(self.src)
        start = i
        q = src[i + 1]
        hit = _P_HERE.match(src, i)
        if not hit:
            self.fail(i, "cannot read here string")
        i = hit.end()
        while True:
            if src.startswith(q + "@", i):
                return i + 2
            if src[i:i + 1] and src[i] in _P_CURLY[q] and src.startswith("@", i + 1):
                self.fail(i, "curly quote mark ends here string")
            while i < n and src[i] != "\n":
                if q == '"' and src[i] == "`" and src[i + 1:i + 2] not in ("\r", "\n"):
                    i += 2
                elif q == '"' and src.startswith("$(", i):
                    i = self.code(i + 2, True)
                else:
                    i += 1
            if i >= n:
                self.fail(start, "here string has no end")
            i += 1


def _powershell(src, i):
    hit = _P_SIGNED.search(src)
    if hit:
        # a changed note would break the seal
        _fail(src, hit.start(), "signed script")
    lex = _Power(src)
    lex.code(i, False)
    return lex.found
