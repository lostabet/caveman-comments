# SPDX-License-Identifier: MIT
"""Guard the `v0.1.0-alpha.2` issue drafts and the QA fix note.

What this file check, so Ug know what break when test go red:

* Five issue drafts live in `docs/qa/alpha2-issues/`, one per known flaw. Each
  draft must have the parts a fixer need: what wrong, how to make it happen
  again, what should happen, and when it count as done.
* The folder README list every draft, name the `v0.1.0-alpha.2` milestone, and
  give one `gh issue create` line per draft that point at that same draft.
  README must also say plain that the issues are not filed yet, until someone
  file them and write the issue number in the table.
* Every line the drafts quote as proof must really be in the stored test
  output. Comment marks (`*`, `#`, `//`) and line breaks are not part of the
  quote, so test strip them before look.
* Every link to `main` on GitHub in a draft must point at a file or folder that
  is really in this repo. No dead proof.
* `docs/QA_HISTORY.md` must hold the Product Owner's three fixes to how QA is
  judged: a false pass is a fail, the skill turning on is not the product
  working, and the voice must hold steady across runs.
* No new file may leak a mail, a home path, a key, or name of the private work
  rig.

Only Python standard library. No network. Test read files and nothing more.
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = "docs/qa/alpha2-issues"
PAGE = "docs/QA_HISTORY.md"
MILESTONE = "v0.1.0-alpha.2"
DRAFTS = (
    "01-codex-thin-documentation.md",
    "02-ug-misuse.md",
    "03-inconsistent-voice-and-props.md",
    "04-public-install-and-plugin-cache.md",
    "05-website-custom-domain.md",
)
# Each draft need these heads. Without them, fixer no can act on the issue.
NEEDED_HEADS = ("## Summary", "## Steps to reproduce", "## Expected", "## Acceptance criteria",
                "## Limits of this report")
# Labels the issue forms use. Draft labels must come from this list, or `gh` make new stray ones.
LABELS = {"bug", "enhancement", "documentation", "language-quality", "compatibility", "qa", "feedback"}
# Same leak shapes the older history tests use.
LEAKS = {
    "mail": r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}",
    "home path": r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
    "key": r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)",
    "own work rig": r"(?i)\b(?:harness|worktree|headless worker|dispatcher|ralph)",
}
# Proof lines the drafts quote, and the stored file each must be found in.
QUOTES = (
    ("docs/qa/standard-distribution/03-cron_next.py.txt",
     "Ug call next_runs with cron text, a datetime, and run count. Ug run python3 cron_next.py --help for "
     "command-line use."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt",
     "Print each pile of twin files so Ug can look and decide what to smash."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", 'If Ug give none, use "." (current dir).'),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "2 Ug give bad arguments."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt",
     "Output goes to stdout. Warnings go to stderr, so Ug can pipe output clean."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "Help text. Show when Ug ask with --help or give bad args."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "go on but Ug still know something got skipped."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "group count and bytes Ug could free by keeping only"),
    ("docs/qa/standard-distribution/01-dupfind.js.txt",
     "if Ug point straight at symlink to dir, Ug clearly want that dir."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "Ug use --min-size 1"),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "Ug beware."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "If Ug want speed, Ug add small worker pool here."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "Ug run on quiet dirs for trust-worthy answer."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "dupfind.js — find twin files in cave."),
    ("docs/qa/standard-distribution/01-dupfind.js.txt", "One bad rock no stop whole hunt."),
    ("docs/qa/alpha-acceptance/01-intervals.py.txt",
     "Default work day window used by the command line tool when Ug no give"),
    ("docs/qa/alpha-acceptance/03-hexdump.c.txt", "This small tool show bytes of a file as hex, so Ug can see what is"),
    ("docs/qa/alpha-acceptance/03-hexdump.c.txt", "hexdump, so Ug can see the total byte count at a glance."),
    ("docs/qa/alpha-acceptance/02-RomanNumerals.java.txt",
     "so Ug no need to add new rule by hand if Ug find new bad string."),
    ("docs/qa/alpha-acceptance/02-RomanNumerals.java.txt",
     "RomanNumerals: rock that turn plain number into Roman mark"),
    ("docs/qa/documentation-first/01-rotate_backups.sh.txt", "WHAT THIS ROCK DO:"),
    ("docs/qa/documentation-first/03-semver.py.txt", "No outside rocks needed."),
)
# Link to a file on `main`. Group 1 is the path inside the repo.
MAIN_LINK = re.compile(r"https://github\.com/lostabet/caveman-comments/(?:blob|tree)/main/([^)\s#]+)")


def read(name):
    """Give back the whole text of repo file `name` (slash path)."""
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    """Squash all runs of space and line break to one space, so wrap no matter."""
    return " ".join(text.split())


def bare(text):
    """Strip comment marks from line starts, then squash space.

    Stored outputs are source files, so quotes there sit behind `*`, `#`, `//`
    or `/*`. Drafts quote the words only. This make both sides the same shape.
    """
    lines = (re.sub(r"^\s*(?:/\*\*?|\*|#|//)\s?", "", line) for line in text.splitlines())
    return flat(" ".join(lines))


def section(text, head):
    """Give back the part of `text` from `head` up to the next head of same level."""
    start = text.index(head)
    rest = text[start + len(head):]
    found = re.search(r"^## ", rest, re.M)
    return head + (rest[:found.start()] if found else rest)


class DraftCase(unittest.TestCase):
    def test_folder_holds_just_the_drafts_and_readme(self):
        self.assertEqual(sorted(os.listdir(os.path.join(REPO, *FOLDER.split("/")))),
                         sorted(DRAFTS + ("README.md",)))

    def test_each_draft_has_the_parts_a_fixer_needs(self):
        for name in DRAFTS:
            text = read(FOLDER + "/" + name)
            for head in NEEDED_HEADS:
                with self.subTest(draft=name, head=head):
                    self.assertIn("\n" + head + "\n", "\n" + text)
            with self.subTest(draft=name, part="evidence"):
                self.assertTrue("## Evidence" in text or "## What is in the repository" in text)

    def test_each_draft_names_its_flaw(self):
        # Words each draft must hold, so the five asked-for flaws are all there and none got swapped.
        needs = {
            "01-codex-thin-documentation.md": ("cron_next.py", "Codex", "documentation-first", "Product Owner"),
            "02-ug-misuse.md": ("8 of 12", "dupfind.js", "4 of 21", "| 21 | 17 | **4** |", "| 12 | 4 | **8** |"),
            "03-inconsistent-voice-and-props.md": ("props", "consistent", "Creative Director", "agents"),
            "04-public-install-and-plugin-cache.md": ("no GitHub credentials", "plugin cache", '"source": "./"',
                                                      "uninstall"),
            "05-website-custom-domain.md": ("caveman-comments.lostabet.dev", "site/CNAME", "DNS", "GitHub Pages"),
        }
        for name, words in needs.items():
            text = flat(read(FOLDER + "/" + name))
            for word in words:
                with self.subTest(draft=name, word=word):
                    self.assertIn(word, text)

    def test_quoted_proof_is_really_stored(self):
        drafts = flat(" ".join(read(FOLDER + "/" + name) for name in DRAFTS))
        for source, quote in QUOTES:
            with self.subTest(source=source, quote=quote):
                self.assertIn(quote, bare(read(source)))
                # Quote must also be in a draft, else this list drift from what drafts say.
                self.assertIn(flat(quote), drafts)

    def test_main_links_land(self):
        for name in DRAFTS:
            for path in MAIN_LINK.findall(read(FOLDER + "/" + name)):
                with self.subTest(draft=name, path=path):
                    self.assertTrue(os.path.exists(os.path.join(REPO, *path.rstrip("/").split("/"))), path)

    def test_no_relative_links_in_bodies(self):
        # Issue bodies get pasted into GitHub, where `../` links go nowhere.
        for name in DRAFTS:
            with self.subTest(draft=name):
                self.assertIsNone(re.search(r"\]\((?!https://)", read(FOLDER + "/" + name)))


class ReadMeCase(unittest.TestCase):
    def setUp(self):
        self.text = read(FOLDER + "/README.md")

    def test_table_lists_each_draft_once_with_honest_status(self):
        rows = [line for line in self.text.splitlines() if line.startswith("| ") and ".md](" in line]
        self.assertEqual([re.search(r"\]\(([^)]+)\)", row).group(1) for row in rows], list(DRAFTS))
        for row in rows:
            cells = [cell.strip() for cell in row.strip("|").split("|")]
            with self.subTest(row=cells[0]):
                self.assertEqual(len(cells), 5)
                self.assertRegex(cells[4], r"^(?:not filed|#\d+)$")
                self.assertTrue({label.strip(" `") for label in cells[3].split(",")} <= LABELS)

    def test_not_filed_is_said_while_any_row_is_unfiled(self):
        if "| not filed |" in self.text:
            self.assertIn("not yet filed", self.text)

    def test_one_create_line_per_draft_with_milestone(self):
        lines = [line for line in self.text.splitlines() if line.startswith("gh issue create")]
        self.assertEqual(len(lines), len(DRAFTS))
        for line, name in zip(lines, DRAFTS):
            with self.subTest(draft=name):
                self.assertIn("--milestone " + MILESTONE, line)
                self.assertIn("--body-file " + FOLDER + "/" + name, line)
                self.assertIn("-R lostabet/caveman-comments", line)
                self.assertTrue(set(re.findall(r"--label (\S+)", line)) <= LABELS)

    def test_milestone_is_made_first(self):
        made = self.text.index("milestones -f title=" + MILESTONE)
        self.assertLess(made, self.text.index("gh issue create"))

    def test_links_back_to_qa_page(self):
        self.assertIn("](../../QA_HISTORY.md#phase-12-product-owner-qa-process-correction)", self.text)


class QaPageCase(unittest.TestCase):
    def setUp(self):
        self.raw = section(read(PAGE), "## Phase 12: Product Owner QA process correction")
        self.part = flat(self.raw)

    def test_three_corrections(self):
        for words in ("### 1. False-positive acceptance classification", "### 2. Activation is not product behaviour",
                      "### 3. Consistency is a requirement", "Only the Product Owner decides acceptance",
                      "the task fails", "It is not acceptance", "One good session is not a pass"):
            with self.subTest(words=words):
                self.assertIn(words, self.part)

    def test_names_the_failed_tasks_and_counts(self):
        for words in ("skills-cli-live-acceptance", "unfamiliar-live-acceptance", "4 of 21", "8 of 12",
                      "cron_next.py", "Gemini CLI not verified"):
            with self.subTest(words=words):
                self.assertIn(words, self.part)

    def test_lists_five_issues_and_says_not_filed(self):
        self.assertIn("](qa/alpha2-issues/README.md)", self.part)
        self.assertIn(MILESTONE, self.part)
        # While any draft is not filed, page must say so. Once all are filed, the note may go.
        if "| not filed |" in read(FOLDER + "/README.md"):
            self.assertIn("not yet filed on GitHub", self.part)
        issues = self.raw.split("### Issues for `v0.1.0-alpha.2`")[1]
        self.assertEqual(re.findall(r"(?m)^(\d)\. ", issues), ["1", "2", "3", "4", "5"])

    def test_contents_lists_the_part(self):
        self.assertIn("](#phase-12-product-owner-qa-process-correction)", read(PAGE))

    def test_comes_before_the_gaps_part(self):
        text = read(PAGE)
        self.assertLess(text.index("## Phase 12: Product Owner QA process correction"),
                        text.index("## What this history does not show"))


class LeakCase(unittest.TestCase):
    def test_no_leaks(self):
        names = [FOLDER + "/" + name for name in DRAFTS + ("README.md",)]
        names += [PAGE, "changes/alpha2-github-issues-milestone.md"]
        for name in names:
            for kind, shape in LEAKS.items():
                with self.subTest(doc=name, kind=kind):
                    self.assertIsNone(re.search(shape, read(name)))


if __name__ == "__main__":
    unittest.main()
