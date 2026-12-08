# SPDX-License-Identifier: MIT
# find notes in `Lua` and `SQL`. when in doubt, raise `LexError`.
import re

from ..model import Comment, LexError


def comments(src, lang):
    if lang == "lua":
        return _lua(src)
    if lang == "sql":
        return _sql(src)
    raise LexError(f"no lexer for {lang}")


def _fail(src, pos, why):
    line = src.count("\n", 0, pos) + 1
    raise LexError(f"line {line}: {why}")


def _start(src):
    if "\0" in src:
        _fail(src, src.index("\0"), "NUL character")
    return 1 if src.startswith("\ufeff") else 0


_END = re.compile("[\n\r]")


def _line_end(src, i):
    hit = _END.search(src, i)
    return hit.start() if hit else len(src)


# `Lua`

# all the marks that can start a thing we care for, or that true `Lua` code can't hold
_LUA_STOP = re.compile("[\"'\\-\\[/\n\r`!$@?\\\\]")
# the start mark of a long string: `[`, some `=`, then `[`
_LUA_LONG = re.compile(r"\[(=*)\[")
# `\z` eats all the white space past it, line ends and all
_LUA_STR = {
    q: re.compile(
        r"{q}[^{q}\\\n\r]*"
        r"(?:(?:\\z[ \t\n\r\f\v]*(?![ \t\n\r\f\v])|\\(?:\r\n|\n\r|[^z]))[^{q}\\\n\r]*)*"
        r"{q}".format(q=q)
    )
    for q in "\"'"
}


def _lua_long(src, i, hit):
    # give the start and end of the shut mark that has the same count of `=`
    shut = "]" + hit.group(1) + "]"
    stop = src.find(shut, hit.end())
    if stop < 0:
        _fail(src, i, "long bracket has no end")
    return stop, stop + len(shut)


def _lua(src):
    found = []
    n = len(src)
    i = _start(src)
    if src.startswith("#", i):
        # `Lua` skips a first line that starts with `#`
        i = _line_end(src, i)
    slashes = False  # a `//` sits on this line

    while True:
        spot = _LUA_STOP.search(src, i)
        if not spot:
            return found
        i = spot.start()
        ch = src[i]

        if ch in "\n\r":
            slashes = False
            i += 1
        elif ch == "-":
            if not src.startswith("--", i):
                i += 1
                continue
            hit = _LUA_LONG.match(src, i + 2)
            if not hit:
                stop = _line_end(src, i)
                found.append(Comment(i, stop, i + 2, stop, "line"))
                i = stop
                continue
            # some forks of `Lua` use `//` for notes, and then this would not be one
            if slashes:
                _fail(src, i, "long comment past // may be code in some Lua forks")
            stop, end = _lua_long(src, i, hit)
            found.append(Comment(i, end, hit.end(), stop, "block"))
            i = end
        elif ch == "[":
            hit = _LUA_LONG.match(src, i)
            if hit:
                if slashes:
                    _fail(src, i, "long string past // may be code in some Lua forks")
                i = _lua_long(src, i, hit)[1]
            elif src.startswith("[=", i):
                _fail(src, i, "bad long bracket")
            else:
                i += 1
        elif ch in "\"'":
            hit = _LUA_STR[ch].match(src, i)
            if not hit:
                _fail(src, i, "string has no end")
            i = hit.end()
        elif ch == "/":
            if src.startswith("/*", i):
                _fail(src, i, "C-like comment is not standard Lua")
            if src.startswith("//", i):
                slashes = True
                i += 2
            else:
                i += 1
        else:
            _fail(src, i, f"{ch} is not standard Lua")


# `SQL`: there are lots of kinds, and we don't know which one a file is in.
# where two kinds would not see the same notes, we raise.

_SPACE = re.compile(r"[ \t\n\r\f\v]+")
_WORD = re.compile("[A-Za-z_\x80-\U0010ffff][A-Za-z0-9_$\x80-\U0010ffff]*")
_NUMBER = re.compile(r"[0-9][A-Za-z0-9_]*")
_DOLLAR = re.compile(
    "\\$(?:[A-Za-z_\x80-\U0010ffff][A-Za-z0-9_\x80-\U0010ffff]*)?\\$"
)
_PARAM = re.compile(r"\$[0-9]+")
# in a `/*!` or `/*+` mark: plain strings are safe, these left on their own are not
_PLAIN_STR = re.compile(r"""'[^'\\]*'|"[^"\\]*"|`[^`\\]*`""")
_RISK = re.compile(r"""['"`#\\]|--|/\*""")
# tool lines such as `PROMPT` hold free text, which may have lone quote marks
_TOOL_WORDS = frozenset(("rem", "remark", "prompt", "ttitle", "btitle"))
_TOOL_RISK = re.compile(r"""['"`]|--|/\*|\$\$""")
# past one of these, a word such as `prompt` is a name in real code
_NAME_SPOTS = frozenset("( , . = select set where and or by".split())
_DELIMITERS = frozenset((";", "//", "|", "||"))


def _first_on_line(src, i):
    j = i - 1
    while j >= 0 and src[j] in " \t\ufeff":
        j -= 1
    return j < 0 or src[j] in "\n\r"


def _quoted(src, i):
    # a string, or a name in quote marks; two marks in a row stand for one
    mark = src[i]
    j = i + 1
    while True:
        j = src.find(mark, j)
        if j < 0:
            _fail(src, i, "quote has no end")
        back = j
        while src[back - 1] == "\\":
            back -= 1
        if (j - back) % 2:
            # some kinds read `\` then a quote as text, some as the end
            _fail(src, j, "backslash before a quote depends on the SQL dialect")
        if not src.startswith(mark, j + 1):
            break
        j += 2
    end = j + 1
    # some kinds have strings that start and end with three marks
    three = mark * 3
    if src.startswith(three, i):
        other = src.find(three, i + 3)
        if other >= 0 and other + 3 != end:
            _fail(src, i, "triple quotes depend on the SQL dialect")
    return end


def _box_end(src, i):
    # some kinds read `[...]` as one name; give the spot of its end `]`, or `None`
    j = i + 1
    while True:
        j = src.find("]", j)
        if j < 0:
            return None
        if not src.startswith("]", j + 1):
            return j
        j += 2


def _block(src, i, found):
    # read a `/*` mark; true if it may be run as code, so it is not a note
    stop = src.find("*/", i + 2)
    if stop < 0:
        _fail(src, i, "block comment has no end")
    # some kinds nest these marks and some do not
    if src.find("/*", i + 2, stop + 1) >= 0:
        _fail(src, i, "nested block comment depends on the SQL dialect")
    runs = src.startswith(("!", "M!", "+"), i + 2)
    if runs:
        # one kind of `SQL` reads what it holds as code, so it must end at the same spot
        if _RISK.search(_PLAIN_STR.sub(" ", src[i + 3:stop])):
            _fail(src, i, "cannot tell where this executable comment ends")
    else:
        found.append(Comment(i, stop + 2, i + 2, stop, "block"))
    return stop + 2, runs


def _sql(src):
    found = []
    n = len(src)
    i = _start(src)
    last = ""  # the last word or mark, in small case; notes do not count
    # some kinds read `[...]` as a name, and some read `{...}` as a note
    box = None  # the end mark of a `[` or `{` we are in
    boxes = True  # false once no `]` is left that could end such a name
    split = ";"  # the mark that ends one step, as set by `DELIMITER`

    while i < n:
        hit = _SPACE.match(src, i)
        if hit:
            i = hit.end()
            continue
        if box is not None and i >= box:
            box = None
        ch = src[i]
        note = False
        token = ch

        if split != ";" and src.startswith(split, i):
            end = i + len(split)
            if split == "//":  # `|` may be a plain math sign, so it can't count
                token = ";"
        elif src.startswith("--", i):
            end = _line_end(src, i)
            if src.startswith("\r", end) and not src.startswith("\r\n", end):
                _fail(src, end, "a lone CR may or may not end this comment")
            # one kind needs a space here, else it reads two `-` signs. a
            # new step can't start with `-`, so there it must be a note.
            if src[i + 2:i + 3] > " " and last not in ("", ";"):
                _fail(src, i, "-- with no space after it may be code")
            found.append(Comment(i, end, i + 2, end, "line"))
            note = True
        elif src.startswith("/*", i):
            end, runs = _block(src, i, found)
            note = not runs
        elif ch in "\"'`":
            end = _quoted(src, i)
        elif ch == "$":
            hit = _DOLLAR.match(src, i)
            if hit:
                mark = hit.group()
                stop = src.find(mark, hit.end())
                if stop < 0:
                    _fail(src, i, "dollar quote has no end")
                end = stop + len(mark)
            else:
                hit = _PARAM.match(src, i)
                end = hit.end() if hit else i + 1
        elif ch == "#":
            _fail(src, i, "# may be a comment or code, by SQL dialect")
        elif ch == "\\":
            _fail(src, i, "backslash command or escape outside quotes")
        elif src.startswith("//", i):
            _fail(src, i, "// may be a comment in some SQL dialects")
        elif src.startswith("*/", i):
            _fail(src, i, "stray */")
        elif ch == "/":
            end = i + 1
            # a lone `/` line past `;` runs the code in some tools
            if last == ";" and _first_on_line(src, i):
                token = ";"
        elif ch == "[":
            end = i + 1
            if box is None and boxes:
                box = _box_end(src, i)
                boxes = box is not None
        elif ch == "{":
            end = i + 1
            if box is None:
                stop = src.find("}", end)
                box = stop if stop >= 0 else None
        elif ch == ".":
            end = i + 1
            if last in ("", ";") and _first_on_line(src, i) and src[end:end + 1].isalpha():
                if _TOOL_RISK.search(src, end, _line_end(src, end)):
                    _fail(src, i, "cannot read this tool command")
        else:
            hit = _WORD.match(src, i)
            if not hit:
                hit = _NUMBER.match(src, i)
                end = hit.end() if hit else i + 1
                token = src[i:end]
            else:
                end = hit.end()
                token = hit.group().lower()
                if token in ("q", "nq") and src.startswith("'", end):
                    _fail(src, i, "q-quoted string is not supported")
                if token == "stdin" and last == "from":
                    _fail(src, i, "raw COPY data is not supported")
                if token in _TOOL_WORDS and last not in _NAME_SPOTS and _first_on_line(src, i):
                    if _TOOL_RISK.search(src, end, _line_end(src, end)):
                        _fail(src, i, "cannot read this tool command")
                if token == "delimiter" and last in ("", ";") and _first_on_line(src, i):
                    end = _line_end(src, end)
                    split = src[hit.end():end].strip()
                    if split not in _DELIMITERS:
                        _fail(src, i, "this DELIMITER is not supported")
                    token = ";"

        if box is not None and i < box and (note or end > box):
            _fail(src, i, "what [ ] or { } holds depends on the SQL dialect")
        if not note:
            last = token
        i = end
    return found
