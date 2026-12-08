# SPDX-License-Identifier: MIT
# shell code and string text must not pass for a note
import unittest

from tests import lexkit
from cave.edit import apply
from cave.model import LexError, Refused


class Case(lexkit.LexCase):
    def good(self, src, *want):
        with self.subTest(src=src):
            self.check("shell", src, list(want))

    def bad(self, *sources):
        for src in sources:
            with self.subTest(src=src):
                self.refuse("shell", src)


class SquareCase(Case):
    def test_found_bugs(self):
        self.bad('declare -A h\nh[key #one]="v"\n', "declare -A h\nh[red #1]=ok\n")

    def test_near_them(self):
        self.bad(
            "h[ #one]=v", "h[key\t#one]=v", "h[key #one]+=v", "_h2[a #b]=1", "x=1 h[a #b]=2",
            "true; h[a #b]=2", "true && h[a #b]=2", "(h[a #b]=2)", "{ h[a #b]=2; }",
            "if h[a #b]=2; then :; fi", 'a="$(h[a #b]=2)"', "h[a[0] #b]=1", 'h["a" #b]=1',
            "h[$x #b]=1", "h[a\\\n #b]=1", "h\\\n[a #b]=1", "declare h[a #b]=1", "unset h[a #b]",
            "read h[a #b]", ">f h[a #b]=1", "h=([a #b]=1)", "h+=(\n [a #b]=1\n)",
            "declare -A h=([x]=1 [a #b]=2)",
        )

    def test_odd_text_in_square(self):
        self.bad(
            "h[a\n#b]=1", "h[a;#b]=1", "h[a|b]=1", "h[(1)]=2", "h[a <<E ]=1\nE\n", "h[a", "echo a[\n",
            "h[a\r\n]=1", "h['a]=1", "$(echo a[)",
        )

    def test_still_read(self):
        self.good("h[key]=v # yes", "# yes")
        self.good("h[ key ]=v # yes", "# yes")
        self.good('h["a #no"]=v h[\'b #no\']=w h[c\\ #no]=x # yes', "# yes")
        self.good("h[k#no]=v h[#no]=w h[$#]=x h[${#y}]=z # yes", "# yes")
        self.good("h[$((i + 1))]=${h[i #no]} # yes", "# yes")
        self.good("ls f[0-9]* *[!a] [ab] # yes", "# yes")
        self.good("[ -n \"$x\" ] # yes", "# yes")
        self.good("[[ $x == a[[:space:]]* ]] # yes", "# yes")
        self.good("case $x in v[0-9]*) ;; esac # yes", "# yes")
        self.good("a=([0]=x [1]=y # one\n [ab]*) # two", "# one", "# two")

    def test_apply_keeps_code(self):
        data = b'declare -A h\nh[key #one]="v"\n'
        with self.assertRaises(Refused):
            apply(data, "shell", {0: "two"})


class CaseWordCase(Case):
    def test_found_bugs(self):
        self.bad(
            "x=\"$(time -p case a in a) echo '\" # the part';; esac)\"\n",
            "x=\"$(function f case a in a) echo '\" # the part';; esac)\"\n",
            "x=\"$(for v do case $v in a) echo '\" # the part';; esac; done)\"\n",
        )

    def test_near_them(self):
        tail = " a in a) echo '\" # no';; esac)\""
        for head in (
            "time -p", "time -p --", "time -- ", "coproc", "coproc N", "function f", "for v do",
            "select v do", "for v in 1 do", "for ((;;)) do", "x=1", ">f", "echo {", "[[ x ]]",
            "function f {", "((1))", "\\time", "ti\\\nme -p",
        ):
            self.bad(f'x="$({head} case{tail}')
        self.bad(
            'x="$( (time -p case' + tail + ")",
            'x="$(ca\\\nse' + tail, 'x="$(case\\\n' + tail, "diff <(time -p case a in a) :;; esac)",
            'x="$((case a in a) echo ))"', 'x="$( ((case a in a) echo ))"',
        )

    def test_false_case(self):
        # a word we must not count, or the `$(` ends too late
        self.bad(
            "x=\"$(echo { case)\"; echo '\"; esac)\" # no'",
            "x=\"$(case a in a) ;; case) ;; esac)\"",
            "x=\"$(case a in (case) ;; esac)\"",
            "x=\"$(case a in b|case) ;; esac)\"",
            "x=\"$(case a in case) ;; esac)\"",
            "case a in a) ;; case ) ;; esac",
        )

    def test_missed_esac(self):
        self.bad(
            'x="$(case a in esac)"', "x=\"$(case a in a) { :; } esac)\"",
            "x=\"$(case a in b|esac) ;; esac)\"", "x=\"$(case a in (esac) ;; esac)\"",
            "x=\"$(case a in a) :;; es\\\nac)\"", "x=\"$(case a in a) echo esac;; esac)\"",
        )

    def test_still_read(self):
        # the blank in " (" keeps it split from `$((`, which is math
        for head in ("", "!", "time", "if", "while", "until", "{", "true;", "true &&", "a |", " (",
                     "f()","if :; then", "for v in 1; do", "for v\ndo", "if :; then :; else"):
            shut = {"if": "; then :; fi", "while": "; do :; done", "until": "; do :; done",
                    "{": "; }", " (": ")","if :; then": "; fi", "for v in 1; do": "; done",
                    "for v\ndo": "; done", "if :; then :; else": "; fi"}.get(head, "")
            self.good(f"x=\"$({head} case a in a) echo '#no';; esac{shut})\" # yes", "# yes")
        self.good("x=$(case a in\n a) ;; # one\n esac) # two", "# one", "# two")
        self.good("x=$(case a in a) case b in b) ;; esac;; esac) # yes", "# yes")
        self.good("x=$(echo 'case' \"case\" \\case lower-case $case x=case) # yes", "# yes")
        self.good("x=$(a # case\n) # yes", "# case", "# yes")
        self.good("x=$(cat <<E\ncase\nE\n) # yes", "# yes")
        self.good("echo case; grep case f # yes", "# yes")
        self.good("case a in a) echo esac;; esac # yes", "# yes")
        self.good("x=$((casement + 1)) # yes", "# yes")

    def test_plain_word_in_sub_is_unsure(self):
        # safe to read, but we do not try to tell
        self.bad("x=$(echo case)", "x=$(grep -c case f)")


class FuzzCase(Case):
    def test_fuzz(self):
        bits = ["case ", "esac", "$(", ")", "[", "]", "a", " ", "# ", "\n", "\\\n", '"', "'", "{ ", "|",
                ";", "in ", "do ", "time ", "=("]
        self.fuzz("shell", bits, rounds=20000)

    def test_never_note_in_key(self):
        for src in ("h[k #x]=1", "a[ b # c ] d"):
            with self.assertRaises(LexError):
                lexkit.comments(src, "shell")


if __name__ == "__main__":
    unittest.main()
