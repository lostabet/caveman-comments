# SPDX-License-Identifier: MIT
# notes in shell, `YAML`, `TOML`, `PowerShell`: find the true ones, say no when in doubt
import unittest

from tests import lexkit
from cave.lex import comments


class Case(lexkit.LexCase):
    lang = ""

    def good(self, src, *want):
        with self.subTest(src=src):
            self.check(self.lang, src, list(want))

    def bad(self, *sources):
        for src in sources:
            with self.subTest(src=src):
                self.refuse(self.lang, src)


class ShellCase(Case):
    lang = "shell"

    def test_plain(self):
        self.good("")
        self.good("# one\necho a # two\n", "# one", "# two")
        self.good("a;#x\nb&#y\nc|#z\n(#w\n)", "#x", "#y", "#z", "#w")
        self.good("echo a\t#x", "#x")
        self.good("echo hi # don't \"stop $( here", "# don't \"stop $( here")
        self.good("# a \\\necho b # c", "# a \\", "# c")

    def test_body(self):
        src = "x # hi\r\n#yo\r\n"
        found = comments(src, "shell")
        self.assertEqual([c.body(src) for c in found], [" hi", "yo"])
        self.assertEqual([c.kind for c in found], ["line", "line"])

    def test_hashbang(self):
        self.good("#!/bin/sh\n# yes\n", "# yes")
        self.good("\ufeff#!/bin/sh\n# yes", "# yes")
        self.good("\ufeff# yes", "# yes")
        self.good("a\n#!no shebang here", "#!no shebang here")

    def test_hash_in_word(self):
        self.good("echo a#b $# ${#x} ${#} ${x#y} ${x##*/} $((16#ff)) {#a} x=#y # yes", "# yes")
        self.good("echo $(a)#no `b`#no \"c\"#no 'd'#no \\ #no <(e)#no # yes", "# yes")
        self.good("echo a\\\n#no # yes", "# yes")
        self.good("echo a \\\n#yes", "#yes")
        self.good("echo \\#no \\\\ # yes", "# yes")
        self.good("echo a\f#no # yes", "# yes")

    def test_quotes(self):
        self.good("a='# no' b=\"# no\" c=$'\\' # no' d=$\"# no\" # yes", "# yes")
        self.good("a='\n# no\n' # yes", "# yes")
        self.good('a="\\" # no" # yes', "# yes")
        self.good('a="$(echo ")" \'#no\')# no" # yes', "# yes")
        self.good('a="${x:-"} # no"}" # yes', "# yes")
        self.good("a=${x:-'} # no'} # yes", "# yes")
        self.good('a="$ # no $" # yes', "# yes")
        self.good("a=`date` b=\"`echo ${#x} $#`\" # yes", "# yes")

    def test_substitution(self):
        self.good("a=$(b # yes )\n)", "# yes )")
        self.good('a="$(\n# yes\n)"', "# yes")
        self.good("a=$( (b); c ) # yes", "# yes")
        self.good("diff <(a) >(b # one\n) # two", "# one", "# two")
        self.good("(a)#yes", "#yes")
        self.good("f()#yes\n{ :; }", "#yes")
        self.good("f () { # yes\n:; }", "# yes")

    def test_arrays_and_math(self):
        self.good("a=(\n  x # one\n  y#no\n) # two", "# one", "# two")
        self.good("a+=(case esac) # yes", "# yes")
        self.good("(( x = 1 << 2 )) # yes", "# yes")
        self.good("for ((i=0;i<$#;i++)); do :; done # yes", "# yes")
        self.good("a=$(( (1 << 2) + ${#b} )) # yes", "# yes")
        self.good("if((x)); then :; fi # yes", "# yes")
        self.good("ls @(a|b) !(c) # yes", "# yes")

    def test_case(self):
        self.good("case $x in\n  a) # one\n    ;;\n  (b|c)#two\n  ;;\n  *) ;;\nesac # three",
                  "# one", "#two", "# three")
        self.good("a=$(case x in a) echo '#no';; esac) # yes", "# yes")
        self.good('a="$(case x in a) echo;; esac)#no" # yes', "# yes")
        self.good("f() { case $1 in x) ;; esac; } # yes", "# yes")
        self.good("function f { case $1 in x) ;; esac; } # yes", "# yes")
        self.good("echo case esac # yes", "# yes")
        self.good("if true; then case a in b) ;; esac; fi # yes", "# yes")

    def test_test_brackets(self):
        self.good("[[ $a == b && ( -n $c ) ]] # yes", "# yes")
        self.good("[[ ${#a} -gt 0 ]] && echo # yes", "# yes")
        self.good("[[ $v =~ ^v([0-9]+)(x#|a b)$ ]] # yes", "# yes")
        self.bad("[[ x =~ (#) ]]", "[[ x =~ ( #) ]]", "[[ x =~ a(#) ]]", "[[ x << y ]]")

    def test_heredoc(self):
        self.good("cat <<EOF # one\n# no\n$x '\"\nEOF\n# two", "# one", "# two")
        self.good("cat <<'EOF'\n# no \\\nEOF\n# yes", "# yes")
        self.good('cat << "E F"\n# no\nE F\n# yes', "# yes")
        self.good("cat <<\\EOF\n# no\nEOF\n# yes", "# yes")
        self.good("cat <<-EOF\n\t# no\n\tEOF\n# yes", "# yes")
        self.good("cat <<A <<B\n# no\nA\n# no\nB\n# yes", "# yes")
        self.good("cat <<EOF\n EOF\nEOF \n# no\nEOF\n# yes", "# yes")
        self.good("cat <<EOF \\\n| grep a # one\n# no\nEOF", "# one")
        self.good("a=$(cat <<EOF\n# no )\nEOF\n) # yes", "# yes")
        self.good("cat <<EOF\r\n# no\r\nEOF\r\n# yes\r\n", "# yes")
        self.good("cat <<EOF\na \\\nb\nEOF\n# yes", "# yes")
        self.good("cat <<<EOF # yes", "# yes")
        self.good("(cat <<EOF)\n# no\nEOF\n# yes", "# yes")

    def test_heredoc_refused(self):
        self.bad(
            "cat <<EOF\n# no", "cat <<EOF", "cat <<\n", "a[1<<2]=3", "a[x<<y]=1\ny\n",
            "cat <<EOF\n\\\nEOF\n", "cat <<EOF\na\\\nEOF\n", "a=$(cat <<EOF)\n# x\nEOF\n",
            "a=$(cat <<EOF\nEOF)\nEOF\n", "cat <<EOF \"a\nb\"\nEOF\n",
            "cat <<EOF $(a\n)\nEOF\n", "cat <<$x\n$x\n",
        )

    def test_refused(self):
        self.bad(
            "'", '"', "`", "$'", "${a", "$(a", "(a", "a)", "((1)", "$((1) )", "case a in b) ;;", "esac",
            "a=(1)#x", "ls @(a)#x", "@( #x\n)", ">#x", "echo `a #b`", "echo `cat <<E`", 'a="${x:-\'}"',
            "${ a; }", "$[1<<2]", "a \\", "a \\\r\nb", "x(y)", "a <\\\n<E\n", "a\rb", "a\0",
            "(( 1 ) # ))\n)", "$(" * 200,
        )

    def test_fuzz(self):
        self.fuzz("shell", "ab #\n\\'\"`$(){}[]<>;&|=-E!*", rounds=20000)
        self.fuzz("shell", ["case ", "esac ", "<<E\n", "E\n", "$(", ")", "# ", "\n", '"', "${", "}", "(("])


class YamlCase(Case):
    lang = "yaml"

    def test_plain(self):
        self.good("")
        self.good("# one\na: 1 # two\nb:\n  # three\n  - c # four\n", "# one", "# two", "# three", "# four")
        self.good("---\n# yes\na: 1\n...\n# too\n", "# yes", "# too")
        self.good("%YAML 1.2 # yes\n--- # too\na: 1", "# yes", "# too")
        self.good("a: 1\r\n# yes\r\n", "# yes")
        self.good("\ufeffa: 1 # yes", "# yes")

    def test_hash_with_no_space(self):
        self.good("a: b#no\nc#no: d # yes\ne: http://x/#no", "# yes")
        self.good("a:#no\n", )
        self.good("[a#no, b] # yes", "# yes")

    def test_long_gap(self):
        gap = " " * 200000
        self.good("a: b" + gap + "c # yes", "# yes")
        self.good("a: [b" + gap + "] # yes", "# yes")

    def test_quoted(self):
        self.good("a: '# no' # yes", "# yes")
        self.good('a: "\\" # no" # yes', "# yes")
        self.good("a: 'it''s # no' # yes", "# yes")
        self.good('a: "x\n  # no\n  y" # yes', "# yes")
        self.good('"a #no": 1 # yes', "# yes")
        self.good("a: it's # yes", "# yes")
        self.good('a: say "hi # yes', "# yes")
        self.good("a:\n  'b # no' # yes", "# yes")

    def test_bare_text_over_lines(self):
        self.good("a: b\n  'c # one\nd: 1 # two", "# one", "# two")
        self.good("a: b\n  |\n  [ c\nd: '#no'")
        self.good("a:\n  b\n  \"c\n\nd: 1 # yes", "# yes")
        self.good("- a\n  - b # yes\n- c", "# yes")
        self.bad("a: b # x\n  c", "a: b\n# x\n  c", "a: b\n  c: d")

    def test_block_scalars(self):
        self.good("a: |\n  # no\n  'x\n\n  # no\nb: 1 # yes", "# yes")
        self.good("a: > # one\n  # no\n# two", "# one", "# two")
        self.good("a: |-\n    # no\n  # one\n    # two\nb: 1", "# one", "# two")
        self.good("- |\n  # no\n- 2 # yes", "# yes")
        self.good("- a: |+\n    # no\n  b: 2 # yes", "# yes")
        self.good("a:\n- |\n  # no\n# yes", "# yes")
        self.good("a:\n  |\n  # no\n# yes", "# yes")
        self.good("a: &x !!str |\n  # no\nb: *x # yes", "# yes")
        self.good("a: |2\n    # no\n  # no\nb: 1 # yes", "# yes")
        self.good("a: |\nb: 1 # yes", "# yes")
        self.good("a: |\n# yes", "# yes")
        self.good("--- |\n# no\n...\n# yes", "# yes")
        self.good("a:\r\n  b: |\r\n    # no\r\n  c: 1 # yes\r\n", "# yes")

    def test_block_scalar_refused(self):
        self.bad(
            "a: |x\n", "a: |#x\n", "a: |\n    b\n  c\n", "a: |\n     \n  b\n", "|2\n  a\n",
            "a: |\n\t# x\n", "a: b |\n  c\nd: |\n e\n   f: 1\ng:\n|\n", "a:\n|\n",
        )
        self.good("a: b |\n  # yes", "# yes")

    def test_flow(self):
        self.good("a: [1, '#no', {b: \"#no\"}] # yes", "# yes")
        self.good("a: [\n  1, # one\n  2 # two\n] # three", "# one", "# two", "# three")
        self.good('{"a":"#no", b: http://x} # yes', "# yes")
        self.good("a: ${{ b }} # yes", "# yes")
        self.bad(
            "a: [b\n  'c']", "a: [b # x\n 'c']", "a: [", "a: ]", "a: [}", "a: [1] 2", "a: [1,#x\n]",
            "a: [|\n]", "{{ a }}: 1", "{% if a %}", "[a,\n---\n]",
        )

    def test_refused(self):
        self.bad(
            "a: '", 'a: "b', 'a: "b"#x', "a: 'b' c", "a: \"\n---\n\"", "a: @b", "a: `b`", "\ta: 1",
            "a: 1\n'b'\n", "a:\nb\n", '"a\nb": 1', "a: 1\u2028# x", "... a", "a: , b",
        )

    def test_fuzz(self):
        self.fuzz("yaml", "ab :#-?\n\n  '\"|>[]{},&*!\\%", rounds=20000)
        self.fuzz("yaml", ["a: ", "- ", "|\n", "  ", "\n", "# x", "'", '"', "[", "]", "---"], rounds=10000)


class TomlCase(Case):
    lang = "toml"

    def test_plain(self):
        self.good("# one\n[a.b] # two\nc = 1#three\n", "# one", "# two", "#three")
        self.good("d = 1979-05-27T07:32:00Z\ne = [ 1, # yes\n 2 ]", "# yes")
        self.good("a = { b = '#no' } # yes\r\n", "# yes")

    def test_strings(self):
        self.good('a = "# no \\" # no" # yes', "# yes")
        self.good("a = 'c:\\' # yes", "# yes")
        self.good('"#no".\'#no\' = 1 # yes', "# yes")
        self.good('a = "" # yes', "# yes")

    def test_long_strings(self):
        self.good('a = """\n# no\n""" # yes', "# yes")
        self.good("a = '''\n# no ' ''\n''' # yes", "# yes")
        self.good('a = """x "" \\""" # no""" # yes', "# yes")
        self.good('a = """x""""" # yes', "# yes")
        self.good("a = '''x'''' # yes", "# yes")
        self.good('a = """a \\\n  # no""" # yes', "# yes")

    def test_refused(self):
        self.bad(
            'a = "b', "a = 'b\n'", 'a = """b', "a = '''b''", 'a = """x""""""', "a = it's # x",
            "a = $b", 'a = "b""c"', "a = \\ # x",
        )

    def test_fuzz(self):
        self.fuzz("toml", "ab =#\n\\'\"[]{},.", rounds=20000)


class PowerShellCase(Case):
    lang = "powershell"

    def test_plain(self):
        self.good("# one\n$a = 1 # two\n{#three\n}", "# one", "# two", "#three")
        self.good("a;#x\nb|#y\n(#z\n1,#w\n2)", "#x", "#y", "#z", "#w")
        self.good("#Requires -Version 5\r\n", "#Requires -Version 5")

    def test_blocks(self):
        self.good("<# a\n # b\n#> $c <#d#> # e", "<# a\n # b\n#>", "<#d#>", "# e")
        self.good("<#\n.SYNOPSIS\n\"x\n#>\nparam()", "<#\n.SYNOPSIS\n\"x\n#>")
        self.good("<# a <# b #> # c", "<# a <# b #>", "# c")
        src = "<# hi #>"
        found = comments(src, "powershell")
        self.assertEqual([(c.body(src), c.kind) for c in found], [(" hi ", "block")])

    def test_hash_in_word(self):
        self.good("Get-Item a#b http://x/#no c`#no `#no # yes", "# yes")

    def test_strings(self):
        self.good("$a = '# no ''<# no' + \"# no `\" <# no \"\"\" # yes", "# yes")
        self.good('"a $(b "#no") # no" # yes', "# yes")
        self.good('"$( @{c = \')\'}.c ) # no" # yes', "# yes")
        self.good("\"${env:a} $b # no\" ${c d} # yes", "# yes")
        self.good("\"don't \u2019 # no\" '\u201c # no' # yes \u2019", "# yes \u2019")

    def test_here_strings(self):
        self.good('$a = @"\n# no "\n  "@\n<# no\n"@ # yes', "# yes")
        self.good("$a = @'\r\n# no $(\r\n'@\r\n# yes", "# yes")
        self.good('@"\n$(\n"x"\n) # no\n"@ # yes', "# yes")
        self.good('@"\n"@ # yes', "# yes")
        self.good("@'\nit\u2019s\n'@ # yes", "# yes")

    def test_marks(self):
        self.good("a `\n  -b # yes", "# yes")
        self.good("cmd --% a # no <# no\n# yes", "# yes")
        self.good("if ($a) { $b[0] } else { @(1) } # yes", "# yes")

    def test_refused(self):
        self.bad(
            "<# a", "'a", '"a', '@"a"@', '@"\na', "@'\na\n '@", "$(a", "a)", "{)", "$a#b", "(a)#b",
            "}#b", "'a'#b", "a=#b", "1#b", "-a#b", "a<#b#>", "\u201ca\u201d", "'a\u2019", '"a\u201d',
            "@'\n\u2019@\n'@", '"$(a #b\n)"', '"$(<#b#>)"', "a`\n#b", "a `", "cmd --% a | b",
            "${a", "a\n# SIG # Begin signature block\n# x\n", "(" + '"$(' * 100,
        )

    def test_fuzz(self):
        self.fuzz("powershell", "ab #<>\n`'\"@$(){}[];|-=%", rounds=20000)


if __name__ == "__main__":
    unittest.main()
