# SPDX-License-Identifier: MIT
# each lex mod has one func: comments(src, lang) gives a list of Comment
import importlib
import os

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


def _runs_node(line):
    # true if the tool that the `#!` line starts has the full name `node` or `nodejs`
    words = line[2:].split()
    if words and words[0].rsplit("/", 1)[-1] == "env":
        del words[0]
        # skip known flags and `NAME=x` sets; at a flag we do not know, stop
        while words and (words[0] in _ENV_FLAGS or ("=" in words[0] and not words[0].startswith("-"))):
            del words[0]
    return bool(words) and words[0].rsplit("/", 1)[-1] in ("node", "nodejs")


def language_for(path, first_line=""):
    ext = os.path.splitext(path)[1].lower()
    if ext:
        return BY_EXT.get(ext)
    if first_line.startswith("#!"):
        # ask this first: a path or flag of a `node` line may hold `sh` or `python`
        if _runs_node(first_line):
            return "javascript"
        words = first_line[2:].replace("/", " ").split()
        if {"sh", "bash"} & set(words):
            return "shell"
        if any(w.startswith("python") for w in words):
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
