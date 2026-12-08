# SPDX-License-Identifier: MIT
# a `[[` we can not place must not let string text pass for a note
import unittest

from tests import lexkit
from cave.edit import apply
from cave.model import Refused

# the `#` in here is code, not a note
TEST = '[[ "x #the old one" =~ (x #the old one|y\\n) ]]'

OPENERS = (
    "time -p", "time --", "time -p --", "! time -p", "time -p !", "coproc", "coproc NAME", "function g",
    "for v do", "select v do", "for v in 1 do", "for ((;;)) do", "coproc N {", "for v do {",
    "x=1", "x+=1", "h[0]=1", "x=(1)", ">f", "2>f <g", "<<<w", "&>f", "{ :; }", "((1))", "(a)",
    "if :; then :; fi", "ti\\\nme -p",
)

WRAPS = ("{}", "({})", "( {} )", "x=$({})", 'x="$({})"', "cat <({})", "cat >({})", "{{ {}; }}")


class Case(lexkit.LexCase):
    def good(self, src, *want):
        with self.subTest(src=src):
            self.check("shell", src, list(want))

    def bad(self, *sources):
        for src in sources:
            with self.subTest(src=src):
                self.refuse("shell", src)


class OpenerCase(Case):
    def test_found_bug(self):
        src = f"time -p {TEST} && echo yes\n"
        self.bad(src)
        with self.assertRaises(Refused):
            apply(src.encode(), "shell", {0: "two"})

    def test_each_opener(self):
        for head in OPENERS:
            for wrap in WRAPS:
                self.bad(wrap.format(f"{head} {TEST}") + "\n")

    def test_function_head_in_sub(self):
        for head in ("function g {", "function g () {"):
            self.bad(f"x=$({head} {TEST}; }})")

    def test_split_words(self):
        self.bad(
            f"[\\\n{TEST[1:]}", f"[[\\\n{TEST[2:]}", f"t\\\nhen {TEST}", f"co\\\nproc N {TEST}",
            f"fun\\\nction g {TEST}",
        )

    def test_end_of_test_is_unsure(self):
        self.bad(
            "[[ x =~ ( ]] #no) ]]", "[[ x =~ a|]] #no ]]", "[[ x =~ ( a ]] || b =~ (c #no) )",
            "( [[ x ) ]] #no", "[[ x =~ a=(b #no) ]]", "[[ x == a+=(b #no) ]]",
        )


class OtherKeyCase(Case):
    # `case` and `esac` go by the same rule, in or out of `$(`
    def test_unsure_case(self):
        for head in OPENERS:
            if head in ("{ :; }", "((1))", "(a)", "if :; then :; fi"):
                head += " >f"
            self.bad(f"{head} case a in a) ;; esac", f"({head} case a in a) ;; esac)")

    def test_unsure_esac(self):
        self.bad("case a in a) { :; } esac", "case a in a) time -p esac", "case a in esac")


class StillReadCase(Case):
    def test_openers_we_know(self):
        for head, tail in (
            ("", ""), ("!", ""), ("time", ""), ("! time", ""), ("time !", ""), ("a &&", ""),
            ("a ||", ""), ("a |", ""), ("a;", ""), ("a &", ""), ("a\n", ""), ("if", "; then :; fi"),
            ("while", "; do :; done"), ("until !", "; do :; done"), ("if a; then", "; fi"),
            ("if a; then b; else", "; fi"), ("if a; then b; elif", "; then c; fi"), ("{", "; }"),
            ("(", ")"), ("f()", ""), ("f () ", ""), ("function g () ", ""), ("function g {", "; }"),
            ("function a:b-c() {", "; }"), ("function g\n{", "\n}"), ("g() {", "; }"),
            ("if (a) then", "; fi"), ("if ((1)) then", "; fi"), ("if [[ a ]] then", "; fi"),
            ("if { a; } then", "; fi"), ("for v in 1 2; do", "; done"), ("for v; do", "; done"),
            ("for v\ndo", "\ndone"), ("for ((;;)); do", "; done"), ("select v in a; do", "; done"),
            ("case $x in a)", ";; esac"), ("case $x in (a)", ";; esac"), ("case $x in -h|--help)", ";; esac"),
            ("case $x in\n time)", ";; esac"), ("while read -r a; do", "; done <f"),
        ):
            self.good(f"{head} [[ $a =~ (x #no) ]] {tail} # yes".replace("(x #no)", "'(x #no)'"), "# yes")
            self.good(f"{head} [[ $a == b ]] {tail} # yes", "# yes")

    def test_ordinary_script(self):
        src = (
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n"
            "x=1\n"
            "IFS= read -r line <f # one\n"
            "function main {\n"
            "  [[ -n ${1:-} ]] || return 1 # two\n"
            "  if [[ $1 == -* && ( -z $x || $1 =~ ^-([a-z]+)$ ) ]]; then\n"
            "    echo [[ ]] case esac time do # three\n"
            "  fi >>log\n"
            "  while [[ $x -lt 3 ]]; do ((x++)); done\n"
            "  { [[ -f a ]] && cat a; } 2>/dev/null\n"
            "  [[ $x == a ||\n     $x == b ]] && echo\n"
            "  [[ ( $x == a )]] && time ls -l # four\n"
            "  case $1 in\n"
            "    -p) [[ $x ]] ;;\n"
            "    --) ;;\n"
            "  esac\n"
            "}\n"
            'y="$([[ -d b ]] && echo b)" # five\n'
        )
        self.good(src, "# one", "# two", "# three", "# four", "# five")

    def test_plain_words(self):
        self.good("echo time -p [[ a # yes", "# yes")
        self.good("grep -e for -e [[ f; echo coproc function select do case # yes", "# yes")
        self.good("echo { [[ } case esac # yes", "# yes")
        self.good("ls >f [[ # yes", "# yes")
        self.good("$cmd [[ a # yes", "# yes")
        self.good("coproc cat # one\ntime -p ls # two\nfor v do echo; done # three", "# one", "# two", "# three")


class FuzzCase(Case):
    def test_fuzz(self):
        bits = ["[[ ", "]] ", "time ", "-p ", "coproc ", "function ", "for ", "do ", "then ", "{ ", "} ",
                "( ", ") ", "$(", "case ", "esac ", "in ", "x=", ">", "a", " ", "# ", "\n", "\\\n", '"', "'",
                "|", ";", "=~ "]
        self.fuzz("shell", bits, rounds=20000)


if __name__ == "__main__":
    unittest.main()
