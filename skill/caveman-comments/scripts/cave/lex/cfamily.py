# SPDX-License-Identifier: MIT
# find notes in `JavaScript`, `TypeScript` and `CSS`. when in doubt, raise `LexError`.
import re
import unicodedata

from ..model import Comment, LexError

_ENDS = "\n\r\u2028\u2029"
_END = re.compile("[\n\r\u2028\u2029]")
_BLANK = " \t\v\f\xa0\ufeff"
_STR = {
    q: re.compile(r"{q}[^{q}\\\n\r]*(?:\\(?:\r\n|[\s\S])[^{q}\\\n\r]*)*{q}".format(q=q))
    for q in "\"'"
}
# one run of back tick text, up to the end tick or the next `${`
_TICK = re.compile(r"[^`\\$]*(?:(?:\\[\s\S]|\$(?!\{))[^`\\$]*)*(`|\$\{)")
_REGEX = re.compile(
    "/(?:[^/\\\\\\[\n\r\u2028\u2029]"
    "|\\\\[^\n\r\u2028\u2029]"
    "|\\[(?:[^\\]\\\\\n\r\u2028\u2029]|\\\\[^\n\r\u2028\u2029])*\\])+/"
)
_NUM = re.compile(
    r"0[xX][0-9a-fA-F_]+n?|0[bB][01_]+n?|0[oO][0-7_]+n?"
    r"|(?:[0-9][0-9_]*(?:\.[0-9_]*)?|\.[0-9][0-9_]*)(?:[eE][+-]?[0-9][0-9_]*)?n?"
)
_PLAIN = re.compile(r"[A-Za-z0-9_$]+")
_UESC = re.compile(r"\\u(?:[0-9a-fA-F]{4}|\{[0-9a-fA-F]+\})")
# long marks come first, so the long one wins
_PUNCT = re.compile(
    r">>>=|\.\.\.|===|!==|>>>|<<=|>>=|\*\*=|&&=|\|\|=|\?\?="
    r"|=>|==|!=|<=|>=|&&|\|\||\?\?|\?\.(?![0-9])|\+\+|--|\+=|-=|\*=|%=|&=|\|=|\^=|<<|>>|\*\*"
    r"|[{}()\[\];,<>+\-*%&|^!~?:=.@]"
)

# what a `/` means next: start of a `regex`, a split sign, or no way to know
_RE, _DIV, _UNSURE = "re", "div", "?"
# a `/` past one of these words starts a `regex`
_RE_WORDS = frozenset("return typeof delete void throw new in instanceof case else do default".split())
# these may be names or key words, or the line may end for free past them
_UNSURE_WORDS = frozenset("await yield of break continue debugger extends".split())
# past the `)` that ends the test of one of these, new code starts
_HEAD_WORDS = frozenset("if while for with".split())
_PAIR = {")": "(", "]": "[", "}": "{"}


def comments(src, lang):
    if lang == "css":
        return _css(src)
    if lang in ("javascript", "typescript"):
        return _script(src, lang == "typescript")
    raise LexError(f"no lexer for {lang}")


def _fail(src, pos, why):
    line = src.count("\n", 0, pos) + 1
    raise LexError(f"line {line}: {why}")


def _block(src, i, found):
    stop = src.find("*/", i + 2)
    if stop < 0:
        _fail(src, i, "block comment has no end")
    found.append(Comment(i, stop + 2, i + 2, stop, "block"))
    return stop + 2


def _starts_name(ch):
    return ch == "$" or ch.isidentifier()


def _name(src, i):
    # eat a name from `i`; gives the end, or `i` if there is no name
    n = len(src)
    j = i
    while j < n:
        ch = src[j]
        hit = _PLAIN.match(src, j)
        if hit:
            j = hit.end()
        elif ch == "\\":
            hit = _UESC.match(src, j)
            if not hit:
                _fail(src, j, "stray backslash")
            j = hit.end()
        elif ch > "\x7f" and (ch in "\u200c\u200d" or ("a" + ch).isidentifier()):
            j += 1
        else:
            break
    return j


def _script(src, typed):
    found = []
    stack = []  # marks not yet shut: (mark, true if it holds the test of `if` and such)
    state = _RE
    broke = True  # a line end sits past the last thing read
    last = before = ""  # the last two words or marks
    n = len(src)
    i = 1 if src.startswith("\ufeff") else 0

    if src.startswith("#!", i):
        # the first `#!` line tells the host what to run; leave it be
        hit = _END.search(src, i)
        i = hit.start() if hit else n

    def tick(pos):
        # read back tick text from `pos`; true if it stops at `${`
        hit = _TICK.match(src, pos)
        if not hit:
            _fail(src, pos, "template literal has no end")
        return hit.end(), hit.group(1) == "${"

    while i < n:
        ch = src[i]

        if ch in _ENDS:
            broke = True
            i += 1
            continue
        if ch in _BLANK or (ch > "\x7f" and unicodedata.category(ch) == "Zs"):
            i += 1
            continue

        # `//` and `/*` start a note in all spots: no `regex` can start that way
        if src.startswith("//", i):
            hit = _END.search(src, i)
            stop = hit.start() if hit else n
            found.append(Comment(i, stop, i + 2, stop, "line"))
            i = stop
            continue
        if src.startswith("/*", i):
            stop = _block(src, i, found)
            if _END.search(src, i, stop):
                broke = True
            i = stop
            continue

        word = ""
        if ch == "/":
            if state == _UNSURE:
                _fail(src, i, "cannot tell regex from division")
            if state == _RE:
                hit = _REGEX.match(src, i)
                if not hit:
                    _fail(src, i, "regex has no end")
                i = _name(src, hit.end())  # flags
                state = _DIV
            else:
                if broke:
                    # the last line may be done for free, and then this is a `regex`
                    _fail(src, i, "cannot tell regex from division")
                i += 2 if src.startswith("/=", i) else 1
                state = _RE
        elif ch in "\"'":
            hit = _STR[ch].match(src, i)
            if not hit:
                _fail(src, i, "string has no end")
            i = hit.end()
            state = _DIV
        elif ch == "`":
            i, hole = tick(i + 1)
            if hole:
                stack.append(("${", False))
                state = _RE
            else:
                state = _DIV
        elif "0" <= ch <= "9" or (ch == "." and "0" <= src[i + 1:i + 2] <= "9"):
            i = _NUM.match(src, i).end()
            if i < n and (_starts_name(src[i]) or "0" <= src[i] <= "9" or src[i] == "\\"):
                _fail(src, i, "bad number")
            state = _DIV
        elif _starts_name(ch) or ch == "\\":
            stop = _name(src, i)
            text = src[i:stop]
            i = stop
            if last in (".", "?."):
                state = _DIV  # a key past a dot, though it may look like a key word
            else:
                word = text
                if text in _RE_WORDS:
                    state = _RE
                elif text in _UNSURE_WORDS:
                    state = _UNSURE
                else:
                    state = _DIV
        elif ch == "#":
            # a hid name such as `this.#x`
            if not (i + 1 < n and _starts_name(src[i + 1])):
                _fail(src, i, "stray #")
            i = _name(src, i + 1)
            state = _DIV
        else:
            hit = _PUNCT.match(src, i)
            if not hit:
                _fail(src, i, "unknown character")
            mark = word = hit.group()
            if mark == "<":
                if src.startswith("<!--", i):
                    _fail(src, i, "HTML-like comment")
                tail = src[i + 1:i + 3]
                if tail[:1] == "/" and (tail[1:] == ">" or (tail[1:] and _starts_name(tail[1:]))):
                    _fail(src, i, "looks like JSX, which is not supported")
                # `TypeScript` files can not hold `JSX`, so a lone `<` is safe there
                if not typed and (state != _DIV or broke):
                    _fail(src, i, "looks like JSX, which is not supported")
            if mark == "--" and broke and src.startswith(">", i + 2):
                _fail(src, i, "HTML-like comment")
            i = hit.end()

            if mark in ("(", "["):
                head = mark == "(" and (last in _HEAD_WORDS or (last == "await" and before == "for"))
                stack.append((mark, head))
                state = _RE
            elif mark == "{":
                stack.append((mark, False))
                state = _RE
            elif mark in _PAIR:
                if not stack:
                    _fail(src, i - 1, f"stray {mark}")
                opened, head = stack.pop()
                if mark == "}" and opened == "${":
                    i, hole = tick(i)
                    if hole:
                        stack.append(("${", False))
                        state = _RE
                    else:
                        state = _DIV
                elif opened != _PAIR[mark]:
                    _fail(src, i - 1, f"stray {mark}")
                elif mark == ")":
                    state = _RE if head else _DIV
                elif mark == "]":
                    state = _DIV
                else:
                    state = _UNSURE  # end of a block, or of a thing you can split
            elif mark in ("++", "--") or (mark == "!" and typed):
                # past a thing on the same line it sticks to that thing; else it leads
                if broke or state == _RE:
                    state = _RE
            elif mark in (".", "?.", "@"):
                state = _UNSURE
            elif typed and mark in (">", ">>", ">>>"):
                state = _UNSURE  # may close a type list
            else:
                state = _RE

        before, last = last, word
        broke = False

    if stack:
        _fail(src, n, f"{stack[-1][0]} has no end")
    return found


_CSS_ESC = r"\\(?:[0-9a-fA-F]{1,6}(?:\r\n|[ \t\r\n\f])?|[^\r\n\f0-9a-fA-F])"
_CSS_NAME = re.compile("(?:[-_a-zA-Z0-9\u0080-\U0010ffff]+|" + _CSS_ESC + ")+")
_CSS_STR = {
    q: re.compile(r"{q}[^{q}\\\n\r\f]*(?:\\(?:\r\n|[\s\S])[^{q}\\\n\r\f]*)*{q}".format(q=q))
    for q in "\"'"
}
_CSS_GAP = re.compile(r"[ \t\r\n\f]*")
# a bare link: no quotes, no `(`, and space just at the end
_CSS_URL = re.compile(
    r"(?:[^)\\\"'( \t\r\n\f\x00-\x08\x0b\x0e-\x1f\x7f]+|" + _CSS_ESC + r")*[ \t\r\n\f]*\)"
)


def _css_plain(name):
    # turn `\` codes back, so a hid `url` is still seen
    def one(hit):
        body = hit.group()[1:]
        if body[0] in "0123456789abcdefABCDEF":
            code = int(body.split()[0], 16)
            return chr(code) if code <= 0x10FFFF else "\ufffd"
        return body

    return re.sub(_CSS_ESC, one, name).lower()


def _css(src):
    # `CSS` has just block notes; `//` means not a thing to it
    found = []
    n = len(src)
    i = 1 if src.startswith("﻿") else 0
    while i < n:
        ch = src[i]
        if src.startswith("/*", i):
            i = _block(src, i, found)
            continue
        if ch in "\"'":
            hit = _CSS_STR[ch].match(src, i)
            if not hit:
                _fail(src, i, "string has no end")
            i = hit.end()
            continue
        hit = _CSS_NAME.match(src, i)
        if not hit:
            if ch == "\\":
                _fail(src, i, "stray backslash")
            if ch == "\0":
                _fail(src, i, "NUL character")
            i += 1
            continue
        i = hit.end()
        if not src.startswith("(", i):
            continue
        name = _css_plain(hit.group())
        if name not in ("url", "url-prefix", "domain"):
            continue
        start = _CSS_GAP.match(src, i + 1).end()
        if src.startswith(("\"", "'"), start):
            continue
        link = _CSS_URL.match(src, start)
        if not link:
            _fail(src, i, f"bad {name}()")
        # old tools do not all read these two the same way, so a `/*` in them is a no
        if name != "url" and "/*" in link.group():
            _fail(src, i, f"cannot tell if {name}() holds a comment")
        i = link.end()
    return found
