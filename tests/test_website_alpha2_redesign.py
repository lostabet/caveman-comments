# SPDX-License-Identifier: MIT
"""Check the new home page build: side list, motion knob, explorer, agent tabs, copy knobs, drops part.

What this file guards, part by part:
  - RailCase: numbered side list jumps to every main part, in the same order, so 01, 02, 03 stay true.
  - MotionCase: motion knob, less-motion wish and slide-in can never leave words hid.
  - FallbackCase: with no script, every word shows. Only knobs that need script start hid, and they start empty.
  - ExplorerCase: each sample has two voices and a true verdict; caveman lines marked as from the style guide
    really are in references/style.md.
  - SwitcherCase: one card and one link per agent, wired by id, and script handles keys and jump links.
  - ReleaseCase: drops part names the real version and links where drops live.
  - HonestyCase: no made-up numbers, no made-up commands, page says what the script does.
  - ScriptCase: app.js has notes over each function and its brackets close.
  - LookCase: band and status colors are easy to read, small and big screen rules exist.

Needs only files in the repo and Python 3.9+ standard library. Reads, never writes. No network.
Fail here means index.html, style.css or app.js drifted from what the page promises.
"""
import json
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

from tests.test_website import Node, page, read  # noqa: E402

HOME_URL = "https://github.com/lostabet/caveman-comments"
NPX = "npx skills add lostabet/caveman-comments"
DOMAIN = "caveman-comments.lostabet.dev"
# Verdict mark on a sample -> head of the scope card it must agree with.
VERDICTS = {"cave": "Caveman voice", "normal": "Stays normal English", "exact": "Left exactly as it is"}
# Knobs that only make sense with script. They start hid and empty, and app.js wakes them.
SCRIPT_ONLY = {"explorer-tabs", "explorer-mode", "agent-tabs"}


def words(node):
    return " ".join(node.text().split())


def kids(node):
    return [kid for kid in node.kids if isinstance(kid, Node)]


def one(root, tag=None, cls=None):
    found = root.find(tag, cls)
    assert len(found) == 1, (tag, cls, len(found))
    return found[0]


def by_id(root, name):
    found = [n for n in root.walk() if n.attrs.get("id") == name]
    assert len(found) == 1, name
    return found[0]


def sections():
    return [kid for kid in kids(one(page(), "main")) if kid.tag == "section"]


def css():
    return read("site", "style.css")


def js():
    return read("site", "app.js")


def rules(text):
    # Inner-most rule blocks as (head, body). Notes cut out first, so words in notes never count.
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return [(head.strip(), body) for head, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text)]


def light(color):
    parts = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    parts = [p / 12.92 if p <= 0.04045 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


def contrast(one_color, two_color):
    low, high = sorted((light(one_color), light(two_color)))
    return (high + 0.05) / (low + 0.05)


def color_sets():
    # Both :root blocks, as dicts. Dark block only names what flips, so it is laid over the light one.
    blocks = re.findall(r":root \{(.*?)\}", css(), re.S)
    assert len(blocks) == 2
    first = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6});", blocks[0]))
    second = dict(first)
    second.update(re.findall(r"--([\w-]+): (#[0-9a-f]{6});", blocks[1]))
    return first, second


def strip_js(text):
    # Drop notes and strings from script, so bracket count sees only code.
    out, at, size = [], 0, len(text)
    while at < size:
        two = text[at:at + 2]
        if two == "//":
            at = text.find("\n", at)
            at = size if at < 0 else at
        elif two == "/*":
            at = text.index("*/", at) + 2
        elif text[at] in "\"'`":
            quote, at = text[at], at + 1
            while text[at] != quote:
                at += 2 if text[at] == "\\" else 1
            at += 1
        else:
            out.append(text[at])
            at += 1
    return "".join(out)


class RailCase(unittest.TestCase):
    def test_rail_is_first_nav_and_matches_parts(self):
        root = page()
        rail = root.find("nav")[0]
        self.assertIn("rail", rail.classes())
        links = one(rail, "ol").find("a")
        heads = [s.attrs["aria-labelledby"] for s in sections()]
        self.assertEqual([a.attrs["href"] for a in links], ["#" + h for h in heads])
        self.assertGreaterEqual(len(heads), 10)
        for link, head in zip(links, heads):
            with self.subTest(head=head):
                self.assertTrue(words(by_id(root, head)).startswith(words(link)))

    def test_numbers_come_from_counters(self):
        text = css()
        for part in ("counter-reset: rail;", "counter-increment: rail;", "counter-reset: sec;",
                     "counter-increment: sec;", "counter(rail, decimal-leading-zero)",
                     "counter(sec, decimal-leading-zero) / \"\""):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_script_marks_where_you_are(self):
        self.assertIn('setAttribute("aria-current", "location")', js())
        self.assertIn(".rail a[aria-current]", css())


class MotionCase(unittest.TestCase):
    def test_knob(self):
        box = by_id(page(), "motion-off")
        self.assertEqual(box.tag, "input")
        self.assertEqual(box.attrs.get("type"), "checkbox")
        self.assertNotIn("checked", box.attrs)
        self.assertEqual(box.up.tag, "label")
        self.assertEqual(words(box.up), "Pause motion")

    def test_sheet_stops_motion_every_way(self):
        text = css()
        for part in ('html[data-motion="paused"] *', "body:has(#motion-off:checked) *",
                     "@media (prefers-reduced-motion: reduce)", 'html:not([data-motion="on"]) *',
                     "animation: none !important;", "transition: none !important;",
                     "@media (prefers-reduced-motion: no-preference)", ".switch, .motion { display: none; }"):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_every_animation_is_defined_and_used(self):
        text = re.sub(r"/\*.*?\*/", "", css(), flags=re.S)
        made = set(re.findall(r"@keyframes ([\w-]+)", text))
        used = {name for value in re.findall(r"animation:\s*([^;]+);", text) for name in value.split()
                if re.match(r"^[a-z][\w-]*$", name) and name not in ("none", "linear", "ease", "infinite",
                                                                       "both", "ease-in-out", "end")}
        self.assertTrue(made)
        self.assertEqual(made, used)

    def test_only_slide_in_fades_and_only_with_script(self):
        # Opacity 0 is let only in frames of a keyframe and under html[data-reveal], which app.js sets.
        for head, body in rules(css()):
            if re.search(r"opacity:\s*0(?![.\d])", body):
                with self.subTest(head=head):
                    frame = head in ("from", "to") or re.match(r"^\d+%$", head)
                    self.assertTrue(frame or head.startswith("html[data-reveal]"))
        self.assertNotIn("data-reveal", read("site", "index.html"))
        self.assertNotIn("visibility: hidden", css())

    def test_script_reads_wish_and_guards_watcher(self):
        text = js()
        self.assertIn('matchMedia("(prefers-reduced-motion: reduce)")', text)
        self.assertIn('root.setAttribute("data-motion", box.checked ? "paused" : "on")', text)
        reveal = text[text.index("function setUpReveal"):text.index("function setUpRail")]
        self.assertLess(reveal.index('"IntersectionObserver" in window'), reveal.index('"data-reveal"'))

    def test_print_shows_all(self):
        text = css()
        self.assertIn("@media print", text)
        self.assertIn(".agent[hidden], .specimen[hidden] { display: block !important; }", text)


class FallbackCase(unittest.TestCase):
    def test_only_script_knobs_start_hid_and_empty(self):
        root = page()
        hid = [n for n in root.walk() if "hidden" in n.attrs]
        self.assertEqual({c for n in hid for c in n.classes()}, SCRIPT_ONLY)
        for node in hid:
            with self.subTest(cls=node.classes()):
                if node.attrs.get("role") == "tablist":
                    self.assertEqual(kids(node), [])
        self.assertIn("[hidden] { display: none !important; }", css())

    def test_all_cards_and_samples_show(self):
        root = page()
        self.assertEqual(len(root.find("article", "agent")), 8)
        self.assertEqual(len(root.find("article", "specimen")), 8)
        for node in root.find("article"):
            self.assertNotIn("hidden", node.attrs)

    def test_script_finds_what_it_looks_for(self):
        root = page()
        html = read("site", "index.html")
        used = {name for n in root.walk() for name in n.classes()}
        text = js()
        for name in re.findall(r'getElementById\("([^"]+)"\)', text):
            with self.subTest(id=name):
                by_id(root, name)
        for query in re.findall(r'querySelector(?:All)?\("([^"]+)"\)', text):
            for name in re.findall(r"\.([a-z][\w-]*)", query):
                with self.subTest(cls=name):
                    self.assertIn(name, used)
        for mark in ("data-copy=", "data-mode-pick=", 'role="status"', 'aria-live="polite"'):
            with self.subTest(mark=mark):
                self.assertIn(mark, html)

    def test_commands_have_copy_knob(self):
        root = page()
        boxes = [n for n in root.find("pre") if "data-copy" in n.attrs]
        for pre in boxes:
            with self.subTest(label=pre.attrs["data-copy"]):
                self.assertTrue(pre.attrs["data-copy"].strip())
                self.assertEqual([k.tag for k in kids(pre)], ["code"])
        copied = {c for pre in boxes for code in pre.find("code") for c in code.classes()}
        for cls in ("npx", "plugin", "clone", "config", "install", "uninstall"):
            with self.subTest(cls=cls):
                self.assertIn(cls, copied)
                for code in root.find("code", cls):
                    self.assertIn("data-copy", code.up.attrs)


class ExplorerCase(unittest.TestCase):
    def setUp(self):
        self.root = page()
        self.box = by_id(self.root, "explorer")
        self.samples = self.box.find("article", "specimen")

    def test_each_sample_has_two_voices(self):
        names = [s.attrs["id"] for s in self.samples]
        self.assertEqual(len(names), len(set(names)))
        for sample in self.samples:
            with self.subTest(sample=sample.attrs["id"]):
                self.assertEqual(sample.attrs["aria-labelledby"], one(sample, "h4").attrs["id"])
                sides = sample.find("figure", "side")
                self.assertEqual([s.attrs["data-side"] for s in sides], ["plain", "cave"])
                self.assertEqual([words(one(s, "figcaption")) for s in sides], ["Plain English", "Caveman"])
                for side in sides:
                    one(side, "code")
                self.assertTrue(words(one(sample, "p", "why")))

    def test_verdict_agrees_with_scope_cards(self):
        cards = {c.attrs["data-verdict"]: words(one(c, "h3")) for c in self.root.find("div", "card")}
        self.assertEqual(cards, VERDICTS)
        seen = set()
        for sample in self.samples:
            verdict = sample.attrs["data-verdict"]
            seen.add(verdict)
            plain, cave = [one(s, "code").text() for s in sample.find("figure", "side")]
            with self.subTest(sample=sample.attrs["id"]):
                self.assertTrue(words(one(sample, "p", "verdict")).startswith(VERDICTS[verdict] + " ·"))
                if verdict == "cave":
                    self.assertNotEqual(plain, cave)
                else:
                    # Normal English and left-alone text look the same in both voices.
                    self.assertEqual(plain, cave)
        self.assertEqual(seen, set(VERDICTS))

    def check_from_guide(self, text):
        # Each line, with its comment mark cut off, must sit word for word in style.md.
        # Mark cut is needed since the guide tags some right lines as "# Right: ...".
        guide = read("skills", "caveman-comments", "references", "style.md")
        for line in text.splitlines():
            body = re.sub(r"^(?:#|/\*+|\*/?|//)\s*", "", line.strip())
            if body:
                with self.subTest(line=line):
                    self.assertIn(body, guide)

    def test_style_guide_lines_are_real(self):
        marked = [c for c in self.box.find("code") if c.attrs.get("data-source") == "style"]
        self.assertEqual(len(marked), 5)
        for code in marked:
            self.check_from_guide(code.text())
        # The top band card shows a guide line too.
        self.check_from_guide(one(self.root, "pre", "hero-after").find("code")[0].text())

    def test_ug_only_where_reader_is_told(self):
        for sample in self.samples:
            cave = one(sample.find("figure", "side")[1], "code").text()
            with self.subTest(sample=sample.attrs["id"]):
                self.assertEqual(bool(re.search(r"\bUg\b", cave)), sample.attrs["id"] == "spec-ug")

    def test_code_lines_match_in_docstring_sample(self):
        plain, cave = [one(s, "code").text() for s in by_id(self.root, "spec-docstring").find("figure", "side")]
        self.assertEqual(plain.splitlines()[0], cave.splitlines()[0])
        for text in (plain, cave):
            compile(text + "\n", "sample", "exec")

    def test_show_knob(self):
        mode = one(self.box, "div", "explorer-mode")
        self.assertEqual([b.attrs["data-mode-pick"] for b in mode.find("button")], ["both", "plain", "cave"])
        self.assertEqual([b.attrs["aria-pressed"] for b in mode.find("button")], ["true", "false", "false"])
        for part in ('.explorer[data-mode="plain"] .side[data-side="cave"]',
                     '.explorer[data-mode="cave"] .side[data-side="plain"]'):
            self.assertIn(part, css())
        self.assertIn('explorer.setAttribute("data-mode", "both")', js())

    def test_says_where_lines_come_from(self):
        text = words(self.box)
        self.assertIn("copied from the skill’s own style guide", text)
        self.assertIn("were written by hand for comparison", text)


class SwitcherCase(unittest.TestCase):
    def test_cards_links_and_tabs_line_up(self):
        root = page()
        cards = root.find("article", "agent")
        self.assertEqual([c.attrs["id"] for c in cards], ["agent-" + c.attrs["data-agent"] for c in cards])
        links = one(root, "nav", "agent-links").find("a")
        self.assertEqual([a.attrs["href"] for a in links], ["#" + one(c, "h3").attrs["id"] for c in cards])
        tabs = one(root, "div", "agent-tabs")
        self.assertEqual((tabs.attrs.get("role"), "hidden" in tabs.attrs), ("tablist", True))

    def test_script_handles_keys_and_jumps(self):
        text = js()
        for part in ('"hashchange"', "ArrowRight", "ArrowLeft", "Home", "End", '"aria-selected"',
                     'setAttribute("role", "tabpanel")', "tab.tabIndex = on ? 0 : -1", "scrollIntoView"):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_every_method_is_shown(self):
        root = page()
        text = words(root)
        market = json.loads(read(".claude-plugin", "marketplace.json"))
        plugin = "/plugin install {}@{}".format(market["plugins"][0]["name"], market["name"])
        for part in (NPX, plugin, "/plugin marketplace add lostabet/caveman-comments", "Manual install",
                     "A specific version", "Offline", "git clone " + HOME_URL, "install.py (optional)"):
            with self.subTest(part=part):
                self.assertIn(part, text)


class ReleaseCase(unittest.TestCase):
    def setUp(self):
        self.part = [s for s in sections() if s.attrs["aria-labelledby"] == "releases"][0]

    def test_version_matches_skill(self):
        skill = read("skills", "caveman-comments", "SKILL.md")
        version = re.search(r'^  version: "([^"]+)"$', skill, re.M).group(1)
        self.assertEqual(one(page(), "p", "version").find("code")[0].text(), version)
        self.assertIn("The latest version is " + version, words(self.part))

    def test_links_in_both_voices(self):
        links = [a.attrs["href"] for a in self.part.find("a")]
        for link in (HOME_URL + "/releases", HOME_URL + "/blob/main/CHANGELOG.md"):
            with self.subTest(link=link):
                self.assertGreaterEqual(links.count(link), 2)

    def test_next_drop_is_not_claimed(self):
        text = words(self.part)
        self.assertIn("0.1.0-alpha.2 is in progress and not released yet", text)


class HonestyCase(unittest.TestCase):
    def test_no_made_up_numbers(self):
        text = words(page())
        self.assertIsNone(re.search(r"\d+(?:\.\d+)?\s?%|\d+x faster|\bbenchmark", text, re.I))
        for word in ("faster", "tokens saved", "trusted by", "loved by", "users love", "stars"):
            with self.subTest(word=word):
                self.assertNotIn(word, text.lower())

    def test_no_made_up_commands(self):
        root = page()
        for code in root.find("code"):
            for line in code.text().splitlines():
                line = line.strip()
                with self.subTest(line=line):
                    if line.startswith("npx "):
                        self.assertIn(line, (NPX, "npx skills add", "npx skills --help"))
                    if line.startswith("/plugin "):
                        self.assertIn(line, ("/plugin marketplace add lostabet/caveman-comments",
                                             "/plugin install caveman-comments@caveman-comments", "/plugin"))
                    if line.startswith("git "):
                        self.assertIn(line, ("git clone " + HOME_URL, "git checkout v0.1.0-alpha.1",
                                             "git pull", "git"))

    def test_page_tells_what_script_does(self):
        part = [s for s in sections() if s.attrs["aria-labelledby"] == "safety"][0]
        plain = " ".join(words(p) for p in part.find("p", "plain"))
        for words_ in ("one small script", "loads nothing from other sites", "stores nothing in your browser",
                       "With JavaScript turned off, every word, sample and command is still on the page"):
            with self.subTest(words=words_):
                self.assertIn(words_, plain)
        self.assertNotIn("runs no script", read("site", "index.html"))

    def test_name_file_kept(self):
        self.assertEqual(read("site", "CNAME"), DOMAIN + "\n")


class ScriptCase(unittest.TestCase):
    def test_strict_and_wrapped(self):
        text = js()
        self.assertIn('"use strict";', text)
        self.assertTrue(text.rstrip().endswith("}());"))

    def test_brackets_close(self):
        code = strip_js(js())
        for pair in ("()", "[]", "{}"):
            depth = 0
            for char in code:
                depth += (char == pair[0]) - (char == pair[1])
                self.assertGreaterEqual(depth, 0, pair)
            with self.subTest(pair=pair):
                self.assertEqual(depth, 0)

    def test_each_named_function_has_notes(self):
        lines = js().splitlines()
        named = [at for at, line in enumerate(lines) if re.match(r"\s*function \w+\(", line)]
        self.assertGreaterEqual(len(named), 8)
        for at in named:
            with self.subTest(line=lines[at].strip()):
                above = lines[at - 1].strip()
                self.assertTrue(above.endswith("*/") or above.startswith("//"))

    def test_user_text_is_plain_english(self):
        # Words the user sees stay normal English, not caveman.
        for said in ('"Copy"', '"Copied"', '"Copied to the clipboard."', '"Press Ctrl+C"'):
            with self.subTest(said=said):
                self.assertIn(said, js())


class LookCase(unittest.TestCase):
    def test_band_and_status_colors_read_well(self):
        first, second = color_sets()
        for ink in ("deep-ink", "deep-soft", "glow"):
            with self.subTest(ink=ink):
                self.assertGreaterEqual(contrast(first[ink], first["deep"]), 4.5)
        for colors in (first, second):
            for back in ("ok-bg", "exp-bg", "lim-bg", "unt-bg"):
                with self.subTest(back=colors[back]):
                    self.assertGreaterEqual(contrast(colors["ink"], colors[back]), 4.5)
            for ink in ("ink", "soft", "link"):
                with self.subTest(ink=colors[ink]):
                    self.assertGreaterEqual(contrast(colors[ink], colors["page"]), 4.5)

    def test_wide_and_small_screens(self):
        text = css()
        for part in ("@media (min-width: 60rem)", "@media (max-width: 59.99rem)", "@media (min-width: 48rem)",
                     "grid-template-columns: 13.5rem minmax(0, 1fr);", "position: sticky;"):
            with self.subTest(part=part):
                self.assertIn(part, text)
        metas = {m.attrs.get("name"): m.attrs.get("content") for m in page().find("meta")}
        self.assertEqual(metas["viewport"], "width=device-width, initial-scale=1")
        self.assertEqual(metas["color-scheme"], "light dark")

    def test_one_heading_per_level_one(self):
        root = page()
        self.assertEqual(len(root.find("h1")), 1)
        for part in sections():
            with self.subTest(part=part.attrs["aria-labelledby"]):
                self.assertEqual(kids(part)[0].tag, "h2")


if __name__ == "__main__":
    unittest.main()
