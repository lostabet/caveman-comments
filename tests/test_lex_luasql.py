# SPDX-License-Identifier: MIT
# `Lua` and `SQL` notes: find the real ones, and say no when not sure
import time
import unittest

from tests import lexkit
from cave import words
from cave.lex import comments, luasql


class LuaCase(lexkit.LexCase):
    def lua(self, src, *want):
        self.check("lua", src, list(want))

    def no(self, src):
        self.refuse("lua", src)

    def test_line(self):
        self.lua("x = 1 -- one\n-- two\ny = 2", "-- one", "-- two")
        self.lua("x = a - -b\ny = x--z", "--z")
        self.lua("--", "--")
        self.lua("")

    def test_long_comment(self):
        self.lua("--[[ a\nb ]] x = 1", "--[[ a\nb ]]")
        self.lua("--[==[ ]] ]=] ]==] x = 1 -- y", "--[==[ ]] ]=] ]==]", "-- y")
        self.lua("--[=[ a ]==]=] x()", "--[=[ a ]==]=]")
        self.lua("--[[]]", "--[[]]")

    def test_near_long_is_a_line(self):
        self.lua("--[ a\nx()", "--[ a")
        self.lua("--[== a\nx()", "--[== a")
        self.lua("-- [[ a\nx()", "-- [[ a")
        self.lua("---[[ a\nx()\n--]]", "---[[ a", "--]]")

    def test_body(self):
        src = "--[=[ in ]=] -- out"
        self.assertEqual([c.body(src) for c in comments(src, "lua")], [" in ", " out"])
        self.assertEqual([c.kind for c in comments(src, "lua")], ["block", "line"])

    def test_strings(self):
        self.lua("x = '-- no' .. \"--[[ no\"")
        self.lua("x = [[ -- no ]] -- yes", "-- yes")
        self.lua("x = [==[ ]] -- no ]=] ]==] -- yes", "-- yes")
        self.lua("x = f[[--no]]")
        self.lua("x = a[b[1]] -- yes", "-- yes")
        self.lua("x = a[ [[--no]] ]")

    def test_back_slash_in_strings(self):
        self.lua("x = 'a\\' -- no' -- yes", "-- yes")
        self.lua("x = 'a\\\\' -- yes", "-- yes")
        self.lua("x = 'a\\\n-- no' -- yes", "-- yes")
        self.lua("x = 'a\\\r\n-- no'")
        self.lua("x = 'a\\z  \n\n  -- no' -- yes", "-- yes")

    def test_line_ends(self):
        self.lua("-- a\r\n-- b\r-- c", "-- a", "-- b", "-- c")

    def test_first_line(self):
        self.lua("#!/usr/bin/lua -- no\nx() -- yes", "-- yes")
        self.lua("\ufeff#!lua\n-- yes", "-- yes")
        self.lua("x = #t -- yes", "-- yes")

    def test_floor_split(self):
        self.lua("x = a // 2 -- yes\ny = a / 2", "-- yes")
        self.lua("x = a // 2\n--[[ yes ]]", "--[[ yes ]]")

    def test_no(self):
        for src in (
            "x = 'a", "x = \"a\nb\"", "x = 'a\\z", "--[[ a", "x = [==[ a ]=]", "x = [= 1",
            "/* a -- b */ x = 1", "// a --[[\nx()\n]]", "x = 1 // [[ a ]]", "x = `a`",
            "if a != b then end", "x = $y", "local x: number? = 1", "@native", "a\\b", "x\0",
        ):
            with self.subTest(src=src):
                self.no(src)

    def test_fuzz(self):
        self.fuzz("lua", ["-", "-", "[", "]", "=", "'", '"', "\\", "z", " ", "\n", "\r", "/", "a", "#"])

    def test_bad_string_is_fast(self):
        start = time.monotonic()
        self.no("x = '" + "\\z    " * 20000)
        self.assertLess(time.monotonic() - start, 5)


class SqlCase(lexkit.LexCase):
    def sql(self, src, *want):
        self.check("sql", src, list(want))

    def no(self, *all_src):
        for src in all_src:
            with self.subTest(src=src):
                self.refuse("sql", src)

    def test_plain(self):
        self.sql("SELECT 1; -- one\n/* two\nlines */ SELECT 2 - 1;", "-- one", "/* two\nlines */")
        self.sql("/**/ x /***/", "/**/", "/***/")
        self.sql("select 1 --\n, 2", "--")
        self.sql("")

    def test_body(self):
        src = "/* in */ -- out"
        self.assertEqual([c.body(src) for c in comments(src, "sql")], [" in ", " out"])
        self.assertEqual([c.kind for c in comments(src, "sql")], ["block", "line"])

    def test_strings_and_names(self):
        self.sql("select '-- no', \"/* no\", `# no` -- yes", "-- yes")
        self.sql("select 'it''s -- no', \"a\"\"-- no\", '' -- yes", "-- yes")
        self.sql("select 'a\n-- no\nb'")
        self.sql("select N'a', X'0F', U&'\\0041' -- yes", "-- yes")
        self.sql("select 'C:\\temp', 'a\\\\' -- yes", "-- yes")
        self.sql("select '''' -- yes", "-- yes")
        self.sql("select '''''' -- yes", "-- yes")
        self.sql("select '''a -- no'''")

    def test_back_slash_that_moves_the_end(self):
        self.no(
            "select 'a\\' -- x'", "select 'it\\'s'", "select E'a\\''", 'select "a\\" -- b"',
            "select `a\\` -- b", "select 'a\\\\\\' x'",
        )

    def test_three_marks(self):
        self.no("select '''a' -- b'''", 'select """a" /* b */ """', "select '''', ''''")

    def test_dollar(self):
        self.sql("select $$ -- no ' /* $$ -- yes", "-- yes")
        self.sql("create function f() as $body$\n-- no\n$$ x $$\n$body$; -- yes", "-- yes")
        self.sql("select $1, $2 -- yes", "-- yes")
        self.sql("select a$$b, c$ -- yes", "-- yes")
        self.sql("select $name -- yes", "-- yes")
        self.sql("select $1$$ -- no $$")
        self.no("select $$ a", "select $a$ x $b$", "select $a$ x $A$")

    def test_dash_with_no_space(self):
        self.sql("--head\n--------\nselect 1;--tail\n-- ok\n--more", "--head", "--------", "--tail", "-- ok", "--more")
        self.sql("/* a */ --b", "/* a */", "--b")
        self.sql("select 1 -- a", "-- a")
        self.no("select 1--1", "select a --note", "select (--1)", "select 1,\n--note\n2")

    def test_nest(self):
        self.no("/* a /* b */ c */", "/* a /*/ x", "/*/*/", "x */")

    def test_hash(self):
        self.no("select 1 # note", "# note", "select * from #tmp", "select a#b")

    def test_runs_as_code(self):
        self.sql("/*!40101 SET NAMES utf8 */; -- yes", "-- yes")
        self.sql("/*!40101 SET SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;")
        self.sql("/*M!100100 x */; select /*+ INDEX(t i) */ 1")
        self.no("/*!1 select '*/' */", "/*!1 -- */", "/*! /* */", "/*+ ' */")

    def test_box_marks(self):
        self.sql("select [a b], c[1], d[e[1]] -- yes", "-- yes")
        self.sql("select ARRAY['a', 'b'] -- yes", "-- yes")
        self.sql("select ARRAY[ARRAY['a'], ARRAY['b']]")
        self.sql("select a[b[1]]; -- yes", "-- yes")
        self.no("select [it's] -- a'", "select [a -- b]", "select [a /* b */]", "select ['a]b']", "select [a$$]$$")

    def test_curly_marks(self):
        self.sql("select {d '2020-01-01'}, {{ ref('a') }} -- yes", "-- yes")
        self.sql("select '{' -- yes", "-- yes")
        self.sql("{ a -- yes", "-- yes")
        self.no("{ don't }\nselect 'x -- y'", "{ -- }", "{ /* } */")

    def test_line_ends(self):
        self.sql("-- a\r\n-- b\n", "-- a", "-- b")
        self.no("-- a\rselect 1")

    def test_mark_set_by_tool(self):
        self.sql("DELIMITER //\ncreate procedure p() begin select 1; end //\n--x\nDELIMITER ;\n--y", "--x", "--y")
        self.sql("create table t (\n delimiter char(1) -- yes\n)", "-- yes")
        self.no("DELIMITER $$\nselect 1$$", "delimiter #\n", "delimiter\n", "select 1 // note")

    def test_tool_lines(self):
        self.sql("BEGIN NULL; END;\n/\n--done", "--done")
        self.sql("PROMPT hello\nselect 1; -- yes", "-- yes")
        self.sql("create table t (\n prompt text, -- yes\n rem int -- too\n)", "-- yes", "-- too")
        self.no(
            "PROMPT don't stop\nselect 'x -- y'", "REM it's\n", "SET ECHO ON\nPROMPT -- x\n",
            ".print it's\n", "\\echo hi\n", "select 1 \\g", "TTITLE Bob's list\n",
        )

    def test_other_forms(self):
        self.no("select q'[it's]' from d", "select NQ'{a}'", "COPY t (a) FROM stdin;\n-- data\n\\.\n")

    def test_no_end(self):
        self.no("select 'a", 'select "a', "select `a", "/* a", "/*/", "x\0")

    def test_bom(self):
        self.sql("\ufeff--a", "--a")

    def test_fuzz(self):
        marks = ["-", "-", "/", "*", "'", '"', "`", "\\", "$", "[", "]", " ", "\n", "\r", "a", "q", ";", "!"]
        self.fuzz("sql", marks)

    def test_big_files_are_fast(self):
        start = time.monotonic()
        self.assertEqual(comments("select a[b[1]];\n" * 20000, "sql"), [])
        self.assertEqual(len(comments("/* a */\n" * 20000, "sql")), 20000)
        self.assertLess(time.monotonic() - start, 10)


class OwnNotesCase(unittest.TestCase):
    def test_own_notes(self):
        for path in (luasql.__file__, __file__):
            with open(path, encoding="utf-8") as handle:
                src = handle.read()
            for found in comments(src, "python"):
                body = found.body(src)
                if "SPDX" in body or "noqa" in body:
                    continue
                with self.subTest(body=body):
                    self.assertEqual(words.check(body, "strict"), [])


if __name__ == "__main__":
    unittest.main()
