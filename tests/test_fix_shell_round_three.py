# SPDX-License-Identifier: MIT
# text in a string, glob or doc must not be read as a note
import unittest

from tests import lexkit
from cave import protect
from cave.lex import comments
from cave.model import LexError


class ShellCase(lexkit.LexCase):
    def good(self, src, *want):
        with self.subTest(src=src):
            self.check("shell", src, list(want))

    def bad(self, *sources):
        for src in sources:
            with self.subTest(src=src):
                self.refuse("shell", src)

    def test_nested_glob(self):
        self.bad(
            "shopt -s extglob\nv='(#c\n)'\n[[ $v == @((#c\n)) ]] && echo y\n",
            "[[ $v == !((#c\n)) ]]",
            "ls @(a|(#c\n))",
            "ls @(a(#c\n))",
            "ls +(x=(#c\n))",
            "[[ $v == @( (#c\n) ) ]]",
            "case $v in @((#c\n))) ;; esac",
            "ls @((a<<E))\necho \"\nE\n# x\n\" #\"\n",
        )
        self.good("ls @(a|(b)) # yes", "# yes")
        self.good("[[ $v == @((a)|b) ]] # yes", "# yes")

    def test_bang_math(self):
        self.bad(
            "!((x<<y))\necho \"\ny\n# not a comment\n\" #\"\n",
            "if !((x)); then :; fi",
            "a && !((x))",
        )
        self.good("! ( a ) # yes", "# yes")
        self.good("if ! (( x )); then :; fi # yes", "# yes")
        self.good("! (( x << 2 ))\n# yes", "# yes")
        self.good("ls !(c) # yes", "# yes")

    def test_split_end_word(self):
        self.bad(
            "cat <<EOF\nEO\\\nF\necho \"\nEOF\n# x\n\" #\"\n",
            "cat <<-EOF\n\tEO\\\nF\necho \"\nEOF\n# x\n\" #\"\n",
            "cat <<-EOF\n\tEO\\\n\tF\necho \"\nEOF\n# x\n\" #\"\n",
            "cat <<EOF\nE\\\nO\\\nF\necho \"\nEOF\n# x\n\" #\"\n",
        )
        self.good("cat <<EOF\na \\\nb \\\nc\nEOF\n# yes", "# yes")
        self.good("cat <<'EOF'\nEO\\\nF\nEOF\n# yes", "# yes")

    def test_paren_past_end_word(self):
        for line in ("E x)", "Ex)", "E echo b)", "E)", "E )", "E\\\n x)"):
            self.bad(f"a=$(cat <<E\n{line}\necho \"\nE\n)\n# x\n\" #\"\n")
        self.bad("a=$(cat <<'E'\nE x)\nE\n)", "cat <(cat <<E\nE x)\nE\n)")
        self.good("a=$(cat <<E\n(b) E\nE x\nE\n) # yes", "# yes")
        self.good("cat <<E\nE x)\nE\n# yes", "# yes")

    def test_dollar_quote(self):
        self.bad(
            "a=$'\\'' # x",
            "a=$'it\\'s'\n# x\n",
            "echo $'a\\'\n# x\n'",
            "a=$'\\' '\n# x\n' '",
            "a=$(echo $'\\'') # x",
            "a=${b:-$'\\''} # x",
        )
        self.good("a=$'a\\n' # yes", "# yes")
        self.good("a=$'a\\\\' b='c' # yes", "# yes")
        self.good("IFS=$'\\n\\t'\n# yes", "# yes")

    def test_return_and_heredoc(self):
        self.bad(
            "cat <<EOF\r\nEOF\necho \"\nEOF\r\n# x\n\" #\"\n",
            "cat <<EOF\nEOF\r\necho \"\nEOF\n# x\n\" #\"\n",
            "cat <<-EOF\n\tEOF\r\necho \"\nEOF\n# x\n\" #\"\n",
            "cat <<\"EOF\" \r\nEOF\r\n# x\r\n",
            "cat <<A <<B\r\nA\r\nB\r\n# x\r\n",
            "cat <<EOF | b\r\nEOF\r\n# x\r\n",
            "cat <<EOF # a\r\nEOF\r\n# x\r\n",
            "cat <<EOF\r\na\\\r\nEOF\r\n# x\r\n",
        )
        self.good("echo a\r\n# yes\r\n", "# yes")
        self.good("cat <<EOF\nx\nEOF\n# yes\n", "# yes")
        # all shells end these docs at the same line
        self.good("cat <<EOF\r\nx\r\nEOF\r\n# yes\r\n", "# yes")
        self.good("cat <<EOF\nx\nEOF\n# yes\r\n", "# yes")

    def test_alias(self):
        self.bad(
            "shopt -s expand_aliases\n# x\n",
            "shopt -s expand_ali\\\nases\n",
            "alias q='echo \"'\nq\n# x\n\"\n",
            "alias q=\"echo '\"\n",
            "alias q=echo\\ \\\"\n",
            "alias a=b q='`'\n",
            "command alias q='\"'\n",
            "\\alias q='\"'\n",
            "true && alias q='\"'\n",
            "a=$(alias q='\"')\n",
            "alias q='#'\n",
            "alias q='cat <<E'\n",
            "alias q='echo $('\n",
            "alias q=$'\\x22'\n",
        )
        self.good("alias ll='ls -alF' la='ls -A' # yes", "# yes")
        self.good("alias grep='grep --color=auto'\n# yes", "# yes")
        self.good("alias g=\"git log --format='%h'\" # yes", "# yes")
        self.good("alias ..='cd ..'; alias h='history | grep' # yes", "# yes")
        self.good("alias # it's a list\n# yes", "# it's a list", "# yes")
        self.good("alias d=\"cd $(dirname \"$0\")\" # yes", "# yes")
        self.good("echo 'alias q=\"' # yes", "# yes")

    def test_deep_alias(self):
        with self.assertRaises(LexError):
            comments("alias a=\"$(" * 500, "shell")

    def test_fuzz(self):
        self.fuzz("shell", ["alias ", "x=", "@(", "!(", "(", ")", "$'", "\\'", "'", '"', "<<E\n", "E\n",
                            "E\\\n", "$(", "\r\n", "\n", "# "], rounds=5000)


class PowerCase(lexkit.LexCase):
    def test_stop_mark(self):
        for src in ("cmd --% a && b # x", "cmd --% a || b # x", "cmd --% a | b"):
            with self.subTest(src=src):
                self.refuse("powershell", src)
        self.check("powershell", "cmd --% a & b # no\n# yes && no", ["# yes && no"])


class MarkCase(unittest.TestCase):
    def test_build_marks(self):
        for mark in ("#elseif X", "#warning old", "#!if X", "#_if X", "#!endif", "#_endif"):
            for lang, src in (
                ("javascript", f"// {mark}\n"),
                ("typescript", f"// {mark}\n"),
                ("css", f"/* {mark} */\n"),
                ("html", f"<!-- {mark} -->\n"),
            ):
                with self.subTest(lang=lang, mark=mark):
                    found = comments(src, lang)
                    self.assertEqual(protect.reason(found[0], found, src, lang), protect.DIRECTIVE)

    def test_talk_stays_free(self):
        for src in ("// we give a warning here\n", "// see the #warning line above\n"):
            found = comments(src, "javascript")
            self.assertIsNone(protect.reason(found[0], found, src, "javascript"))


if __name__ == "__main__":
    unittest.main()
