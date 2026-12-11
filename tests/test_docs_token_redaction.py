# SPDX-License-Identifier: MIT
# Token sums must be gone from docs, site, change notes and ship notes. Fix note must stay.
import os
import re
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = "DEVELOPMENT_HISTORY.md"
NOTE = ("**Editorial correction:** A humorous remark by the Product Owner was mistakenly interpreted by the AI team "
        "as a formal documentation requirement. The resulting token consumption statistics have been redacted.")
# Made by the tool from change notes and the plan. Not ours to edit, so skip.
MADE = {"CHANGELOG.md", "docs/FEATURES.md"}
FIGURES = {
    "millions": r"\b\d+(?:\.\d+)?\s?(?:M|million|billion)\b",
    "big comma number": r"\b\d{1,3}(?:,\d{3}){2,}\b",
    "counter name": r"(?i)\bponytail\b",
    "counter run": r"\d\s*(?:M\s*)?->\s*\d",
    "typed tokens": r"(?i)\d[\d,.]*\s*(?:M\s+|million\s+)?(?:input|output|cached|uncached)\s+tokens?\b",
    "cache reads": r"(?i)\d[\d,.]*\s*(?:M\s+|million\s+)?cache reads\b|\bcache reads\b[^.]{0,20}\d",
    "step count": r"(?i)\bacross \d+ steps\b",
    "use with a sum": r"(?i)\btoken (?:consumption|usage|count)\b[^.]{0,80}\d",
}


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(name):
    return " ".join(read(name).split())


def scanned():
    names = [n for n in os.listdir(REPO) if n.endswith(".md")]
    for top in ("docs", "changes", "site"):
        for root, _dirs, files in os.walk(os.path.join(REPO, top)):
            for leaf in files:
                if leaf.endswith((".md", ".html", ".css", ".txt")):
                    names.append(os.path.relpath(os.path.join(root, leaf), REPO).replace(os.sep, "/"))
    skip = MADE | local_only()
    # Files under docs/qa/**/project/ are program agent wrote, kept word for word as proof. Real code
    # there can hold arrow like "53 -> 1". Edit it and proof go bad, so scan skip it. Ug no widen this skip.
    return sorted(n for n in names if n not in skip and not (n.startswith("docs/qa/") and "/project/" in n))


def local_only():
    # Files git ignore stay on this one machine and never ship, so scan must skip them.
    # No git here (like a plain zip copy)? Then nothing is skipped.
    try:
        out = subprocess.run(["git", "ls-files", "--others", "--ignored", "--exclude-standard"], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return set()
    return set(out.splitlines())


class NoteCase(unittest.TestCase):
    def test_note_is_in_history(self):
        self.assertIn(NOTE, flat(HISTORY))

    def test_note_has_a_home(self):
        text = read(HISTORY)
        self.assertIn("### Token consumption\n\n" + NOTE, text)
        self.assertEqual(text.count("**Editorial correction:**"), 1)

    def test_old_cost_part_gone(self):
        text = flat(HISTORY)
        for words in ("On cost: three different things", "Observed Claude counter readings",
                      "Measured Antigravity transcript usage", "ChatGPT usage: unavailable"):
            with self.subTest(words=words):
                self.assertNotIn(words, text)


class FigureCase(unittest.TestCase):
    def test_scan_covers_what_it_must(self):
        names = scanned()
        for name in (HISTORY, "README.md", "docs/QA_HISTORY.md", "site/index.html", "changes/qa-history.md",
                     "changes/token-history-update.md", "changes/docs-history-complete.md",
                     "changes/docs-token-redaction.md"):
            with self.subTest(name=name):
                self.assertIn(name, names)

    def test_no_figures_left(self):
        for name in scanned():
            text = flat(name)
            for kind, shape in FIGURES.items():
                with self.subTest(doc=name, kind=kind):
                    found = re.search(shape, text)
                    self.assertIsNone(found, found and found.group(0))

    def test_release_notes_have_no_figures(self):
        top = os.path.join(REPO, "docs", "releases")
        if not os.path.isdir(top):
            self.skipTest("no release notes yet")
        for root, _dirs, files in os.walk(top):
            for leaf in files:
                name = os.path.relpath(os.path.join(root, leaf), REPO).replace(os.sep, "/")
                for kind, shape in FIGURES.items():
                    with self.subTest(doc=name, kind=kind):
                        self.assertIsNone(re.search(shape, flat(name)))


class KeptCase(unittest.TestCase):
    def test_history_stays_whole(self):
        text = flat(HISTORY)
        for words in ("That makes 28 roles in all", "CFO & Sole Financier", "AI Training and Development Manager",
                      "Technical Documentation Standards Officer", "What Nate contributed",
                      "An engineering documentation standard", "Three AIs and one human",
                      "Rubber-stamping, probation and remedial QA training", "Why a human had to do this",
                      "The titles are a joke."):
            with self.subTest(words=words):
                self.assertIn(words, text)
        self.assertEqual(len(re.findall(r"^\d+\. \*\*", read(HISTORY).split("### What Nate contributed")[1]
                                        .split("###")[0], re.M)), 14)


class HomePathCase(unittest.TestCase):
    # Test proof under docs/qa go out to whole world. A path through a home folder tell world whose box made it,
    # so no such path may sit in any proof file, of any kind. Ug: swap path for <home> before you save proof.
    def test_no_home_paths_in_qa_proof(self):
        top = os.path.join(REPO, "docs", "qa")
        seen = 0
        for root, _dirs, files in os.walk(top):
            for leaf in files:
                name = os.path.relpath(os.path.join(root, leaf), REPO).replace(os.sep, "/")
                # Read bytes and turn bad ones to marks, so odd files still get looked at, not skipped.
                with open(os.path.join(root, leaf), "rb") as handle:
                    text = handle.read().decode("utf-8", errors="replace")
                seen += 1
                with self.subTest(doc=name):
                    found = re.search(r"/home/", text)
                    self.assertIsNone(found, found and text[max(0, found.start() - 40):found.end() + 40])
        # No files seen mean walk look in wrong cave. That not count as clean.
        self.assertGreater(seen, 0)


if __name__ == "__main__":
    unittest.main()
