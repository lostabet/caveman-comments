# SPDX-License-Identifier: MIT
# notes in `JavaScript`, `TypeScript`, `CSS`: find the true ones, say no when in doubt
import random
import unittest

from tests import lexkit
from cave.lex import comments, language_for

BOTH = ("javascript", "typescript")


class ScriptCase(lexkit.LexCase):
    def both(self, src, want):
        for lang in BOTH:
            with self.subTest(lang=lang, src=src):
                self.check(lang, src, want)

    def neither(self, *sources):
        for src in sources:
            for lang in BOTH:
                with self.subTest(lang=lang, src=src):
                    self.refuse(lang, src)

    def test_plain(self):
        self.both("", [])
        self.both("a = 1 // one\n/* two */ b = 2", ["// one", "/* two */"])
        self.both("/** doc\n * more\n */\nfunction f() {}\n", ["/** doc\n * more\n */"])
        self.both("//\n/**/", ["//", "/**/"])
        self.both("a/*x*/+/*y*/b", ["/*x*/", "/*y*/"])

    def test_body(self):
        src = "x // hi\n/* yo */"
        self.assertEqual([c.body(src) for c in comments(src, "javascript")], [" hi", " yo "])
        self.assertEqual([c.kind for c in comments(src, "javascript")], ["line", "block"])

    def test_marks_in_strings(self):
        self.both("a = '// no' + \"/* no */\" // yes", ["// yes"])
        self.both("a = 'it\\'s // no'; b = \"\\\\\" // yes", ["// yes"])
        self.both("a = 'x \\\n// no' // yes", ["// yes"])
        self.both("a = 'x \\\r\n// no' // yes", ["// yes"])
        self.both("a = '\u2028// no' // yes", ["// yes"])

    def test_templates(self):
        self.both("a = `// no /* no */` // yes", ["// yes"])
        self.both("a = `\n// no\n` // yes", ["// yes"])
        self.both("a = `x ${ b /* yes */ } // no`", ["/* yes */"])
        self.both("a = `${ `in ${ '}' + `//no` } /*no*/` } //no` // yes", ["// yes"])
        self.both("a = `${ {k: {}} }//no` // yes", ["// yes"])
        self.both("a = `${a}${b}//no` // yes", ["// yes"])
        self.both("a = `\\` \\${ // no` // yes", ["// yes"])
        self.both("a = `$ {x} $// no` // yes", ["// yes"])
        self.both("a = `${ // yes\n b }`", ["// yes"])
        self.both("a = `${ /}/.source }` // yes", ["// yes"])
        self.both("a = tag`x` / 2 // yes", ["// yes"])

    def test_regex(self):
        for src in (
            "a = /\\/\\/ no/", "a = /[//]/g", "a = /[/*]/", "a = /\\/*/", "f(/'/, /\"/, /`/)",
            "a = [/[\\]//]/]", "a = x || /[/*]/", "a = x ? /[//]/ : /[/*]/", "return /[//]/",
            "typeof /[//]/", "case /[//]/.source:", "a = () => /[//]/", "!/[//]/.test(s)",
            "{ /[//]/.test(s) }", "x; /[//]/.test(s)", "if (a) /[//]/.test(s)",
            "while (f(a)) /[//]/.test(s)", "for (;;) /[//]/.test(s)", "else /[//]/.test(s)",
            "for await (a of b) /[//]/.test(s)", "a = 1 + /[//]/.source", "a = b / /[//]/.x",
            "a /= /[//]/.x", "a = /=[//]/", "export default /[//]/", "[...'a'.match(/[//]/)]",
            "a\n!/[//]/.test(s)", "a = `${/[/*]/}`", "a = x /* c */ = /[//]/",
        ):
            with self.subTest(src=src):
                found = ["/* c */"] if "/* c */" in src else []
                self.both(src + " // yes", found + ["// yes"])

    def test_division(self):
        for src in (
            "a = b / c", "a = 4 / 2", "a = .5 / 1. / 1e-3 / 0xFFn", "a = (b + c) / 2",
            "a = d[0] / 2", "a = f() / g()", "a = 'x' / 2", "a = `x` / 2", "a = /x/ / 2",
            "a = this / 2", "a = o.return / 2", "a = o?.case / 2", "a = o. /* c */ in / 2",
            "a = this.#x / 2", "a = i++ / 2", "a = i-- / 2", "a /= 2", "a = o.if(x) / 2",
            "a = Symbol.for(x) / 2", "a = \u00e9t\u00e9 / 2", "a = \\u0061 / 2",
            "a = $ / _", "a = 5..x / 2", "a = x /* c\n */ + y / 2",
        ):
            with self.subTest(src=src):
                found = ["/* c */"] if "/* c */" in src else []
                if "/* c\n */" in src:
                    found = ["/* c\n */"]
                self.both(src + " // yes /", found + ["// yes /"])

    def test_unsure_slash(self):
        self.neither(
            "{} /[//]/.test(s)",
            "function f() {}\n/re/.test(s)",
            "x = {} / 2",
            "yield /[//]/",
            "await /[//]/",
            "for (a of /[//]/.exec(s)) ;",
            "break\n/[//]/.test(s)",
            "a = b\n/[//]/.test(s)",
            "import x from 'y'\n/[/*]/.test(s)",
            "a = b /* c\n */ /[//]/.x",
            "break out\n/[//]/.test(s)",
            "@ /x/",
        )

    def test_typescript_only(self):
        self.check("typescript", "a = b! / 2 // yes", ["// yes"])
        self.check("typescript", "a = f()! / 2 // yes", ["// yes"])
        self.check("typescript", "if (!/[//]/.test(s)) {} // yes", ["// yes"])
        self.check("typescript", "let a!: T // yes", ["// yes"])
        self.check("typescript", "const x = <any>y // yes", ["// yes"])
        self.check("typescript", "const f = <T,>(x: T): T => x // yes", ["// yes"])
        self.check("typescript", "let m: Map<string, Set<number>> = new Map() // yes", ["// yes"])
        self.check("typescript", "type A = `a-${string}` // yes", ["// yes"])
        self.refuse("typescript", "a = x as Id<number> / 2")
        self.refuse("typescript", "a = <any>/[//]/")

    def test_jsx_refused(self):
        for src in (
            "a = <div>// no</div>",
            "return <p>/* no */</p>",
            "return (\n  <a href='x'>http://x</a>\n)",
            "f(<br />)",
            "x = <>// no</>",
            "x = y && <b>//</b>",
            "x = y ? <b>//</b> : null",
            "() => <b>//</b>",
            "if (a) <b>//</b>",
            "export default <b>//</b>",
            "yield <b>//</b>",
            "await <b>//</b>",
            "import a from 'a'\n<b>//</b>",
            "function f() {}\n<b>//</b>",
            "x = `${<b>//</b>}`",
            "x = [<b>//</b>]",
            "x = {k: <b>//</b>}",
        ):
            with self.subTest(src=src):
                self.refuse("javascript", src)
        self.refuse("typescript", "a = <div>x</div>")
        self.check("javascript", "a = b < c // yes", ["// yes"])
        self.check("javascript", "for (i = 0; i<n; i++) {} // yes", ["// yes"])
        self.check("javascript", "a = b << 2 <= c // yes", ["// yes"])

    def test_jsx_files_have_no_lexer(self):
        self.assertIsNone(language_for("a.jsx"))
        self.assertIsNone(language_for("a.tsx"))

    def test_html_like(self):
        self.neither("<!-- a\n", "x = 1 <!-- a", "--> a", "x\n  --> a", "/* c */ --> a")
        self.both("while (x --> 0) {} // yes", ["// yes"])
        self.both("a = '<!-- -->' // <!-- yes", ["// <!-- yes"])

    def test_hashbang(self):
        self.both("#!/usr/bin/env node\n// yes", ["// yes"])
        self.both("#!/usr/bin/env node // no /* no\n", [])
        self.both("\ufeff#!/usr/bin/env node\r\n// yes", ["// yes"])
        self.both("#!x", [])
        self.both("#!x\n/[//]/.test(s) // yes", ["// yes"])
        self.neither("\n#!x", " #!x", "a\n#!x")

    def test_line_ends(self):
        self.both("a // one\r\nb /* two\r\n three */\r\n// four\r\n",
                  ["// one", "/* two\r\n three */", "// four"])
        for end in ("\r", "\u2028", "\u2029"):
            self.both(f"// one{end}x = '//no' // two", ["// one", "// two"])

    def test_unterminated(self):
        self.neither(
            "/* a", "/*/", "'a", '"a', "'a\nb'", '"a\rb"', "'a\\", "`a", "`a ${b}", "`${",
            "`${ a `", "a = /b", "a = /b\n/", "a = /[/", "a = /\\", "f(", "[", "{", ")", "]",
            "}", "(]", "`${)}`",
        )

    def test_odd_input(self):
        self.neither("a = \\x", "#", "a = 3in b", "a = 1x", "a \x00", "a = \u00a7")
        self.both("\ufeff// yes", ["// yes"])
        self.both("a\u00a0=\u30001 // yes", ["// yes"])

    def test_big_file(self):
        src = "a = '" + "x\\n" * 100000 + "' + `" + "$y" * 100000 + "` + /" + "[a]b" * 50000
        self.both(src + "/ // yes", ["// yes"])

    def test_fuzz(self):
        alphabet = [
            "/", "/", "*", "'", '"', "`", "$", "{", "}", "(", ")", "[", "]", "\\", "\n", "\r",
            " ", "a", "1", ".", "<", ">", "!", "+", "-", "=", ";", "#", "if", "return", "\u2028",
        ]
        for lang in BOTH:
            self.fuzz(lang, alphabet, rounds=20000)

    def test_fuzz_hidden_marks(self):
        # marks that sit in text must not show up, mix the parts as you like
        parts = [
            "a = '//x';\n", 'b = "/*x";\n', "c = `//x ${d} /*`;\n", "e = /[//*]x/g;\n",
            "f = g / h / i;\n", "if (j) /\\/*x/.test(k);\n", "l = `${`${'}`'}`}`;\n",
        ]
        rng = random.Random(7)
        for _ in range(500):
            code, want = "", []
            for n in range(rng.randrange(1, 8)):
                code += rng.choice(parts)
                if rng.random() < 0.4:
                    note = rng.choice(["// n%d '`/*", "/* n%d '`// */"]) % n
                    code += note + "\n"
                    want.append(note)
            self.both(code, want)


class CssCase(lexkit.LexCase):
    def test_plain(self):
        self.check("css", "", [])
        self.check("css", "/* a */\nb { c: d /* e */ }", ["/* a */", "/* e */"])
        self.check("css", "a{}\r\n/* b\r\n c */\r\n", ["/* b\r\n c */"])
        self.check("css", "a / b // no\n", [])
        self.check("css", "// no /* yes */", ["/* yes */"])

    def test_marks_in_strings(self):
        self.check("css", "a::after { content: '/* no */' } /* yes */", ["/* yes */"])
        self.check("css", 'a[b="\\"/*"] {} /* yes */', ["/* yes */"])
        self.check("css", "a { b: 'x\\\n/*' } /* yes */", ["/* yes */"])
        self.check("css", "a { b: 'x\\\r\n/*' } /* yes */", ["/* yes */"])

    def test_escapes(self):
        self.check("css", ".a\\/* {} .b\\' {} /* yes */", ["/* yes */"])
        self.check("css", ".a\\2F * {} /* yes */", ["/* yes */"])

    def test_url(self):
        self.check("css", "a { b: url(//x.test/*no*/) } /* yes */", ["/* yes */"])
        self.check("css", "a { b: URL(  /*no  ) } /* yes */", ["/* yes */"])
        self.check("css", "a { b: u\\72l(/*no) } /* yes */", ["/* yes */"])
        self.check("css", "a { b: \\75 rl(/*no) } /* yes */", ["/* yes */"])
        self.check("css", "a { b: url( '/*no' /* yes */ ) }", ["/* yes */"])
        self.check("css", "a { b: myurl( /* yes */ ) }", ["/* yes */"])
        self.check("css", "a { b: url(x\\)/*no) }", [])
        self.check("css", "﻿url(/*no) /* yes */", ["/* yes */"])

    def test_refused(self):
        for src in (
            "/* a", "/*/", "'a", '"a\nb"', "'a\fb'", "a \\\n", "a \\", "url(a b)", "url(a",
            "url(a /* b */)", "url(a'b)", "url(a(b)", "@-moz-document url-prefix(/*x*/) {}",
            "domain(a b)", "a\x00",
        ):
            with self.subTest(src=src):
                self.refuse("css", src)

    def test_fuzz(self):
        alphabet = ["/", "/", "*", "'", '"', "\\", "(", ")", "\n", "\r", " ", "a", "7", "url(", "\f"]
        self.fuzz("css", alphabet, rounds=20000)


if __name__ == "__main__":
    unittest.main()
