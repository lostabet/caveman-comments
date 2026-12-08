# SPDX-License-Identifier: MIT
# what the web page says must match what the code does
import contextlib
import html.parser
import io
import json
import os
import re
import shlex
import tempfile
import tokenize
import unittest
from unittest import mock

from tests import lexkit  # noqa: F401  puts `cave` on the path
import caveman
import install
from cave import config, words
from cave.lex import comments

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(TOP, "site")
VOID = {"br", "hr", "img", "input", "link", "meta"}


def read(*parts):
    with open(os.path.join(TOP, *parts), encoding="utf-8") as handle:
        return handle.read()


class Node:
    def __init__(self, tag, attrs, up):
        self.tag, self.attrs, self.up, self.kids = tag, attrs, up, []

    def walk(self):
        yield self
        for kid in self.kids:
            if isinstance(kid, Node):
                yield from kid.walk()

    def find(self, tag=None, mark=None):
        return [
            node for node in self.walk()
            if (tag is None or node.tag == tag) and (mark is None or mark in node.marks())
        ]

    def marks(self):
        return (self.attrs.get("class") or "").split()

    def text(self):
        return "".join(kid if isinstance(kid, str) else kid.text() for kid in self.kids)

    def said(self):
        # the words you see on the page, with code in back ticks
        parts = []
        for kid in self.kids:
            if isinstance(kid, str):
                parts.append(kid)
            elif kid.tag == "code":
                parts.append("`{}`".format(kid.text()))
            else:
                parts.append(kid.said())
        return "".join(parts)


class Tree(html.parser.HTMLParser):
    # strict: each tag you start must shut, in turn
    def __init__(self, text):
        super().__init__()
        self.root = self.here = Node("", {}, None)
        self.feed(text)
        self.close()
        if self.here is not self.root:
            raise AssertionError("left open: " + self.here.tag)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self.here)
        self.here.kids.append(node)
        if tag not in VOID:
            self.here = node

    def handle_endtag(self, tag):
        if tag != self.here.tag:
            raise AssertionError("line {}: </{}> shuts <{}>".format(self.getpos()[0], tag, self.here.tag))
        self.here = self.here.up

    def handle_data(self, data):
        self.here.kids.append(data)


def page():
    return Tree(read("site", "index.html")).root


def flat(text):
    return " ".join(text.split())


# the one far spot a link may point to
HOME_URL = "https://github.com/lostabet/caveman-comments"


class OffLineCase(unittest.TestCase):
    def test_just_these_files(self):
        self.assertEqual(sorted(os.listdir(SITE)), ["index.html", "style.css"])

    def test_no_far_loads(self):
        root = page()
        for node in root.walk():
            for key, value in node.attrs.items():
                with self.subTest(tag=node.tag, key=key):
                    self.assertFalse(key.startswith("on"))
                    if key in ("href", "src", "action", "srcset", "poster", "data"):
                        if value.startswith("#") or value == "data:,":
                            continue
                        # a link does not load till a click
                        if node.tag == "a" and (value == HOME_URL or value.startswith(HOME_URL + "/")):
                            continue
                        self.assertEqual((node.tag, value), ("link", "style.css"))
        for tag in ("script", "style", "iframe", "img", "object", "embed", "form", "base"):
            self.assertEqual(root.find(tag), [], tag)
        self.assertNotRegex(read("site", "style.css"), r"url\(|@import|https?:|//")
        self.assertNotRegex(read("site", "index.html").replace(HOME_URL, ""), r"https?://")

    def test_page_bars_the_rest(self):
        rule = [node.attrs["content"] for node in page().find("meta")
                if node.attrs.get("http-equiv") == "Content-Security-Policy"]
        self.assertEqual(len(rule), 1)
        self.assertIn("default-src 'none'", rule[0])
        self.assertNotIn("unsafe", rule[0])

    def test_no_private_text(self):
        for name in ("index.html", "style.css"):
            with self.subTest(file=name):
                self.assertNotRegex(read("site", name), r"/home/|/Users/|[\w.+-]+@[\w-]+\.[a-z]{2,}")


class VoiceCase(unittest.TestCase):
    def test_knob(self):
        root = page()
        boxes = root.find("fieldset", "switch")
        self.assertEqual(len(boxes), 1)
        self.assertEqual(len(boxes[0].find("legend")), 1)
        picks = boxes[0].find("input")
        self.assertEqual([node.attrs["id"] for node in picks], ["voice-plain", "voice-cave"])
        self.assertEqual({node.attrs["type"] for node in picks}, {"radio"})
        self.assertEqual(len({node.attrs["name"] for node in picks}), 1)
        self.assertEqual(["checked" in node.attrs for node in picks], [True, False])
        for node in picks:
            self.assertEqual(node.up.tag, "label")
        self.assertEqual([flat(node.up.text()) for node in picks], ["Plain English", "Caveman"])

    def test_swap_rules(self):
        style = read("site", "style.css")
        self.assertIn("body:has(#voice-plain:checked) .cave { display: none; }", style)
        self.assertIn("body:has(#voice-cave:checked) .plain { display: none; }", style)
        # no more rules may hide the words, so with no swap both show
        self.assertEqual(len(re.findall(r"\.(?:plain|cave)\b[^{}]*\{", style)), 2)
        self.assertIn("@supports not selector(:has(*))", style)

    def test_each_has_a_pair(self):
        count = 0
        for node in page().walk():
            kids = [kid for kid in node.kids if isinstance(kid, Node)]
            voices = [[mark for mark in kid.marks() if mark in ("plain", "cave")] for kid in kids]
            for at, voice in enumerate(voices):
                with self.subTest(text=flat(kids[at].text())[:60]):
                    if voice == ["plain"]:
                        self.assertEqual(voices[at + 1:at + 2], [["cave"]])
                        count += 1
                    elif voice == ["cave"]:
                        self.assertEqual(voices[at - 1] if at else [], ["plain"])
        self.assertGreater(count, 30)

    def test_cave_side_is_short(self):
        for node in page().find(mark="cave"):
            with self.subTest(text=flat(node.said())):
                self.assertEqual(words.check(flat(node.said()), "strict"), [])

    def test_tag_line(self):
        said = [flat(node.text()) for node in page().find("p", "tag")]
        self.assertEqual(said, ["Big words bad. Short words good. Code stays the same."])
        self.assertIn(said[0], read("README.md"))


class AccessCase(unittest.TestCase):
    def test_bones(self):
        root = page()
        self.assertTrue(read("site", "index.html").startswith("<!-- SPDX-License-Identifier: MIT -->\n<!doctype html>"))
        self.assertEqual(root.find("html")[0].attrs["lang"], "en")
        for tag in ("title", "h1", "main", "header", "footer"):
            self.assertEqual(len(root.find(tag)), 1, tag)
        self.assertEqual(root.find(mark="skip")[0].attrs["href"], "#" + root.find("main")[0].attrs["id"])
        for node in root.find("nav"):
            self.assertTrue(node.attrs["aria-label"])

    def test_marks_and_jumps(self):
        root = page()
        ids = [node.attrs["id"] for node in root.walk() if "id" in node.attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for node in root.walk():
            if node.attrs.get("href", "").startswith("#"):
                self.assertIn(node.attrs["href"][1:], ids)
            if "aria-labelledby" in node.attrs:
                self.assertIn(node.attrs["aria-labelledby"], ids)

    def test_head_steps(self):
        last = 0
        for node in page().walk():
            if re.fullmatch(r"h[1-6]", node.tag):
                step = int(node.tag[1])
                self.assertLessEqual(step, last + 1, node.text())
                last = step

    def test_keys_can_scroll(self):
        root = page()
        for node in root.find("pre") + root.find(mark="scroll"):
            self.assertEqual(node.attrs.get("tabindex"), "0")
        for node in root.find("table"):
            self.assertTrue(node.find("caption"))
        for node in root.find("th"):
            self.assertIn(node.attrs.get("scope"), ("col", "row"))

    def test_ink_stands_out(self):
        def light(code):
            parts = [int(code[at:at + 2], 16) / 255 for at in (1, 3, 5)]
            red, green, blue = (p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts)
            return 0.2126 * red + 0.7152 * green + 0.0722 * blue

        def gap(one, two):
            high, low = sorted((light(one), light(two)), reverse=True)
            return (high + 0.05) / (low + 0.05)

        sets = [dict(re.findall(r"--(\w+): (#[0-9a-f]{6});", body))
                for body in re.findall(r":root \{(.*?)\}", read("site", "style.css"), re.S)]
        self.assertEqual(len(sets), 2)
        for hues in sets:
            for back in ("page", "box"):
                for front in ("ink", "soft", "link"):
                    with self.subTest(front=front, back=back, hue=hues[back]):
                        self.assertGreaterEqual(gap(hues[front], hues[back]), 4.5)
                with self.subTest(front="line", back=back, hue=hues[back]):
                    self.assertGreaterEqual(gap(hues["line"], hues[back]), 3)


class TrueCase(unittest.TestCase):
    def test_must_say(self):
        text = flat(page().text())
        for part in (
            "not a standalone app", "without warranty", "Use version control",
            "Other adapters have not been run inside a live agent", "English only", "not affiliated with",
        ):
            self.assertIn(part, text)

    def test_plain_lines_from_the_front_doc(self):
        said = [flat(node.said()) for node in page().find("p", "plain")]
        front = flat(read("README.md").replace("**", ""))
        for start in ("An agent skill", "It is not a standalone", "The voice is", "The agent is told to put",
                      "Licence text", "The installer and scripts", "The checker counts"):
            line = next(text for text in said if text.startswith(start))
            with self.subTest(text=start):
                if start == "The voice is":
                    line = line.split(". English only")[0]
                if start == "An agent skill":
                    self.assertIn(line, front)
                else:
                    self.assertIn(line.split(". ")[0], front)

    def test_variant_grid(self):
        def grid(name_cells):
            return [[flat(cell) for cell in row] for row in name_cells]

        shown = grid([[cell.said() for cell in row.kids if isinstance(cell, Node)]
                      for row in page().find("tbody")[0].find("tr")])
        lines = read("README.md").split("| Variant | Words | Old comments |\n", 1)[1].split("\n\n", 1)[0]
        front = grid([line.strip("|").split("|") for line in lines.splitlines()[1:]])
        self.assertEqual(shown, front)
        self.assertEqual(sorted(row[0].split()[0].strip("`") for row in shown), sorted(install.VARIANTS))

    def test_agents(self):
        found = page().find("article", "agent")
        self.assertEqual(sorted(node.attrs["data-agent"] for node in found), sorted(install.AGENTS))
        text = page().text()
        for alias, name in install.ALIASES.items():
            node = next(node for node in found if node.attrs["data-agent"] == name)
            self.assertIn("--agent " + alias, node.text())
        self.assertIn("Python 3.9", text)


class RunCase(unittest.TestCase):
    def setUp(self):
        hold = tempfile.TemporaryDirectory()
        self.addCleanup(hold.cleanup)
        top = os.path.realpath(hold.name)
        self.home = os.path.join(top, "home")
        self.root = os.path.join(top, "work")
        os.mkdir(self.home)
        os.mkdir(self.root)
        moved = ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "COPILOT_HOME")
        env = {key: value for key, value in os.environ.items() if key not in moved}
        env.update(HOME=self.home, USERPROFILE=self.home, APPDATA=os.path.join(self.home, "AppData"))
        for patch in (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(install, "WINDOWS", False),
            mock.patch.object(config, "VARIANT_PATH", os.path.join(top, "none.json")),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def call(self, main, argv, code=0):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            got = main(argv)
        self.assertEqual(got, code, out.getvalue() + err.getvalue())
        return out.getvalue()

    def lines(self, node, mark):
        return [shlex.split(line) for block in node.find("code", mark) for line in block.text().splitlines()]

    def put(self, name, text):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)

    def test_each_agent(self):
        # run the shown lines in a fake home, and look where the page points
        for node in page().find("article", "agent"):
            name = node.attrs["data-agent"]
            with self.subTest(agent=name):
                shown = self.lines(node, "install")
                self.assertEqual([argv[:2] for argv in shown], [["python3", "install.py"]] * 2)
                self.assertIn("--dry-run", shown[0])
                for argv in shown:
                    self.assertEqual(argv[argv.index("--agent") + 1], name)
                    self.call(install.main, argv[2:])
                paths = [code.text() for code in node.find("code", "path")]
                self.assertTrue(paths)
                for path in paths:
                    self.assertTrue(path.startswith("~/"))
                    self.assertTrue(os.path.exists(os.path.join(self.home, *path[2:].split("/"))), path)
                gone = self.lines(node, "uninstall")
                self.assertEqual(len(gone), 1)
                self.call(install.main, gone[0][2:])
                self.assertFalse(os.path.exists(os.path.join(self.home, *paths[0][2:].split("/"))))

    def test_variant_line(self):
        argv = self.lines(page(), "install")[-1]
        self.assertIn("--variant", argv)
        self.call(install.main, argv[2:] + ["--dry-run", "--project", self.root])
        self.assertEqual(os.listdir(self.root), [])

    def test_shown_config(self):
        found = [node.text() for node in page().find("code", "config")]
        self.assertEqual(len(found), 2)
        for text in found:
            with self.subTest(text=text):
                self.put(config.PROJECT_FILE, text)
                self.assertTrue(config.load(self.root).enabled)
                self.assertEqual(set(json.loads(text)) - set(config.CHOICES), {"enabled"})

    def test_before_and_after(self):
        root = page()
        before, after, report = (root.find("code", mark)[0].text() for mark in ("before", "after", "report"))
        self.assertEqual(before.split("\n")[1:], after.split("\n")[1:])
        self.put("src/a.py", before + "\n")
        out = self.call(caveman.main, ["--root", self.root, "check", "src/a.py"], code=1)
        self.assertEqual(out, report + "\n")
        for mode in config.CHOICES["mode"]:
            self.assertEqual(words.check(after.split("\n")[0][1:], mode), [])

    def test_shown_verbs(self):
        self.put(config.PROJECT_FILE, '{"enabled": true}')
        self.put("a.py", "# set it\nx = 1\n")
        swap = {"PROJECT": self.root, "FILE": "a.py"}
        shown = self.lines(page(), "verbs") + self.lines(page(), "back")
        self.assertEqual([argv[4] for argv in shown], ["status", "check", "restore"])
        for argv in shown:
            with self.subTest(verb=argv[4]):
                self.assertEqual(argv[:2], ["python3", "SKILL_DIR/scripts/caveman.py"])
                self.call(caveman.main, [swap.get(arg, arg) for arg in argv[2:]])


class OwnNotesCase(unittest.TestCase):
    def test_site_notes(self):
        for name, lang in (("index.html", "html"), ("style.css", "css")):
            src = read("site", name)
            found = comments(src, lang)
            self.assertIn("SPDX", src[found[0].start:found[0].end])
            self.assertEqual(found[0].start, 0)
            for note in found[1:]:
                with self.subTest(file=name, at=note.start):
                    self.assertEqual(words.check(src[note.body_start:note.body_end], "strict"), [])

    def test_own_notes(self):
        with open(__file__, "rb") as handle:
            data = handle.read()
        for token in tokenize.tokenize(io.BytesIO(data).readline):
            text = token.string
            if token.type != tokenize.COMMENT or "SPDX" in text or "noqa" in text:
                continue
            with self.subTest(line=token.start[0]):
                self.assertEqual(words.check(text[1:], "strict"), [])


if __name__ == "__main__":
    unittest.main()
