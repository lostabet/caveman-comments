# SPDX-License-Identifier: MIT
# Web page must be sound: tags close, jumps land, no far-off loads, voice knob works.
# Page may run one script, its own app.js, and no other. No inline script, no far-off script.
import os
import re
import unittest
from html.parser import HTMLParser

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(REPO, "site")
HOME_URL = "https://github.com/lostabet/caveman-comments"
# Just these repo pages may be named too: where folk tell us things, and the list of drops.
# No file in the repo backs them, so the file check skips them.
TALK_URLS = {HOME_URL + "/issues/new/choose", HOME_URL + "/discussions", HOME_URL + "/security/advisories/new",
             HOME_URL + "/releases"}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src data:; "
          "base-uri 'none'; form-action 'none'")
VOID = {"br", "hr", "img", "input", "link", "meta"}


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


class Node:
    def __init__(self, tag, attrs, up=None):
        self.tag, self.attrs, self.up, self.kids = tag, attrs, up, []

    def classes(self):
        return (self.attrs.get("class") or "").split()

    def walk(self):
        yield self
        for kid in self.kids:
            if isinstance(kid, Node):
                yield from kid.walk()

    def find(self, tag=None, cls=None):
        return [n for n in self.walk() if (tag is None or n.tag == tag) and (cls is None or cls in n.classes())]

    def text(self):
        return "".join(kid.text() if isinstance(kid, Node) else kid for kid in self.kids)


class Tree(HTMLParser):
    # Build small tree. Bad nest means fail, loud.
    def __init__(self, source):
        super().__init__()
        self.root = self.here = Node("#root", {})
        self.notes = []
        self.feed(source)
        self.close()
        if self.here is not self.root:
            raise AssertionError("tag left open: " + self.here.tag)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, dict(attrs), self.here)
        self.here.kids.append(node)
        if tag not in VOID:
            self.here = node

    def handle_endtag(self, tag):
        if tag != self.here.tag:
            raise AssertionError("</{}> closes <{}>".format(tag, self.here.tag))
        self.here = self.here.up

    def handle_data(self, data):
        self.here.kids.append(data)

    def handle_comment(self, data):
        self.notes.append(data)


def page():
    return Tree(read("site", "index.html")).root


class ShapeCase(unittest.TestCase):
    def test_just_two_files(self):
        # Page, sheet and helper script, plus the name of the site for the host. No more.
        self.assertEqual(sorted(os.listdir(SITE)), ["CNAME", "app.js", "index.html", "style.css"])

    def test_license_lines(self):
        self.assertTrue(read("site", "index.html").startswith("<!-- SPDX-License-Identifier: MIT -->\n"))
        self.assertTrue(read("site", "style.css").startswith("/* SPDX-License-Identifier: MIT */\n"))
        self.assertTrue(read("site", "app.js").startswith("// SPDX-License-Identifier: MIT\n"))

    def test_page_basics(self):
        root = page()
        self.assertEqual(root.find("html")[0].attrs.get("lang"), "en")
        self.assertEqual(len(root.find("h1")), 1)
        self.assertEqual(len(root.find("main")), 1)
        self.assertTrue(root.find("title")[0].text().strip())
        self.assertIn("viewport", [m.attrs.get("name") for m in root.find("meta")])

    def test_ids_once_and_jumps_land(self):
        nodes = list(page().walk())
        ids = [n.attrs["id"] for n in nodes if "id" in n.attrs]
        self.assertEqual(len(ids), len(set(ids)))
        for node in nodes:
            link = node.attrs.get("href", "")
            if link.startswith("#"):
                self.assertIn(link[1:], ids)
            for name in (node.attrs.get("aria-labelledby") or "").split():
                self.assertIn(name, ids)

    def test_repo_links_land(self):
        links = [a.attrs["href"] for a in page().find("a") if not a.attrs["href"].startswith("#")]
        self.assertIn(HOME_URL, links)
        for link in links:
            with self.subTest(link=link):
                if link == HOME_URL or link in TALK_URLS:
                    continue
                head = HOME_URL + "/blob/main/"
                self.assertTrue(link.startswith(head))
                self.assertTrue(os.path.isfile(os.path.join(REPO, *link[len(head):].split("/"))))


class NoOutsideCase(unittest.TestCase):
    def test_policy_is_tight(self):
        rules = [m.attrs["content"] for m in page().find("meta")
                 if m.attrs.get("http-equiv") == "Content-Security-Policy"]
        self.assertEqual(rules, [POLICY])
        # Never loosen: no unsafe words, no far-off host, no wildcard.
        for word in ("unsafe", "http", "*", "connect-src", "script-src 'self' "):
            with self.subTest(word=word):
                self.assertNotIn(word, POLICY)

    def test_loads_only_own_sheet(self):
        root = page()
        for tag in ("img", "iframe", "object", "embed", "video", "audio", "source", "form", "style",
                    "base", "svg", "noscript"):
            with self.subTest(tag=tag):
                self.assertEqual(root.find(tag), [])
        self.assertEqual([(n.attrs["rel"], n.attrs["href"]) for n in root.find("link")],
                         [("icon", "data:,"), ("stylesheet", "style.css")])
        # One script: own file, deferred, no inline body, no type or other tricks.
        scripts = root.find("script")
        self.assertEqual([s.attrs for s in scripts], [{"src": "app.js", "defer": None}])
        self.assertEqual(scripts[0].text(), "")
        for node in root.walk():
            for name in node.attrs:
                if node.tag == "script" and name == "src":
                    continue
                self.assertFalse(name.startswith("on") or name in ("src", "srcset", "style", "ping"), name)
            if node.tag == "meta":
                self.assertNotEqual((node.attrs.get("http-equiv") or "").lower(), "refresh")

    def test_script_pulls_nothing(self):
        # Helper script may not reach out, store, or build HTML from strings.
        text = read("site", "app.js")
        for word in ("fetch(", "XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "import(", "eval(",
                     "new Function", "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write",
                     "localStorage", "sessionStorage", "indexedDB", "document.cookie", "http:", "https:",
                     "setTimeout(\"", "setInterval("):
            with self.subTest(word=word):
                self.assertNotIn(word, text)

    def test_sheet_pulls_nothing(self):
        text = read("site", "style.css").lower()
        for word in ("@import", "url(", "@font-face", "http:", "https:", "//"):
            self.assertNotIn(word, text)


class VoiceCase(unittest.TestCase):
    def test_knob(self):
        radios = [n for n in page().find("input") if n.attrs.get("type") == "radio"]
        self.assertEqual([(r.attrs["id"], r.attrs["name"], "checked" in r.attrs) for r in radios],
                         [("voice-plain", "voice", True), ("voice-cave", "voice", False)])
        labels = [" ".join(r.up.text().split()) for r in radios]
        self.assertEqual(labels, ["Plain English", "Caveman"])

    def test_sheet_does_swap(self):
        css = read("site", "style.css")
        self.assertIn("body:has(#voice-plain:checked) .cave { display: none; }", css)
        self.assertIn("body:has(#voice-cave:checked) .plain { display: none; }", css)
        self.assertIn("@supports not selector(:has(*))", css)

    def test_each_plain_has_cave_twin(self):
        # Swap must never leave hole: plain bit, then its cave bit, side by side.
        root = page()
        for node in root.walk():
            kids = [k for k in node.kids if isinstance(k, Node)]
            for at, kid in enumerate(kids):
                if "plain" in kid.classes():
                    self.assertLess(at + 1, len(kids), kid.text())
                    self.assertIn("cave", kids[at + 1].classes(), kid.text())
                    self.assertTrue(kids[at + 1].text().strip())
        self.assertEqual(len(root.find(cls="plain")), len(root.find(cls="cave")))
        self.assertTrue(root.find(cls="plain"))


class SheetCase(unittest.TestCase):
    def test_no_dead_class_rules(self):
        css = re.sub(r"/\*.*?\*/", "", read("site", "style.css"), flags=re.S)
        used = {name for n in page().walk() for name in n.classes()}
        for heads in re.findall(r"([^{}]+)\{", css):
            for name in re.findall(r"\.([a-z][\w-]*)", heads):
                with self.subTest(name=name):
                    self.assertIn(name, used)

    def test_words_stand_out(self):
        # Ink on page and box must be easy to read, light and dark.
        def light(color):
            parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
            return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

        sets = re.findall(r":root \{(.*?)\}", read("site", "style.css"), re.S)
        self.assertEqual(len(sets), 2)
        for block in sets:
            colors = dict(re.findall(r"--(\w+): (#[0-9a-f]{6});", block))
            for ink in ("ink", "soft", "link"):
                for back in ("page", "box"):
                    low, high = sorted((light(colors[ink]), light(colors[back])))
                    with self.subTest(ink=colors[ink], back=colors[back]):
                        self.assertGreaterEqual((high + 0.05) / (low + 0.05), 4.5)


if __name__ == "__main__":
    unittest.main()
