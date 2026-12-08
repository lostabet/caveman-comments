# SPDX-License-Identifier: MIT
# say why a note must stay as it is. when in doubt, keep it.
import ast
import bisect
import re
import textwrap
import unicodedata
import warnings

from .lex import MODULE

SHEBANG = "shebang line"
ENCODING = "encoding line"
LICENCE = "licence or copyright"
SOURCE_MAP = "source map"
GENERATED = "generated code"
DIRECTIVE = "tool directive"
TAG = "doc tag or annotation"
MARKER = "marker"
URL = "URL"
CODE = "commented-out code"
ODD = "control or hidden characters"
NO_PROSE = "no prose"
FOREIGN = "not plain English"
ART = "art or table"
UNKNOWN = "unknown language"


def _rx(*parts, flags=0):
    return re.compile("|".join(parts), flags)


_I = re.IGNORECASE
_HASH = frozenset(("python", "shell", "yaml", "toml", "powershell"))
_SCRIPT = frozenset(("javascript", "typescript"))
_TOP = 40  # a whole file mark must sit in the first lines
_BOM = chr(0xFEFF)

# ---- law text ----

_SPDX = re.compile(r"SPDX-[\w-]+:")
_LICENCE = _rx(
    r"\b(?:licen[cs]\w*|copyright\w*|copyleft|spdx\w*|warrant(?:y|ies)|redistribut\w*|trademarks?)\b",
    r"\ball rights reserved\b",
    r"\bpermission is (?:hereby )?granted\b",
    r"\bpublic domain\b",
    r"\bapache software\b|\bapache,? version\b|\bmozilla public\b|\bcreative commons\b",
    r"\b(?:[al]?gpl|bsd|mpl|cc0|cc-by|gnu)\b",
    r"\bmit licen",
    r"©",
    r"\(c\)\s*(?:19|20)\d\d",
    r"\b(?:authors?|maintainers?)\s*:",
    flags=_I,
)

# ---- made by a tool ----

_GENERATED = _rx(
    r"@generated\b",
    r"\bgenerated\b",
    r"\bauto-?gen\w*",
    r"\bdo(?: not|n't) (?:hand[- ])?(?:edit|modify)\b",
    flags=_I,
)
_GENERATED_FILE = _rx(
    r"@generated\b",
    r"<auto-?generated",
    r"\bauto-?generated\b",
    r"\bautomatically generated\b",
    r"\bcode generated\b",
    r"\b(?:file|code) (?:is|was|has been) generated\b",
    r"^\W*generated (?:by|from|with|using)\b",
    r"\bgenerated\b.{0,80}\bdo not (?:edit|modify)\b",
    r"\bdo not (?:hand[- ])?(?:edit|modify)(?: this file| by hand| manually|\W*$)",
    flags=_I | re.M,
)
_SOURCE_MAP = re.compile(r"source(?:Mapping)?URL\s*=")

# ---- words meant for tools ----

# these count in all spots of a note
_ANYWHERE = _rx(
    r"\b(?:noqa|nopep8|nosec|nosonar|nolint\w*|noinspection|nocov|nocover|nosemgrep|noreorder|pragma)\b",
    r"\btype\s*:\s*ignore",
    r"\beslint-\w|\beslint\s+[\w@/-]+\s*:",
    r"\b(?:istanbul|c8|v8)\s+ignore",
    r"\b(?!re-)\w+-(?:ignore|disable|enable|expect-error|nocheck)",
    r"\bfalls?[ -]?thr(?:ough|u)\b|\bno break\b",
    r"-\*-",
    r"\b(?:webpack|turbopack|rspack|rolldown)[A-Z]\w*",
    r"[#@]__\w+__",
    flags=_I,
)
_MODELINE = re.compile(r"(?:^|\s)(?:vim?|ex):\s*\S")
# these count at the start of a line in a note
_LEAD = _rx(
    r"(?:eslint|jshint|jslint|tslint|prettier|biome|dprint|stylelint|csslint|flowlint)\b",
    r"(?:istanbul|postcss|purgecss|autoprefixer|htmlmin|deno-|vite-)",
    r"(?:pylint|pyright|mypy|pytype|pyre|flake8|bandit|ruff|yapf|isort|autopep8|doctest)\b",
    r"(?:cython|distutils|fmt|type|rtl|yaml)\s*:",
    r"(?:shellcheck|shfmt|shellspec|bats|compdef|autoload|chkconfig|SBATCH|PBS|BSUB)\b",
    r"(?:yamllint|yaml-language-server|actionlint|zizmor|ansible-lint|cloud-\w+|taplo)\b",
    r"(?:checkov|tfsec|trivy|kics|hadolint|semgrep|sonar|codeql|lgtm|snyk|gitleaks)\b",
    r"(?:detect-secrets|renovate|dependabot|codecov|cspell|spell-?checker|markdownlint)\b",
    r"(?:luacheck|stylua|selene|luacov|sqlfluff|psscriptanalyzer|clang-format|editorconfig)\b",
    r"#?(?:end)?region\b",
    # marks that keep or cut code at build time. the `#` must touch the word
    r"#[!_]?(?:ifn?def|if|elif(?:n?def)?|elseif|else|endif|warning|define|undef|include|exclude|endexclude)\b",
    r"In\s*\[[\d ]*\]:",
    r"\{\{\{|\}\}\}",
    r"requires\s+-",
    r"(?:beautify|jsbeautify|uglify|terser|stryker|keep-sorted|LINT\.)",
    r"(?:basedpyright|skipcq|sourcery|mutmut|pylama|pydocstyle)\b",
    r"\$\w",
    # the shape of an off switch, for tools not named here
    r"[a-z][\w-]*\s*:\s*(?:ignore|skip|disable|enable|off|on)\b",
    r"[\w-]+\s+(?:ignore|disable|enable|skip)(?:\s+(?:next|start|stop|end|line|file)\b|$)",
    flags=_I,
)
# cell and head marks of a `notebook` saved as a code file. case counts
_NOTEBOOK = (
    r"(?:Databricks|Fabric|Synapse) notebook source$"
    r"|(?:COMMAND|CELL|PARAMETERS CELL|MARKDOWN|METADATA)\s+(?:-{3,}|\*{3,})"
    r"|(?:MAGIC|META)(?:\s|$)"
    r"|DBTITLE\b"
)
_LEAD_BY_LANG = {
    # a `%` or `!` stuck to a name is a `notebook` or shell line, hid so the file runs
    "python": _rx(_NOTEBOOK, r"(?i:processname|pidfile)\s*:", r"(?:%{1,2}|!{1,2})[A-Za-z_]"),
    "shell": re.compile(r"(?:chkconfig|description|processname|pidfile|config|probe)\s*:", _I),
    "sql": _rx(
        r"\+\s*\w+|(?:liquibase|changeset|rollback|preconditions?|validCheckSum|ignoreLines)\b",
        r"(?:name|depends_on|ref|config|atlas|migrate|comment|runOnChange)\s*:",
        r"(?:depends|requires|conflicts|transactional|record_class)\s*:",
        r"disable_ddl_transaction|(?:no[- ]?)?transaction\b|>\s*statement-breakpoint",
        # marks that split the up and down steps of a change to the stored shape
        r"!\s*\w",
        r"[\s!=+-]*(?:up|down)s?(?:\s+migrations?)?\W*$",
        r"[\s=-]*(?:up|down)\s+migration\b",
        r"[\s-]*create above\b",
        r"(?:deploy|revert|verify)\s+[\w-]+:\S",
        "(?-i:" + _NOTEBOOK + ")",
        flags=_I,
    ),
    "html": _rx(
        r"\[|<!|/?ko\b|build:|noindex\b|/noindex\b|googleo(?:ff|n)\b",
        # the close of a block that a build tool fills or cuts
        r"end(?:bower|build|inject|injector|wiredep)\b|/(?:build|inject)(?![\w./-])",
    ),
    "yaml": re.compile(r"--(?:\s|$)"),  # doc line in a chart file
}
# a line that starts with `=` and then a name or path is read by `Sprockets` and its kin
_EQUALS = re.compile(r"=\s*[\w./\"'<]")
# a run of notes with one of these is the head of a boot script
_INIT_SHELL = re.compile(r"(?:chkconfig|description|processname|pidfile)\s*:", _I)
_INIT = re.compile(r"(?:chkconfig|processname|pidfile)\s*:", _I)
_JS_BLOCK_LEAD = re.compile(r"(?:globals?|exported)\s+[$A-Za-z_]")
# an `HTML` note that holds one of these and no more is a mark for a tool
_HTML_MARKS = frozenset(
    ("more", "sse", "/sse", "endinject", "truncate", "nextpage", "toc", "tocstop", "noteaser", "break", "pagebreak")
)
# the cut mark of a blog post may hold the text of its link
_HTML_MORE = re.compile(r"more(?![\w-])")
_VALE = re.compile(r"vale\s+(?:on|off)")  # the whole line, or else it is just talk
# a mark stuck to the start of the text most times means a tool reads it
_STUCK = frozenset("!#@:=+%$?~^&|<>\\[{.")
_KEY_VALUE = _rx(
    r"[A-Za-z_@$+][\w.-]*:(?=\S)",
    r"[a-z0-9]+(?:-[a-z0-9]+)+:(?:\s|$)",
    r"[A-Za-z_][\w.-]*=\S",
    r"[A-Za-z][\w.-]*\s+[A-Za-z_][\w.-]*=\S",
)
_VERSION = re.compile(r"(?:tag\s*[=:]\s*|pin(?:ned)?\s+)?v\d+(?:\.\d+)*(?![\w])", _I)

# ---- tags and marks ----

_TAG = _rx(
    r"(?<![\w.])@[A-Za-z_]",
    r"(?:^|\s)\\(?:param|brief|returns?|file|ingroup|throws|see|code|endcode)\b",
    # keys for help and script facts. the shell that reads them does not care for case
    r"^\s*\.(?i:SYNOPSIS|DESCRIPTION|PARAMETER|EXAMPLE|INPUTS|OUTPUTS|NOTES|LINK|COMPONENT|ROLE"
    r"|FUNCTIONALITY|FORWARDHELP\w*|REMOTEHELPRUNSPACE|EXTERNALHELP"
    r"|VERSION|GUID|AUTHOR|COMPANYNAME|COPYRIGHT|TAGS|LICENSEURI|PROJECTURI|ICONURI"
    r"|EXTERNALMODULEDEPENDENCIES|REQUIREDSCRIPTS|EXTERNALSCRIPTDEPENDENCIES|RELEASENOTES"
    r"|PRIVATEDATA)\b",
    r"^\s*(?i:PSScriptInfo)\b",
    r"^\W{0,4}:(?:param|type|returns?|rtype|raises?|var|ivar|cvar|meta)\b[^:\n]*:",
    r"^\W{0,4}\.\. [\w-]+::",
    r"^\s*(?:Args|Arguments|Returns|Raises|Yields|Attributes|Parameters|Examples?):\s*$",
    flags=re.M,
)
_MARKUP = _rx(r"</?[A-Za-z][\w:.-]*(?:\s[^<>]*)?/?>", r"<!\[")
_MARKER = _rx(
    r"\b(?:(?i:todo|fixme)|XXX|HACK|BUG|TBD|NOSONAR|FALLTHRU)\b",
    r"^\W{0,4}[A-Z][A-Z0-9_-]+(?:\([^)\n]*\))?:",
    r"^\W{0,4}(?:BEGIN|END|START|STOP|MARK|ANCHOR)\b",
    r"^\W{0,4}\[(?:START|END)\b",
    r"^\s*(?:>>>.*>>>|<<<.*<<<)\s*$",
    # checks hunt for these to stop a push. as one word, or in caps, they count in all spots
    r"\b(?i:nocommit|donotsubmit|donotmerge)\b",
    r"\bDO[ \t]+NOT[ \t]+(?:SUBMIT|MERGE|COMMIT)\b",
    # if not, they count just at the start of a line, or else it is just talk
    r"^\W{0,4}(?i:do[ \t]+not[ \t]+(?:submit|merge|commit))\b",
    flags=re.M,
)
_URL = _rx(r"://", r"\bwww\.\w", r"\bmailto:", r"\burn:\w", flags=_I)

# ---- blocks that run from a start note to an end note ----

_SPANS = (
    (re.compile(r"///\s+\w"), re.compile(r"///$"), frozenset(("python",))),
    (re.compile(r"\W*BEGIN INIT INFO"), re.compile(r"\W*END INIT INFO"), None),
    (
        re.compile(r"\W*(?:BEGIN|START)\b.*\b(?:GENERATED|MANAGED)\b", _I),
        re.compile(r"\W*(?:END|STOP)\b.*\b(?:GENERATED|MANAGED)\b", _I),
        None,
    ),
    (re.compile(r">>>.*>>>$"), re.compile(r"<<<.*<<<$"), None),
    # file set up that `Emacs` reads
    (re.compile(r"Local Variables:$"), re.compile(r"End:$"), None),
    # the head that pairs a script with a `notebook`
    (re.compile(r"jupyter:$"), re.compile(r"---$"), frozenset(("python",))),
)

# ---- old code kept in a note ----

_TICKS = re.compile(r"``[^`\n]*``|`[^`\n]*`")
_CODE = _rx(
    r".*[;{(\[\\]$",
    r"[{}\])]",
    r"```|>>>",
    r".*(?:===|!==|=>|&&|\|\||\+=|-=| == | != )",
    r"(?:(?:const|let|var|local|export)\s+)?[$A-Za-z_][\w.$]*(?:\[[^\]]*\])?\s*"
    r"(?:[-+*/%|&^]|\?\?|\.\.|<<|>>|:)?=(?![=>])\s*\S",
    r"(?:await\s+|new\s+|return\s+)?[$A-Za-z_][\w$]*(?:(?:\?\.|\.|::?|->)[$\w]+)*\(.*\)\s*[;,]?$",
    r"[$A-Za-z_][\w$.:]*\([^)]*,$",
    r"\.[A-Za-z_]\w*\(",
    r"[\"']?[\w.$-]+[\"']?,$",
    r"[\"']?[\w.$-]+[\"']?\s*:\s*\S+,$",
    r"[\"'][^\"']*[\"'],$",
)
_COMMAND = re.compile(
    r"(?:\$ |(?:sudo\s+)?(?:apt-get|apt|brew|cargo|curl|docker|git|kubectl|npm|npx|pip3?|pnpm|wget|yarn)\s+"
    r"(?:install|add|run|build|push|pull|commit|clone|checkout|exec|apply|get)\b)"
)
_WORD_COMMAND = re.compile(
    r"(?:sudo\s+)?(?:apt-get|apt|awk|brew|cargo|cat|cd|chmod|chown|cp|curl|docker|echo|eval|exec|exit|export"
    r"|find|git|go|grep|kill|kubectl|ln|local|ls|make|mkdir|mv|node|npm|npx|pip3?|pnpm|printf|python3?|read"
    r"|rm|rsync|scp|sed|set|sleep|source|ssh|systemctl|tar|test|touch|trap|unset|unzip|wget|xargs|yarn|zip)"
    r"(?=\s)"
)
_ARGS = re.compile(r"(?:^|\s)(?:--?[A-Za-z]|[\"'][^\"'\n]*[\"'](?:\s|$))|[$/|>]|&&")
_CODE_BY_LANG = {
    "script": _rx(
        r"(?:const|let|var)\s+[$A-Za-z_][\w$]*(?::.*)?$",
        r"(?:const|let|var)\s+[\[{]",
        r"import\b.*(?:\bfrom\s+[\"']|\{)|import\s+[\"']",
        r"export\s+(?:default|const|let|var|function|class|type|interface|enum|async|\*)",
        r"(?:async\s+)?function\b.*\(",
        r"(?:class|interface|enum)\s+[A-Z]\w*(?:\s+(?:extends|implements)\s+[\w.]+)?$",
        r"(?:if|for|while|switch|catch)\s*\(",
        r"return(?:\s+[\w$.'\"\[\]-]+)?$",
        r"(?:break|continue|debugger)$",
        r"else(?:\s+if\b.*)?$",
        r"throw\s+new\b|case\s.+:$|default\s*:$",
        r"(?:public|private|protected|readonly|static)\s+[\w$]+\s*[(:=]",
        r"type\s+\w+\s*=",
    ),
    "css": _rx(
        r"-{0,2}[a-z][a-z-]*\s*:\s*[^\s:]+(?:\s+[^\s:]+){0,3}$",
        r"[.#&]-?[A-Za-z_][\w-]*(?:\s*[,>+~:].*)?$",
    ),
    "python": _rx(r"(?:else|try|finally|except\b.*|elif\b.*)\s*:$"),
    "shell": _rx(
        r"(?:fi|done|esac|then|else|do|;;)$",
        r"(?:if|elif|while|until)\s+(?:\[|!|test\b)",
        r"for\s+\w+\s+in\b",
        r"[A-Za-z_]\w*\+?=",
        r"\$\(",
        r"(?:cd|chmod|chown|echo|exit|export|mkdir|rm|sleep|source|sudo|unset)\s+\S+$",
    ),
    "yaml": _rx(
        r"(?:- +)?[\"']?[\w./-]+[\"']?:(?:\s|$)",
        r"- +\S+$",
        r"- +[\"'\[{]",
    ),
    "toml": _rx(r"\[\[?[\w.\"' -]+\]\]?$", r"[\w.\"'-]+\s*=\s*\S"),
    "powershell": _rx(
        r"\$[\w:.]+\s*[-+*/]?=",
        r"[A-Z][a-z]+-[A-Z]\w+(?:\s+(?:[-$'\"(]|\S+$)|$)",
        r"\[[\w.]+(?:\(.*\))?\]",
        r"(?:if|elseif|foreach|while|switch|param|function)\s*[({$]",
        r"(?:function|filter)\s+[\w-]+$",
    ),
    "lua": _rx(
        r"local\s+(?:function\s+)?[\w.]+(?:\s*[=(,<]|$)",
        r"function\s+[\w.:]*\(",
        r"(?:end|else|repeat)$",
        r"(?:if|elseif)\b.*\bthen$",
        r"(?:for|while)\b.*\bdo$",
        r"return(?:\s+[\w.'\"]+)?$",
        r"require\s*[(\"']",
        r".*~=",
    ),
    "sql": _rx(
        r"(?:SELECT|FROM|WHERE|AND|OR|JOIN|LEFT|RIGHT|INNER|ORDER|GROUP|HAVING|LIMIT|INSERT|UPDATE|DELETE"
        r"|CREATE|DROP|ALTER|GRANT|REVOKE|SET|VALUES|UNION|WITH|BEGIN|COMMIT|DECLARE|EXEC|ON|GO)\b",
        r"(?i:select\s.*\bfrom\b|select\s+[\w.*]+\s*(?:,|$)|insert\s+into\b|delete\s+from\b)",
        r"(?i:update\s+[\w.\"]+\s+set\b|grant\s+\w+\s+on\b)",
        r"(?i:create\s+(?:or\s+replace\s+)?(?:temp\w*\s+)?"
        r"(?:table|view|index|unique|function|procedure|trigger|type|schema|database|sequence)\b)",
        r"(?i:(?:alter|drop|truncate)\s+(?:table|view|index|column|schema|database|function)\b)",
        r"(?i:from\s+[\w.\"]+(?:\s+\w+)?$|where\s+[\w.\"]+\s*[=<>!])",
        r"(?i:(?:(?:left|right|inner|full|cross)\s+)?(?:outer\s+)?join\s+[\w.\"]+(?:\s+\w+)?\s+(?:on|using)\b)",
        r"(?i:(?:and|or)\s+[\w.\"]+\s*(?:[=<>!]|\b(?:is|in|like)\b))",
    ),
}
_CODE_BY_LANG["javascript"] = _CODE_BY_LANG["typescript"] = _CODE_BY_LANG["script"]
_PY_SIGNS = frozenset("([{=.+*/%<>|&^~\"'")
_PY_CODING = re.compile(r"coding[=:]\s*[-\w.]+")
_PY_HEAD = re.compile(r"(?:async\s+)?(?:if|for|while|with|def|class)\b")


def _lines(comment, src, lang):
    # the text of a note, line by line, with the edge marks cut off
    out = []
    for line in comment.body(src).splitlines():
        line = line.strip()
        if comment.kind == "block":
            if lang != "html":
                line = re.sub(r"^\*+(?=\s|$|[@!#=])", "", line)
        elif lang in _HASH:
            line = line.lstrip("#")
        elif lang in _SCRIPT:
            line = line.lstrip("/")
        elif not re.match(r"--(?:\s|$)", line):
            line = line.lstrip("-")
        out.append(line.strip())
    return out


def _parses(text):
    # true if `Python` can read the text as code that does a thing
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return False
    except (RecursionError, MemoryError):
        return True  # too deep to judge, so keep it
    signs = not _PY_SIGNS.isdisjoint(text)
    for node in tree.body:
        if not isinstance(node, ast.Expr):
            return True
        value = node.value
        if isinstance(value, (ast.Name, ast.Constant)):
            continue  # one word is just talk
        if signs or isinstance(value, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom)):
            return True
    return False


def _is_code(lines, lang):
    rules = _CODE_BY_LANG.get(lang)
    for line in lines:
        if not line:
            continue
        # code names in back ticks are part of talk, not old code
        seen = _TICKS.sub("§", line)
        if _CODE.match(seen) or _COMMAND.match(seen) or (rules and rules.match(seen)):
            return True
        word = _WORD_COMMAND.match(seen)
        if word and _ARGS.search(seen, word.end()):
            return True
        if lang == "python":
            # the head of a block can not be read by its own self, so lend it a `pass`
            head = line.endswith(":") and _PY_HEAD.match(line)
            if _parses(line + " pass" if head else line):
                return True
    return False


def _tag(text):
    return bool(_TAG.search(text) or _MARKUP.search(_TICKS.sub("§", text)))


class _Note:
    def __init__(self, comment, src, lang):
        self.comment = comment
        self.lines = _lines(comment, src, lang)
        self.text = "\n".join(self.lines)
        self.raw = comment.raw(src)
        self.body = comment.body(src)


def _spread(note, lang):
    # a find that holds for the lines next to it, too
    # an `SPDX` line is whole by its own self, so it does not spread
    lines = [line for line in note.lines if not _SPDX.match(line)]
    text = "\n".join(lines)
    if _LICENCE.search(text):
        return LICENCE
    if _GENERATED_FILE.search(text):
        return GENERATED
    if _tag(text):
        return TAG
    if _MARKER.search(text):
        return MARKER
    if _is_code(lines, lang):
        return CODE
    return None


def _directive(note, lang):
    if _ANYWHERE.search(note.text) or _MODELINE.search(note.text):
        return True
    body = note.body
    if note.comment.kind == "block":
        body = body.lstrip("*")
    if body[:1] in _STUCK:
        return True
    if lang == "html" and (body.strip() in _HTML_MARKS or _HTML_MORE.match(body)):
        return True
    # a cell mark, with a name or not: lose it and two cells turn to one
    if lang == "python" and note.text.startswith("%%"):
        return True
    extra = _LEAD_BY_LANG.get(lang)
    for line in note.lines:
        if _LEAD.match(line) or _KEY_VALUE.match(line) or _VERSION.match(line) or _EQUALS.match(line):
            return True
        if _VALE.fullmatch(line) or line.startswith(("^", ":")) or (extra and extra.match(line)):
            return True
        if lang in _SCRIPT and note.comment.kind == "block" and _JS_BLOCK_LEAD.match(line):
            return True
    return False


def _switch(text):
    # one lone word with an odd shape is most like a switch for a tool
    words = text.split()
    if len(words) != 1:
        return False
    word = words[0].strip(".!?,;")
    return bool(re.search(r"\w[-_:=./]\w|[a-z][A-Z]", word)) or (len(word) > 2 and word.isupper())


def _own(note, lang):
    # why this one note must stay, judged on its own text
    text = note.text
    if any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs") and c not in "\t\n\r\f\v" for c in note.raw):
        return ODD
    if _LICENCE.search(text):
        return LICENCE
    if _SOURCE_MAP.search(text):
        return SOURCE_MAP
    if _GENERATED.search(text):
        return GENERATED
    if _directive(note, lang):
        return DIRECTIVE
    if _tag(text):
        return TAG
    if _MARKER.search(text):
        return MARKER
    if _URL.search(text):
        return URL
    if _is_code(note.lines, lang):
        return CODE
    if _switch(text):
        return DIRECTIVE
    if not re.search(r"[^\W\d_]", text):
        return NO_PROSE
    if any(c.isalpha() and not c.isascii() for c in text):
        return FOREIGN
    if any(0x2500 <= ord(c) <= 0x259F for c in text) or any(  # box and block shapes
        _TICKS.sub("§", line).count("|") > 1 for line in note.lines
    ):
        return ART
    return None


class _File:
    # all the facts on one file, found once

    def __init__(self, found, src, lang):
        self.found, self.src, self.lang = found, src, lang
        self.count = len(found)
        breaks = [m.start() for m in re.finditer("\n|\r(?!\n)", src)]
        self.notes = [_Note(c, src, lang) for c in found]
        self.at = {c: i for i, c in enumerate(found)}
        self.row = []  # line of the first char of each note, from 0
        alone = []  # true if just blank space leads up to the note
        column = []
        for c in found:
            row = bisect.bisect_left(breaks, c.start)
            start = breaks[row - 1] + 1 if row else 0
            self.row.append(row)
            column.append(c.start - start)
            alone.append(not src[start:c.start].strip(" \t\f\v\r" + _BOM))
        self.generated = any(
            row < _TOP and _GENERATED_FILE.search(note.text) for row, note in zip(self.row, self.notes)
        )
        self.near = [None] * self.count
        first = 0
        for i in range(1, self.count + 1):
            joins = (
                i < self.count
                and found[i].kind == found[i - 1].kind == "line"
                and self.row[i] == self.row[i - 1] + 1
                and alone[i]
                and (alone[i - 1] or column[i] == column[i - 1])
            )
            if not joins:
                self._group(first, i)
                first = i
        self._spans()

    def _group(self, first, stop):
        notes = self.notes[first:stop]
        why = None
        for note in notes:
            why = _spread(note, self.lang)
            if why:
                break
        # code split on two or more lines is seen just when read as one
        if not why and self.lang == "python" and len(notes) > 1:
            text = textwrap.dedent("\n".join(note.body.lstrip("#") for note in notes))
            if _parses(text):
                why = CODE
        if not why and self.lang in _HASH:
            head = _INIT_SHELL if self.lang == "shell" else _INIT
            if any(head.match(line) for note in notes for line in note.lines):
                why = DIRECTIVE
        if why:
            self.near[first:stop] = [why] * (stop - first)

    def _spans(self):
        for start, end, langs in _SPANS:
            if langs and self.lang not in langs:
                continue
            inside = False
            for i, note in enumerate(self.notes):
                held = inside
                # a mark may sit on each line of a block note
                for line in note.lines:
                    if not inside and start.match(line):
                        inside = held = True
                    elif inside and end.match(line):
                        inside = False
                if held:
                    # with no end mark, all that comes next is kept
                    self.near[i] = self.near[i] or MARKER


_last = None


def _facts(found, src, lang):
    global _last
    last = _last
    if not (
        last
        and last.found is found
        and last.src is src
        and last.lang == lang
        and last.count == len(found)
    ):
        last = _last = _File(found, src, lang)
    return last


def generated(found, src, lang):
    # true if a note near the top says a tool made this file
    return _facts(found, src, lang).generated


def reason(comment, found, src, lang):
    # why `comment` must not be changed, or `None` if it may be
    if lang not in MODULE:
        return UNKNOWN
    facts = _facts(found, src, lang)
    i = facts.at.get(comment)
    if i is None:
        facts = _File([comment], src, lang)
        i = 0
    note = facts.notes[i]
    if note.raw.startswith("#!") and src[:comment.start] in ("", _BOM):
        return SHEBANG
    if lang in _HASH and facts.row[i] < 2 and _PY_CODING.search(note.text):
        return ENCODING
    why = _own(note, lang)
    if why == NO_PROSE:
        return facts.near[i] or why  # a blank line in a block of law text
    if why:
        return why
    if facts.generated:
        return GENERATED
    return facts.near[i]
