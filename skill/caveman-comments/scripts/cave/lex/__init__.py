# SPDX-License-Identifier: MIT
# each lex mod has one `def`: `comments(src, lang)` gives a list of `Comment`
import importlib
import os
import re

from ..model import LexError

BY_EXT = {
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".mts": "typescript", ".cts": "typescript",
    ".css": "css",
    ".py": "python", ".pyi": "python",
    ".sh": "shell", ".bash": "shell",
    ".yml": "yaml", ".yaml": "yaml",
    ".toml": "toml",
    ".ps1": "powershell", ".psm1": "powershell", ".psd1": "powershell",
    ".lua": "lua",
    ".sql": "sql",
    ".html": "html", ".htm": "html",
}
MODULE = {
    "javascript": "cfamily", "typescript": "cfamily", "css": "cfamily",
    "python": "python",
    "shell": "hashmark", "yaml": "hashmark", "toml": "hashmark", "powershell": "hashmark",
    "lua": "luasql", "sql": "luasql",
    "html": "html",
}


# `env` flags that take no word of their own, so the tool may come next
_ENV_FLAGS = ("-S", "-i", "--split-string", "--ignore-environment")


def _tool(line):
    # the name, with no path, of what the `#!` line starts; "" if we can not tell
    words = line[2:].split()
    if words and words[0].rsplit("/", 1)[-1] == "env":
        del words[0]
        # skip known flags and `NAME=x` sets; at a flag we do not know, stop
        while words and (words[0] in _ENV_FLAGS or ("=" in words[0] and not words[0].startswith("-"))):
            del words[0]
    return words[0].rsplit("/", 1)[-1] if words else ""


# full names, no more: `python` or `pythonw`, then if there, a tag such as `3` or `3.12`
_PYTHON = re.compile(r"pythonw?(?:[0-9]+(?:\.[0-9]+)?)?")


def language_for(path, first_line=""):
    ext = os.path.splitext(path)[1].lower()
    if ext:
        return BY_EXT.get(ext)
    if first_line.startswith("#!"):
        # paths and `args` do not count, as they can hold `sh` when some else tool runs
        tool = _tool(first_line)
        if tool in ("node", "nodejs"):
            return "javascript"
        if tool in ("sh", "bash"):
            return "shell"
        if _PYTHON.fullmatch(tool):
            return "python"
    return None


def comments(src, lang):
    if lang not in MODULE:
        raise LexError(f"no lexer for {lang}")
    try:
        mod = importlib.import_module(f".{MODULE[lang]}", __name__)
    except ImportError as e:
        raise LexError(f"no lexer for {lang}") from e
    return mod.comments(src, lang)
