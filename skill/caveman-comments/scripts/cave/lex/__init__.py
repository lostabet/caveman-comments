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


def language_for(path, first_line=""):
    ext = os.path.splitext(path)[1].lower()
    if ext:
        return BY_EXT.get(ext)
    if first_line.startswith("#!"):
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
