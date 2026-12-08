# SPDX-License-Identifier: MIT
import os
import unittest

from tests.lexkit import LexCase, LexError, comments

from cave import words


class FindCase(LexCase):
    def test_plain(self):
        src = "<!DOCTYPE html>\n<p>a</p><!-- one --><br>\n<!--two\nlines-->\n"
        self.check("html", src, ["<!-- one -->", "<!--two\nlines-->"])

    def test_body(self):
        src = "x <!-- a b --> y"
        (note,) = comments(src, "html")
        self.assertEqual((note.body(src), note.kind), (" a b ", "block"))

    def test_edges(self):
        self.check("html", "<!---->", ["<!---->"])
        self.check("html", "<!----->", ["<!----->"])
        self.check("html", "<!-- a -- b --->", ["<!-- a -- b --->"])
        self.check("html", "<!----- a ----->", ["<!----- a ----->"])
        self.check("html", "﻿<!-- a -->\r\n<!-- b\r\nc -->\r\n", ["<!-- a -->", "<!-- b\r\nc -->"])
        self.check("html", "", [])
        self.check("html", "a < b <3 <<!-- n --> </", ["<!-- n -->"])

    def test_marks_in_tags(self):
        src = '<a title="<!-- no -->" data-x=\'-->\' href=a?b=1 hidden><!-- yes --></a>'
        self.check("html", src, ["<!-- yes -->"])
        self.check("html", '<a\n  title = "x\n<!-- no -->"\n/></a >', [])
        self.check("html", "<br / ><p a/b></p x=\"<!--\">", [])

    def test_template_tag(self):
        src = "<template><!-- a --></template><table><!-- b --></table><select><!-- c --></select>"
        self.check("html", src, ["<!-- a -->", "<!-- b -->", "<!-- c -->"])

    def test_build_tool_pairs(self):
        self.check("html", "<p>{{ a }} {% if b %} {# c #}</p><!-- d -->", ["<!-- d -->"])
        self.check("html", '<p title="{{">x</p><!-- d -->', ["<!-- d -->"])


class RawTextCase(LexCase):
    def test_raw_tags(self):
        for name in ("script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes"):
            with self.subTest(name=name):
                src = f"<{name}><!-- no --><b></{name}x></{name}><!-- yes -->"
                self.check("html", src, ["<!-- yes -->"])
                up = name.upper()
                self.check("html", f"<{up} a='>'><!-- no --></{name} ><!-- yes -->", ["<!-- yes -->"])
                self.refuse("html", f"<{name}><!-- no -->")
                self.refuse("html", f"<{name}/><!-- no -->")

    def test_look_alike_names(self):
        self.check("html", "<scripts><!-- a --></scripts><title-x><!-- b -->", ["<!-- a -->", "<!-- b -->"])
        # a long s is not an s
        self.check("html", "<ſcript><style></ſtyle></style><!-- a -->", ["<!-- a -->"])

    def test_plaintext(self):
        self.check("html", "<!-- a --><plaintext><!-- no --></plaintext><!-- no", ["<!-- a -->"])

    def test_script_states(self):
        self.check("html", "<script><!--</script><!-- yes -->", ["<!-- yes -->"])
        self.check("html", "<script><!--><script></script><!-- yes -->", ["<!-- yes -->"])
        src = "<script><!-- w('<script></script>') <!-- no --></script><!-- yes -->"
        self.check("html", src, ["<!-- yes -->"])
        src = "<script><!--<script></script>x</script><!-- yes -->"
        self.check("html", src, ["<!-- yes -->"])
        src = "<script><!--<script>--></script><!-- yes -->"
        self.check("html", src, ["<!-- yes -->"])
        # the first end tag here does not end it
        self.refuse("html", "<script><!--<script></script><!-- no -->")

    def test_noscript(self):
        src = '<noscript><iframe src="x"></iframe><img src=y></noscript><!-- yes -->'
        self.check("html", src, ["<!-- yes -->"])
        self.check("html", "<noscript><style>p{}</style> a < b </ </noscript>", [])
        for bad in (
            "<noscript><!-- x --></noscript>",
            "<noscript><?php x ?></noscript>",
            '<noscript><a title="</noscript>"></a>',
            "<noscript><style></noscript></style>",
            "<noscript><noscript></noscript>",
            "<noscript><plaintext></noscript>",
            "<noscript><p </noscript>",
            "<noscript>",
        ):
            with self.subTest(src=bad):
                self.refuse("html", bad)

    def test_select(self):
        self.check("html", "<select><script><!-- no --></script></select>", [])
        self.check("html", "<select><style>p{}</style></select><style><!-- no --></style>", [])
        self.refuse("html", "<select><style><!-- x --></style></select>")
        self.refuse("html", "<select><svg></svg></select>")


class SvgCase(LexCase):
    def test_plain(self):
        src = '<svg><!-- a --><title>x</title><path d="M0"/><style>p{}</style></svg><style><!-- no --></style>'
        self.check("html", src, ["<!-- a -->"])
        self.check("html", "<math><mi>x</mi><!-- a --></math>", ["<!-- a -->"])
        self.check("html", "<svg/><style><!-- no --></style>", [])
        self.check("html", "<svg><g><g></svg><style><!-- no --></style>", [])
        self.check("html", "<svg><script/><svg></svg><!-- a --></svg>", ["<!-- a -->"])

    def test_deep_nest(self):
        self.check("html", "<svg>" + "<g>" * 150 + "</svg>", [])
        self.refuse("html", "<svg>" + "<g>" * 100000)

    def test_cdata(self):
        self.check("html", "<svg><![CDATA[ <!-- no --> > ]]><!-- a --></svg>", ["<!-- a -->"])
        self.refuse("html", "<![CDATA[ <!-- no --> ]]>")
        self.refuse("html", "<p><![CDATA[x]]></p>")
        self.refuse("html", "<svg></svg><![CDATA[x]]>")
        self.refuse("html", "<svg><![CDATA[x")
        self.refuse("html", "<svg><p><![CDATA[x]]>")

    def test_raw_names_with_markup(self):
        for name in ("style", "script", "title", "textarea"):
            with self.subTest(name=name):
                self.refuse("html", f"<svg><{name}><!-- x --></{name}></svg>")

    def test_lost_then_found(self):
        for src in (
            "<svg><foreignObject><div><!-- a --></div></foreignObject></svg>",
            "<svg><desc><b>x</b></desc></svg>",
            "<svg><g><p>x</p></svg>",
            "<math><mtext><i>x</i></mtext></math>",
            "<div><svg></div></svg>",
        ):
            with self.subTest(src=src):
                found = ["<!-- a -->"] if "<!-- a -->" in src else []
                self.check("html", src + "<style><!-- no --></style>", found)

    def test_lost_means_no_raw_guess(self):
        for src in (
            "<svg><p><style><!-- x --></style>",
            "<div><svg></div><style><!-- x --></style>",
            "<svg><p><script/><!-- x --></script>",
            "<svg><p><plaintext></plaintext><!-- x -->",
            "<svg><foreignObject><div></svg><style><!-- x --></style>",
            "<svg><foreignObject><svg></svg><style><!-- x --></style>",
        ):
            with self.subTest(src=src):
                self.refuse("html", src)


class NoCase(LexCase):
    def test_bad_notes(self):
        for src in (
            "<!-- a",
            "<!-->",
            "<!--->",
            "<!--> a -->",
            "<!-- a --!> b -->",
            "<!-- a <!-- b --> -->",
        ):
            with self.subTest(src=src):
                self.refuse("html", src)

    def test_old_ie(self):
        src = "<!--[if lt IE 9]><script src=x></script><![endif]--><!-- a -->"
        self.check("html", src, ["<!-- a -->"])
        for bad in (
            "<!--[if !IE]><!--> x <!--<![endif]-->",
            "<!--[if !IE]>--> x <!--<![endif]-->",
            "<![if !IE]> x <![endif]>",
            "<!--<![endif]-->",
            "<!-- [if IE]> x <![endif] -->",
            "<!--[if IE]> x -->",
            "<!--[if IE]> <![if x]> <![endif]-->",
            "<!--[endif]-->",
        ):
            with self.subTest(src=bad):
                self.refuse("html", bad)

    def test_bad_marks(self):
        for src in (
            "<!x <!-- a -->",
            "<!>",
            "</ a>",
            "</>",
            "<!DOCTYPE html",
            "<!DOCTYPE x [ <!-- a --> ]>",
            "<?php echo '<!-- a -->'; ?>",
            "<p><?xml version='1.0'?>",
            "<% x = '<!-- a -->' %>",
            "{{ '<!-- a -->' }}",
            "{% set x = '<b><!-- a -->' %}",
            "{{!-- <!-- a --> --}}",
            "<frameset>",
        ):
            with self.subTest(src=src):
                self.refuse("html", src)

    def test_bad_tags(self):
        for src in (
            "<p",
            "<p a='x",
            "<p a=",
            "<p a=>",
            "<p <!-- a -->",
            "<p<!-- a -->",
            '<p a="x "y"">',
            '<p "a">',
            "<p a=x'y>",
            "<p =a>",
            "</p <!-- a -->",
        ):
            with self.subTest(src=src):
                self.refuse("html", src)

    def test_xml_line(self):
        self.check("html", '<?xml version="1.0"?>\n<!-- a -->', ["<!-- a -->"])
        self.check("html", '﻿<?xml version="1.0"?>', [])
        self.refuse("html", '<?xml a=">"?>')

    def test_odd_bytes(self):
        self.refuse("html", "<!-- a\0 -->")
        self.refuse("html", "<!-- a\rb -->")

    def test_line_in_error(self):
        with self.assertRaisesRegex(LexError, "line 3"):
            comments("a\nb\n<!-- c", "html")


class WideCase(LexCase):
    def test_fuzz(self):
        bits = ["<", ">", "!", "-", "-", "/", "=", '"', "'", " ", "\n", "?", "%", "{", "}", "[", "]", "a",
                "<!--", "-->", "<svg>", "</svg>", "<p>", "<style>", "</style>", "<script>", "</script>",
                "<desc>", "<noscript>", "</noscript>", "<select>", "<![CDATA[", "]]>"]
        self.fuzz("html", bits, rounds=20000)

    def test_big_file(self):
        src = "<div a=b><!-- x --><svg><title>t</title></svg></div>\n" * 15000
        self.assertEqual(len(comments(src, "html")), 15000)

    def test_own_notes(self):
        here = os.path.dirname(__file__)
        lexer = os.path.join(here, "..", "skill", "caveman-comments", "scripts", "cave", "lex", "html.py")
        for path in (lexer, __file__):
            with open(path, encoding="utf-8") as handle:
                src = handle.read()
            for note in comments(src, "python"):
                body = note.body(src)
                if body.startswith((" SPDX", " noqa")):
                    continue
                self.assertEqual(words.check(body, "strict"), [], body)


if __name__ == "__main__":
    unittest.main()
