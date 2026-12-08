# SPDX-License-Identifier: MIT
# notes that make a tool act must stay as they are
import unittest

from tests import lexkit
from cave import edit, protect, words
from cave.lex import comments
from cave.model import Refused


class Case(lexkit.LexCase):
    def whys(self, lang, src):
        found = comments(src, lang)
        self.sound(src, found)
        return [protect.reason(c, found, src, lang) for c in found]

    def kept(self, lang, *notes):
        # blank lines first, so top of file rules stay out
        for note in notes:
            with self.subTest(lang=lang, note=note):
                got = self.whys(lang, "\n\n\n" + note + "\n")
                self.assertTrue(got)
                self.assertNotIn(None, got)

    def free(self, lang, *notes):
        for note in notes:
            with self.subTest(lang=lang, note=note):
                self.assertEqual(self.whys(lang, "\n\n\n" + note + "\n"), [None])


class NotebookCase(Case):
    MARKS = (
        "Databricks notebook source",
        "COMMAND ----------",
        "MAGIC",
        "MAGIC %md",
        "MAGIC ## the load step",
        "MAGIC we read the rows here",
        "DBTITLE 1,Load the rows",
        "Fabric notebook source",
        "Synapse notebook source",
        "CELL ********************",
        "PARAMETERS CELL ********************",
        "MARKDOWN ********************",
        "METADATA ********************",
        "META",
    )

    def test_python(self):
        self.kept("python", *("# " + mark for mark in self.MARKS))

    def test_sql(self):
        self.kept("sql", *("-- " + mark for mark in self.MARKS))

    def test_whole_file(self):
        src = "# Databricks notebook source\nx = 1\n\n# COMMAND ----------\n\n# MAGIC %md\n# MAGIC the end\n"
        self.assertNotIn(None, self.whys("python", src))

    def test_pair_head(self):
        src = "# ---\n# jupyter:\n#   jupytext:\n#     text_representation:\n#       extension: .py\n# ---\n\n# add them\n"
        got = self.whys("python", src)
        self.assertNotIn(None, got[:-1])
        self.assertIsNone(got[-1])

    def test_talk_is_free(self):
        for lang, mark in (("python", "# "), ("sql", "-- ")):
            self.free(
                lang,
                mark + "magic numbers live here",
                mark + "the next command takes a while",
                mark + "meta data for each row",
            )


class PowerShellCase(Case):
    def test_script_info(self):
        self.kept(
            "powershell",
            "<#PSScriptInfo\n\n.VERSION 1.0\n\n.GUID 0f0f0f0f-0000-0000-0000-000000000000\n\n#>",
            "<#PSScriptInfo .VERSION 1.0 .GUID abc #>",
            "<# psscriptinfo\n#>",
            "<#\n.VERSION 1.0\n#>",
        )

    def test_keys(self):
        for key in (
            "VERSION", "GUID", "AUTHOR", "COMPANYNAME", "COPYRIGHT", "TAGS", "LICENSEURI", "PROJECTURI",
            "ICONURI", "EXTERNALMODULEDEPENDENCIES", "REQUIREDSCRIPTS", "EXTERNALSCRIPTDEPENDENCIES",
            "RELEASENOTES", "PRIVATEDATA", "Synopsis", "description", "Example",
        ):
            self.kept("powershell", "<#\n." + key + "\n  the text\n#>")

    def test_help_in_line_notes_holds_the_run(self):
        self.assertNotIn(None, self.whys("powershell", "# .Synopsis\n# does a thing\n"))

    def test_signed_script_is_not_read(self):
        # a changed note would break the seal, so the whole file is left
        self.refuse("powershell", "# add them\n# SIG # Begin signature block\n# SIG # MIIFuQYJ\n")


class SprocketsCase(Case):
    def test_block(self):
        for lang in ("css", "javascript"):
            self.kept(
                lang,
                "/*\n *= require_tree .\n *= require_self\n */",
                "/*\n * the main sheet\n *\n *= require_tree .\n */",
                "/*\n  = require base\n*/",
                "/* the main sheet\n *= link_tree ../images\n */",
                "/*\n *= stub \"old\"\n */",
                "/*\r\n * the main sheet\r\n *= depend_on_asset logo\r\n */",
            )

    def test_line(self):
        self.kept("javascript", "//= require jquery", "// = require_tree ./lib", "//=include ../part.js")

    def test_talk_is_free(self):
        self.free("css", "/*\n * the main sheet\n * for all pages\n */")


class SqlStepCase(Case):
    def test_marks(self):
        self.kept(
            "sql",
            "-- !Ups", "-- !Downs", "--- !Ups", "-- Down Migration", "-- Up Migration", "-- up migration",
            "---- Down Migration ----", "-- -- Up Migration", "-- up", "-- down", "-- ==== UP ====",
            "---- create above / drop below ----", "-- depends: 0001.first", "-- requires: users",
            "-- transactional: false", "-- Deploy shop:users to pg", "-- Revert shop:users from pg",
            "/* !Ups */", "/* Up Migration */",
        )

    def test_talk_is_free(self):
        self.free("sql", "-- add up the cost of each row", "-- slow when the disk is full")


class BootHeadCase(Case):
    def test_each_line(self):
        self.kept(
            "shell",
            "# chkconfig: 345 80 20", "# description: runs the web app", "# processname: web",
            "# pidfile: /var/run/web.pid", "# config: /etc/web.conf",
        )

    def test_whole_run(self):
        src = (
            "#!/bin/sh\n#\n# web  starts the web app\n#\n# chkconfig: - 85 15\n"
            "# description: the web app serves\n#   all of the pages\n# processname: web\n"
            "# pidfile: /var/run/web.pid\n\n# load the helpers\n"
        )
        got = self.whys("shell", src)
        self.assertNotIn(None, got[:-1])
        self.assertIsNone(got[-1])

    def test_run_led_by_one_key(self):
        for key in ("chkconfig", "description", "processname", "pidfile"):
            with self.subTest(key=key):
                src = "\n\n\n# " + key + ": web\n# and some more words\n"
                self.assertNotIn(None, self.whys("shell", src))

    def test_python_boot_script(self):
        src = "\n\n\n# chkconfig: 345 80 20\n# and some more words\n"
        self.assertNotIn(None, self.whys("python", src))


class BundlerCase(Case):
    def test_marks(self):
        for lang in ("javascript", "typescript"):
            self.kept(
                lang,
                "/* turbopackIgnore: true */", "/* turbopackOptional: true */", "// turbopackIgnore: true",
                '/* turbopackChunkName: "a" */', "/* rspackIgnore: true */", "/* rolldownIgnore: true */",
                "/* @vite-ignore */", "/* vite-ignore */", "/* webpackOptional: true */",
            )


class BlogMarkCase(Case):
    def test_marks(self):
        self.kept(
            "html",
            "<!--more Read on-->", "<!--more Keep going...-->", "<!--more\nRead on-->", "<!--noteaser-->",
            "<!--break-->", "<!-- pagebreak -->",
        )

    def test_talk_is_free(self):
        self.free(
            "html",
            "<!-- more rows come next -->",
            "<!--most of the page-->",
            "<!-- the lines break here -->",
        )


class EditCase(unittest.TestCase):
    def test_marks_are_not_changed(self):
        for lang, src, body in (
            ("python", "# MAGIC %md\n", " show the text"),
            ("sql", "-- !Ups\n", " go up"),
            ("css", "/*\n *= require_self\n */\n", "\n * load the rest\n "),
            ("shell", "# pidfile: /run/a\n", " the id file"),
            ("javascript", "/* turbopackIgnore: true */\n", " skip this one "),
            ("html", "<!--more Read on-->\n", "see the rest"),
            ("powershell", "<#PSScriptInfo\n.GUID a\n#>\n", "the facts\n\n"),
        ):
            with self.subTest(lang=lang, src=src):
                with self.assertRaisesRegex(Refused, "comment 0 is protected"):
                    edit.apply(src.encode(), lang, {0: body})


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        with open(__file__, encoding="utf-8") as handle:
            src = handle.read()
        for found in comments(src, "python"):
            body = found.body(src)
            if "SPDX" not in body and "noqa" not in body:
                with self.subTest(body=body):
                    self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
