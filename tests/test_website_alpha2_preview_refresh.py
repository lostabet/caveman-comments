# SPDX-License-Identifier: MIT
"""Check fresh look at the new web page: served page render clean, and review steps in docs/PREVIEW.md hold.

Why this file live: web page words changed after the first preview test was made. Owner want to look at the
new page in a real browser before the web page pull request is merged or the page go live. Old test
(tests/test_website_alpha2_preview.py) prove the server hand out the right files. This file go one step more
and ask: do the files the server hand out make a page that the browser can draw clean, and that app.js can
hook into?

What this file guards, part by part:
  - ServedPageCase: start the run line from docs/PREVIEW.md for real, on free port, and check what come back:
      * page bytes are good UTF-8, and `<meta charset="utf-8">` sit in the first 1024 bytes. Browser look
        only there for the charset. Too late? Curly quotes turn to junk letters on screen.
      * page tags all close in right order (same strict tree as tests/test_website.py).
      * every hook app.js grab by id or class is in the served page: live-status, motion-off, explorer,
        explorer tab box, "Show" knob with three buttons, agent tab box, agent link list. Hook gone? Script
        quietly skip that part, and tabs never show. No error, just dead page bit.
      * every sample has one h4, every agent card has one h3: app.js name each tab from that head.
      * side list has one jump per part of main, in the same order, so the 01, 02, 03 count match.
      * each agent link land on an id inside an agent card, so app.js can open the right tab.
      * style.css and app.js are good UTF-8, and style.css braces pair up. One lost brace and the rest of the
        sheet is thrown away by the browser.
  - ChecklistCase: numbers the hand checklist in docs/PREVIEW.md say (side list 01 to N, N samples) match the
    page today. Stale number? Owner hunt for a tab that is not there and think page broke.
  - ReviewStepsCase: docs/PREVIEW.md has the review part: stop old server, start from the branch, hard reload
    so the browser drop old style.css and app.js, and preview never merge, deploy or touch DNS.

Needs: Python 3.9+ standard library only, and leave to open a socket on 127.0.0.1 (this machine only). No
outside network. No browser: how the page LOOK is still checked by hand, with the list in docs/PREVIEW.md.

Side effects: start one child Python process for ServedPageCase, and always stop it after, even when a check
fail. Write no file.

Fail here means served page, app.js hooks, or docs/PREVIEW.md fell out of step with each other.
"""
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

# Whole modules, not classes: a test class pulled in by name would run a second time from this file.
from tests import test_website as website  # noqa: E402
from tests import test_website_alpha2_preview as preview  # noqa: E402

# Browser read the charset only from the first 1024 bytes of the page (HTML standard, "prescan").
PRESCAN_BYTES = 1024
# Number words the checklist may use, so "eight samples" can be held up against the real count.
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "eleven": 11, "twelve": 12}


def flat(text):
    # Squash all runs of space and line breaks to one space, so phrase checks do not care how lines wrap.
    return " ".join(text.split())


def kids(node, tag):
    # Direct child nodes with this tag. Like CSS `node > tag`, the way app.js pick `main > section`.
    return [kid for kid in node.kids if isinstance(kid, website.Node) and kid.tag == tag]


class ServedPageCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        '''Start the doc's run line as child process on a free port, then fetch the three page files once.

        Same swaps as tests/test_website_alpha2_preview.py, for same reasons: this very Python with `-I -u`,
        and port 0 so the OS pick a free one. Port come from the server's first line,
        "Serving HTTP on 127.0.0.1 port 54321 (http://127.0.0.1:54321/) ...".

        After start, `/`, `/style.css` and `/app.js` are fetched once and kept in cls.got as
        {path: (status, content type, body bytes)}. Child is stopped right away after that, so no test below
        can leave it running.

        Raises AssertionError when child die or stay quiet for START_WAIT_S seconds; child get stopped first.
        '''
        argv = [sys.executable, "-I", "-u"] + preview.COMMAND[1:]
        argv[argv.index("8000")] = "0"
        # Child stderr go to temp file, not pipe: full pipe nobody read can freeze child.
        errors = tempfile.TemporaryFile(mode="w+")
        child = subprocess.Popen(argv, cwd=REPO, stdout=subprocess.PIPE, stderr=errors,
                                 stdin=subprocess.DEVNULL, universal_newlines=True)
        try:
            lines = queue.Queue()
            # Read in helper thread: plain readline() wait forever if child hang.
            threading.Thread(target=lambda: lines.put(child.stdout.readline()), daemon=True).start()
            try:
                first = lines.get(timeout=preview.START_WAIT_S)
            except queue.Empty:
                first = ""
            found = re.match(r"Serving HTTP on 127\.0\.0\.1 port (\d+) ", first)
            if not found:
                errors.seek(0)
                raise AssertionError("preview server did not start: first line {!r}, exit code {!r}, stderr {!r}"
                                     .format(first, child.poll(), errors.read()[-2000:]))
            base = "http://127.0.0.1:{}".format(found.group(1))
            # Empty ProxyHandler: skip any proxy env var, so fetch go straight to loopback, never out.
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            cls.got = {}
            for path in ("/", "/style.css", "/app.js"):
                try:
                    with opener.open(base + path, timeout=preview.WAIT_S) as answer:
                        cls.got[path] = (answer.status, answer.headers.get("Content-Type", ""), answer.read())
                except urllib.error.HTTPError as answer:
                    with answer:
                        cls.got[path] = (answer.code, answer.headers.get("Content-Type", ""), answer.read())
        finally:
            # Ask child to end. Still alive after WAIT_S? Kill hard. Then close pipe and temp file.
            child.terminate()
            try:
                child.wait(timeout=preview.WAIT_S)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            child.stdout.close()
            errors.close()
        cls.root = website.Tree(cls.got["/"][2].decode("utf-8")).root

    def test_all_three_files_come_back(self):
        for path in ("/", "/style.css", "/app.js"):
            with self.subTest(path=path):
                self.assertEqual(self.got[path][0], 200)

    def test_page_text_is_clean_utf8_and_says_so_early(self):
        status, kind, body = self.got["/"]
        self.assertIn("text/html", kind)
        body.decode("utf-8")  # Bad byte raise UnicodeDecodeError, and test fail loud.
        self.assertIn(b'<meta charset="utf-8">', body[:PRESCAN_BYTES])
        # Page truly need it: it hold letters past plain ASCII (curly quotes and such).
        self.assertTrue(any(byte > 127 for byte in body))

    def test_sheet_and_script_are_clean_utf8(self):
        for path in ("/style.css", "/app.js"):
            with self.subTest(path=path):
                self.got[path][2].decode("utf-8")

    def test_sheet_braces_pair_up(self):
        css = self.got["/style.css"][2].decode("utf-8")
        # Drop comments and quoted strings first: a brace in there is just a letter, not a block edge.
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        css = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', "", css)
        depth = 0
        for at, letter in enumerate(css):
            depth += {"{": 1, "}": -1}.get(letter, 0)
            self.assertGreaterEqual(depth, 0, "extra } near: " + css[max(0, at - 60):at + 1])
        self.assertEqual(depth, 0)

    def ids(self):
        return {node.attrs["id"]: node for node in self.root.walk() if "id" in node.attrs}

    def test_script_hooks_are_in_the_page(self):
        ids = self.ids()
        for name in ("main", "live-status", "motion-off", "explorer", "explorer-head"):
            with self.subTest(id=name):
                self.assertIn(name, ids)
        explorer = ids["explorer"]
        self.assertEqual(len(explorer.find(cls="explorer-tabs")), 1)
        modes = explorer.find(cls="explorer-mode")
        self.assertEqual(len(modes), 1)
        picks = [node.attrs["data-mode-pick"] for node in modes[0].walk() if "data-mode-pick" in node.attrs]
        self.assertEqual(sorted(picks), ["both", "cave", "plain"])
        self.assertEqual(len(self.root.find(cls="agent-tabs")), 1)
        self.assertEqual(len(self.root.find("nav", cls="agent-links")), 1)
        # Copy knob need a <code> inside each <pre data-copy> to take the words from.
        copies = [node for node in self.root.find("pre") if "data-copy" in node.attrs]
        self.assertTrue(copies)
        for pre in copies:
            with self.subTest(copy=pre.attrs["data-copy"]):
                self.assertTrue(pre.attrs["data-copy"].strip())
                self.assertEqual(len(pre.find("code")), 1)

    def test_every_tab_has_a_name(self):
        specimens = self.ids()["explorer"].find("article", cls="specimen")
        agents = self.root.find("article", cls="agent")
        self.assertTrue(specimens)
        self.assertTrue(agents)
        for panel, head in [(p, "h4") for p in specimens] + [(p, "h3") for p in agents]:
            with self.subTest(panel=panel.attrs.get("id")):
                heads = panel.find(head)
                self.assertEqual(len(heads), 1)
                self.assertTrue(heads[0].text().strip())

    def test_side_list_matches_parts_in_order(self):
        rail = self.root.find("nav", cls="rail")[0]
        jumps = [a.attrs["href"][1:] for a in rail.find("a")]
        main = self.root.find("main")[0]
        parts = [section.attrs.get("aria-labelledby") for section in kids(main, "section")]
        self.assertEqual(jumps, parts)

    def test_agent_links_open_a_card(self):
        ids = self.ids()
        links = self.root.find("nav", cls="agent-links")[0].find("a")
        self.assertEqual(len(links), len(self.root.find("article", cls="agent")))
        for link in links:
            with self.subTest(link=link.attrs["href"]):
                target = ids[link.attrs["href"][1:]]
                node = target
                while node is not None and not (node.tag == "article" and "agent" in node.classes()):
                    node = node.up
                self.assertIsNotNone(node)


class ChecklistCase(unittest.TestCase):
    def test_numbers_match_the_page(self):
        text = flat(preview.doc())
        root = website.page()
        rail = len(root.find("nav", cls="rail")[0].find("a"))
        found = re.findall(r"\(01 to (\d\d)\)", text)
        self.assertEqual(found, ["{:02d}".format(rail)])
        samples = len(root.find("article", cls="specimen"))
        agents = len(root.find("article", cls="agent"))
        said = re.findall(r"\b(?:each of the|all) (\w+) samples", text)
        self.assertTrue(said)
        for word in said:
            with self.subTest(word=word):
                self.assertEqual(WORDS[word], samples)
        # "all eight samples and agent cards" claim the same count for the agent cards.
        self.assertIn("all {} samples and agent cards".format(said[-1]), text)
        self.assertEqual(agents, samples)


class ReviewStepsCase(unittest.TestCase):
    def part(self):
        # Words under "## Review an updated site", up to the next "## " head.
        found = re.search(r"^## Review an updated site\n(.*?)(?=^## )", preview.doc(), re.M | re.S)
        self.assertIsNotNone(found)
        return flat(found.group(1))

    def test_part_sits_after_start_and_before_checks(self):
        heads = re.findall(r"^## (.+)$", preview.doc(), re.M)
        self.assertEqual(heads, ["Start the preview", "Review an updated site", "What to check",
                                 "Reporting what you find"])

    def test_steps_say_the_needed_things(self):
        text = self.part()
        for words in ("Check out the branch", "Stop any preview server", "Address already in use",
                      "repository root", "<http://127.0.0.1:8000/>", "Ctrl+Shift+R", "Command+Shift+R",
                      "private window", "style.css", "app.js", "Version", "does not merge",
                      "deploy", "DNS", "separate decision"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_no_second_run_line(self):
        # Review steps reuse the one fenced run line; the old test pin that there is just one.
        self.assertEqual(preview.fenced_lines(preview.doc()), [" ".join(preview.COMMAND)])


if __name__ == "__main__":
    unittest.main()
