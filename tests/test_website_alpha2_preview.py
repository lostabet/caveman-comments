# SPDX-License-Identifier: MIT
"""Check the local preview of the web page: the run line in docs/PREVIEW.md really serves site/.

Why this file live: owner want to look at the new page in a real browser before it go live. docs/PREVIEW.md
give one run line (Python `http.server`) and one URL. If that line rot, or the server hand out wrong file
or wrong content type, the owner see broken page and blame the design. So this file run the very same line
from the doc and ask the server for every file the page load.

What this file guards, part by part:
  - DocCase: doc show exactly one run line, it is the line we expect, URL match its host and port, doc say
    how to stop, and other docs point at it.
  - ServeCase: start that run line for real, on free port, and check:
      * `/` give back index.html, byte for byte.
      * every file index.html load (style.css, app.js) come back byte for byte, with right content type.
        Wrong type? Browser may refuse the style sheet or the script, and page look dead.
      * files outside site/ (install.py, README.md) are NOT served, even with `..` tricks.

Needs: Python 3.9+ standard library only, and leave to open a socket on 127.0.0.1 (loopback, this machine
only). No outside network. No browser: how the page LOOK on big and small screens is checked by hand, with
the list in docs/PREVIEW.md.

Side effects: start one child Python process per ServeCase run, and always kill it after, even when a check
fail. Write no file. Child stuck and not dead after 10 s? Kill it hard.

Fail here means docs/PREVIEW.md and real `http.server` no longer agree, or site/ grew a file the page load
that the server can not give.
"""
import os
import queue
import re
import subprocess
import tempfile
import sys
import threading
import unittest
import urllib.error
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

from tests.test_website import page, read  # noqa: E402

# Run line the doc must show, word for word, as split by spaces. Port 8000 is the `http.server` default, so
# it is what most guides use. 127.0.0.1 keep the server off the LAN. `--directory site` make site/ the root,
# so the rest of the repo can not be fetched. Ug change this? Change docs/PREVIEW.md in the same commit.
COMMAND = ["python3", "-m", "http.server", "8000", "--bind", "127.0.0.1", "--directory", "site"]
URL = "http://127.0.0.1:8000/"
# Seconds to wait for each fetch, and for child to stop. 10 s leave room for slow, busy test box.
WAIT_S = 10
# Seconds to wait for child server to print its first line. Quiet box start in well under 1 s. But
# `http.server` call socket.getfqdn() (reverse DNS lookup) before it listen and print, and on hosted
# macOS CI runner that lookup stay stuck past 30 s. 120 s cover that without hanging run forever.
START_WAIT_S = 120
# Content type each kind of file must come back with. Python 3.9 say `application/javascript` for .js and
# newer Python say `text/javascript`; browsers take both, so only the word "javascript" is checked.
TYPES = {".html": "text/html", ".css": "text/css", ".js": "javascript"}


def doc():
    return read("docs", "PREVIEW.md")


def fenced_lines(text):
    # Every non-blank line inside ``` fences. Run lines live only there.
    blocks = re.findall(r"^```\w*\n(.*?)^```$", text, re.M | re.S)
    return [line.strip() for block in blocks for line in block.splitlines() if line.strip()]


def local_loads():
    '''Give back names of files index.html pull from its own site, like ["style.css", "app.js"].

    Look at `href` on <link> and `src` on <script> and <img>. Skip `data:` (inline, no fetch) and full
    `http(s):` URLs (other sites; the page policy block those anyway). Plain <a> links are NOT loads, so
    they are left out: those are tested in tests/test_website.py.
    '''
    names = []
    for node in page().walk():
        ref = node.attrs.get("href") if node.tag == "link" else node.attrs.get("src")
        if node.tag in ("link", "script", "img") and ref and not re.match(r"[a-z]+:", ref):
            names.append(ref)
    return names


class DocCase(unittest.TestCase):
    def test_one_run_line_and_it_is_the_right_one(self):
        lines = fenced_lines(doc())
        self.assertEqual(lines, [" ".join(COMMAND)])

    def test_url_matches_the_run_line(self):
        text = doc()
        self.assertIn("<{}>".format(URL), text)
        host, port = re.match(r"http://([\d.]+):(\d+)/$", URL).groups()
        self.assertEqual((COMMAND[COMMAND.index("--bind") + 1], COMMAND[3]), (host, port))

    def test_says_how_to_stop_and_what_it_does_not_do(self):
        text = " ".join(doc().split())
        for words in ("Press Ctrl+C", "Nothing here deploys the site", "Only `site/` is served",
                      "Not for production", "It does not open a browser"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_checklist_covers_both_screens(self):
        heads = re.findall(r"^### (.+)$", doc(), re.M)
        self.assertEqual(heads, ["Desktop", "Mobile", "Accessibility and fallbacks"])

    def test_other_docs_point_here(self):
        for name, link in (("docs/ARCHITECTURE.md", "(PREVIEW.md)"), ("CONTRIBUTING.md", "(docs/PREVIEW.md)")):
            with self.subTest(doc=name):
                self.assertIn(link, read(*name.split("/")))


class ServeCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        '''Start the doc's run line as child process, on free port, and learn which port it got.

        Swaps, and why:
          - `python3` -> this very Python (`sys.executable`), so test use the Python that run the tests.
            Also add `-I` (no user site, no PYTHON* env, no cwd on path, so no stray local module can
            shadow `http.server`) and `-u` (no output buffer, so first line show up at once).
          - port 8000 -> 0, so OS pick a free port and two test runs never fight for 8000.
        Child run with cwd = repo root, same as doc say, so `--directory site` mean the real site/.

        First line `http.server` print is like
        "Serving HTTP on 127.0.0.1 port 54321 (http://127.0.0.1:54321/) ...". Port come from that line.
        Reading is done in a helper thread, because a plain readline() wait forever if child hang.

        Raises AssertionError when child die or stay quiet for START_WAIT_S seconds; child get killed first.
        '''
        argv = [sys.executable, "-I", "-u"] + COMMAND[1:]
        argv[argv.index("8000")] = "0"
        # Child stderr go to temp file, not pipe: full pipe nobody read can freeze child. File get read
        # only when start fail, so failure message show why child die (bad flag, port trouble).
        cls.errors = tempfile.TemporaryFile(mode="w+")
        cls.child = subprocess.Popen(argv, cwd=REPO, stdout=subprocess.PIPE, stderr=cls.errors,
                                     stdin=subprocess.DEVNULL, universal_newlines=True)
        lines = queue.Queue()
        threading.Thread(target=lambda: lines.put(cls.child.stdout.readline()), daemon=True).start()
        try:
            first = lines.get(timeout=START_WAIT_S)
        except queue.Empty:
            first = ""
        found = re.match(r"Serving HTTP on 127\.0\.0\.1 port (\d+) \(http://127\.0\.0\.1:\d+/\)", first)
        if not found:
            # Empty `first` mean child either die (EOF) or stay quiet till START_WAIT_S. Exit code tell which:
            # None mean still alive, so slow start; number mean it die. Ug read stderr text for cause.
            code = cls.child.poll()
            cls.errors.seek(0)
            said = cls.errors.read()[-2000:]
            cls.stop()
            raise AssertionError("preview server did not start: first line {!r}, exit code {!r}, stderr {!r}"
                                 .format(first, code, said))
        cls.base = "http://127.0.0.1:{}".format(found.group(1))
        # Empty ProxyHandler: skip any http_proxy env var, so fetch go straight to loopback, never out.
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.stop()

    @classmethod
    def stop(cls):
        # Ask child to end. Still alive after WAIT_S? Kill hard. Close pipe, so no warning about open file.
        cls.child.terminate()
        try:
            cls.child.wait(timeout=WAIT_S)
        except subprocess.TimeoutExpired:
            cls.child.kill()
            cls.child.wait()
        cls.child.stdout.close()
        cls.errors.close()

    def fetch(self, path):
        '''GET `path` from child server. Give back (status, content type, body bytes).

        Error status (404 and such) come back as plain tuple too, not raised, so checks can look at it.
        Network error (server gone) is NOT caught: it go up and fail the test loud.
        '''
        try:
            with self.opener.open(self.base + path, timeout=WAIT_S) as answer:
                return answer.status, answer.headers.get("Content-Type", ""), answer.read()
        except urllib.error.HTTPError as answer:
            with answer:
                return answer.code, answer.headers.get("Content-Type", ""), answer.read()

    def same_file(self, path, name):
        status, kind, body = self.fetch(path)
        self.assertEqual(status, 200)
        self.assertIn(TYPES[os.path.splitext(name)[1]], kind)
        with open(os.path.join(REPO, "site", name), "rb") as handle:
            self.assertEqual(body, handle.read())

    def test_root_gives_the_page(self):
        self.same_file("/", "index.html")
        self.same_file("/index.html", "index.html")

    def test_every_load_comes_back_whole(self):
        names = local_loads()
        # Page load own style sheet and own script, nothing more. New load? Add its type to TYPES.
        self.assertEqual(sorted(names), ["app.js", "style.css"])
        for name in names:
            with self.subTest(name=name):
                self.same_file("/" + name, name)

    def test_nothing_outside_site(self):
        for path in ("/install.py", "/README.md", "/../install.py", "/%2e%2e/install.py",
                     "/..%2finstall.py", "/skills/caveman-comments/SKILL.md"):
            with self.subTest(path=path):
                status, _kind, body = self.fetch(path)
                self.assertEqual(status, 404)
                self.assertNotIn(b"SPDX", body)

    def test_missing_page_is_404(self):
        self.assertEqual(self.fetch("/no-such-page.html")[0], 404)


if __name__ == "__main__":
    unittest.main()
