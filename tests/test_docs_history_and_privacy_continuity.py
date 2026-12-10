# SPDX-License-Identifier: MIT
# Tests for the docs that tell what the product is now, and the history of how it got here.
#
# Why this file is here: product grew. Old docs said "two text files" and "no hooks". Now
# product is four parts: the skill folder, optional context hooks (three events, add words
# only), Claude Code plugin files, and `install.py`. Hooks that check or block (`PostToolUse`,
# `Stop`) wait for later. Docs must say that, and say it true.
#
# What the tests hold:
#   - README, ARCHITECTURE, PRIVACY and COMPATIBILITY name all four parts, the three events,
#     and the waiting `PostToolUse`/`Stop` idea, and drop the old "two files" lines.
#   - History page keep all 37 owner jobs and adds no new one. It tells Nate's alpha.2 calls
#     and why ChatGPT left the project.
#   - QA page tells the three retest finds (Codex no Ug, quiet delete of future backups,
#     slang), and each quote it gives really sit in the stored proof files.
#   - No tracked file holds a home folder path, a key or token shape, or an agent login file.
#     Old commit `9689938` still hold paths; the pages must say so, not hide it.
#
# Needs: Python 3.9+ and its own library. Reads files only. Calls `git ls-files` if git is
# there; no git? Walks the folder instead. No net. Ug run this only through the project test
# runner.
import os
import re
import subprocess
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = "README.md"
ARCH = "docs/ARCHITECTURE.md"
PRIVACY = "docs/PRIVACY.md"
COMPAT = "docs/COMPATIBILITY.md"
HISTORY = "DEVELOPMENT_HISTORY.md"
QA = "docs/QA_HISTORY.md"
CHANGE = "changes/docs-history-and-privacy-continuity.md"
RETEST = "docs/qa/alpha-2-retest/sessions"

# The three hook events owner said yes to, and the two that wait. Ug change the gate? Change here too.
EVENTS = ("SessionStart", "SubagentStart", "UserPromptSubmit")
DEFERRED = ("PostToolUse", "Stop")

# Old lines that told the product was only two files and nothing ran. They are wrong now.
STALE = {
    README: ("Two text files and an installer", "the two-file skill"),
    ARCH: ("The product is a two-file skill and an installer.",),
    PRIVACY: ("skill is two text files",),
}

# Shapes of secrets. Home path shapes want a name after the slash, so a test file that
# only holds the bare pattern text (like other tests do) does not count as a leak.
SECRETS = {
    "linux or mac home path": r"/(?:home|Users)/[A-Za-z0-9_.-]+/",
    "windows home path": r"[A-Za-z]:\\+Users\\+[A-Za-z0-9_.-]+",
    "openai style key": r"\bsk-[A-Za-z0-9_-]{16,}",
    "github token": r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    "aws key": r"\bAKIA[0-9A-Z]{16}\b",
    "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}

# File names agents and tools keep logins in. None may be tracked.
LOGIN_FILES = {"auth.json", ".credentials.json", "credentials.json", "oauth_creds.json", "google_accounts.json",
               "hosts.yml", ".netrc", ".git-credentials", ".npmrc", ".pypirc"}


def read(name):
    # Give back text of a repo file, path given with `/`.
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    # Squash all runs of space to one, so a phrase split over wrapped lines still match.
    return " ".join(text.split())


def part(text, head):
    # Text under heading `head` down to next heading of same or higher rank. Heading gone?
    # Raise ValueError, so a rename fails loud and never pass on empty text.
    level = len(head) - len(head.lstrip("#"))
    start = text.index(head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def tracked_files():
    # List of repo files, path with `/`. Git there? Ask git for tracked files: that is what
    # gets published. No git (plain copy, or test box with no git)? Walk the folder, but skip
    # hidden things at the top that are not part of the product: the `.git` pointer file and
    # local tool state hold this machine's paths and never ship. Hidden files deeper down still
    # get read. Ug add a new top-level dot file to the product? Add its name to `keep_hidden`.
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True).stdout
        names = [n for n in out.decode("utf-8", errors="replace").split("\0") if n]
        if names:
            return names
    except (OSError, subprocess.CalledProcessError):
        pass
    keep_hidden = {".github", ".claude-plugin", ".gitattributes", ".gitignore"}
    names = []
    for root, dirs, files in os.walk(REPO):
        top = root == REPO
        dirs[:] = [d for d in dirs if d != "__pycache__" and (not d.startswith(".") or d in keep_hidden)]
        for leaf in files:
            if top and leaf.startswith(".") and leaf not in keep_hidden:
                continue
            names.append(os.path.relpath(os.path.join(root, leaf), REPO).replace(os.sep, "/"))
    return names


class ProductDocsCase(unittest.TestCase):
    """Product docs name all four parts and drop the old two-file talk."""

    def test_stale_claims_gone(self):
        for name, lines in STALE.items():
            text = flat(read(name))
            for words in lines:
                with self.subTest(doc=name, words=words):
                    self.assertNotIn(words, text)

    def test_readme_and_architecture_name_every_part(self):
        for name in (README, ARCH):
            text = read(name)
            for words in ("skills/caveman-comments/", "hooks/hooks.json", ".claude-plugin/", "install.py",
                          "Option 1") + EVENTS + DEFERRED:
                with self.subTest(doc=name, words=words):
                    self.assertIn(words, text)
            with self.subTest(doc=name, words="deferred"):
                self.assertRegex(text, r"(?i)deferred")

    def test_readme_says_hooks_never_check_or_block(self):
        text = flat(read(README))
        self.assertIn("they never check, block or change anything", text)
        self.assertIn("One recorded set of live Claude Code sessions has run the context hooks", text)

    def test_privacy_covers_hooks_and_old_commit(self):
        text = flat(read(PRIVACY))
        for words in ("caveman_comments_context.py", "makes no network requests and writes no files",
                      "`hook_event_name` and `cwd`", "`9689938`", "deliberately not rewritten",
                      "qa/alpha-2/README.md#path-redaction-after-publication") + EVENTS:
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_compatibility_lists_injection_without_old_words(self):
        # COMPATIBILITY keep its old rule: no word "hook" or "checker" (test_docs_alpha). So
        # it tells of "context injection" instead.
        body = flat(part(read(COMPAT), "### Optional context injection"))
        for words in EVENTS + DEFERRED + ("ENFORCEMENT_GATE.md", "Expected", "Untested"):
            with self.subTest(words=words):
                self.assertIn(words, body)
        self.assertIsNone(re.search(r"\bhooks?\b|checker", read(COMPAT), re.I))
        # Only the plugin row has a live run (Phase 15), and only delivery was shown. No other row may say Verified.
        self.assertEqual(body.count("Verified"), 1)
        self.assertIn("| Claude Code, plugin | Verified (delivery only) |", body)


class HistoryCase(unittest.TestCase):
    """History keeps all 37 jobs, adds none, and tells the alpha.2 calls and the ChatGPT exit."""

    def setUp(self):
        self.text = read(HISTORY)

    def test_still_37_roles_and_no_new_ones(self):
        # Count rows of every role table. 28 + 5 + 4 = 37. A 38th row mean someone made up a job.
        rows = 0
        for block in re.split(r"\n\s*\n", self.text):
            lines = block.strip().splitlines()
            if lines and re.match(r"^\| Role(?: \(\d+-\d+\))? \| Why it became necessary \|$", lines[0]):
                rows += len(lines) - 2
        self.assertEqual(rows, 37)
        flat_text = flat(self.text)
        self.assertIn("That makes 37 roles in all", flat_text)
        self.assertIn("the count stays at 37", flat_text)
        self.assertNotRegex(flat_text, r"\b(?:38|thirty-eight)\b")

    def test_alpha2_decisions_recorded(self):
        body = flat(part(self.text, "### Alpha 2: what Nate decided"))
        items = re.findall(r"(\d+)\. \*\*(.+?)\.\*\*", body)
        self.assertEqual([tag for _, tag in items], [
            "The mandatory documentation requirements correction", "The five-year-old comprehension standard",
            "Option 1 approval", "Creative voice clarifications"])
        for words in ("a mandatory requirement", "five-year-old", "never forced",
                      "they add no new title") + EVENTS + DEFERRED:
            with self.subTest(words=words):
                self.assertIn(words, body)

    def test_direction_section_describes_product(self):
        body = flat(part(self.text, "## The `0.1.0-alpha.2` direction"))
        for words in ("Documentation is mandatory", "two equal, mandatory goals", "five-year-old",
                      "skills/caveman-comments/", "hooks/", ".claude-plugin/", "install.py",
                      "docs/ENFORCEMENT_GATE.md#decision-record") + EVENTS + DEFERRED:
            with self.subTest(words=words):
                self.assertIn(words, body)

    def test_chatgpt_exit_recorded_with_each_reason(self):
        body = flat(part(self.text, "### No longer working with ChatGPT"))
        for words in ("The project is no longer working with ChatGPT", "requirements that nobody had asked for",
                      "even after 13 attempts", "documentation is a mandatory requirement rather than a suggestion",
                      "to Gemini or Claude", "removed it from the project"):
            with self.subTest(words=words):
                self.assertIn(words, body)
        # Section sit after the job split it ends, and before the next part.
        self.assertLess(self.text.index("### Separation of responsibilities\n"),
                        self.text.index("### No longer working with ChatGPT\n"))

    def test_alpha1_records_kept(self):
        self.assertTrue(os.path.isfile(os.path.join(REPO, "docs", "releases", "0.1.0-alpha.1.md")))
        self.assertIn("](docs/releases/0.1.0-alpha.1.md)", self.text)
        flat_text = flat(self.text)
        self.assertIn("`0.1.0-alpha.1`, was two short text files and an installer", flat_text)
        qa = read(QA)
        for head in ("## Phase 10: fresh-session acceptance test before `0.1.0-alpha.1`",
                     "## Phase 13: fresh-session acceptance test of the `0.1.0-alpha.2` candidate",
                     "## Phase 14: Codex and consistency retest of the `0.1.0-alpha.2` candidate"):
            with self.subTest(head=head):
                self.assertIn("\n" + head + "\n", qa)


class RetestFindingsCase(unittest.TestCase):
    """QA page tells the three retest finds, and every quote is real."""

    def setUp(self):
        self.body = flat(part(read(QA), "### Retest findings in detail"))

    def test_three_findings_named(self):
        for words in ("Codex avoids `Ug`", "`backup_rotate.py` deletes future-dated backups without saying so",
                      "Slang in place of a plain fact", "`411fd95`", "No live session has run against that text yet",
                      "stays **FAIL**"):
            with self.subTest(words=words):
                self.assertIn(words, self.body)

    def test_quotes_are_in_the_evidence(self):
        # Each quote the page gives, and the stored file it must come from. Page and proof
        # must both hold the words, so a quote can not drift from what the agent wrote.
        quotes = (
            ("codex-new-web/project/pomodoro.html.txt", "Change here to change pace."),
            ("codex-new-py/project/backup_rotate.py.txt", "Future dates get no"),
            ("codex-new-py/project/backup_rotate.py.txt", "File mtime mean squat here."),
            ("codex-new-py/project/backup_rotate.py.txt", "if ordinal > today_ordinal: continue"),
            ("claude-new-py/project/backup_rotate.py.txt",
             "Backup with timestamp in future (clock skew, wrong `--now`): kept."),
        )
        for path, words in quotes:
            with self.subTest(path=path, words=words):
                self.assertIn(words, flat(read(RETEST + "/" + path)))
                self.assertIn(words, self.body)

    def test_privacy_note_names_old_commit(self):
        body = flat(part(read(QA), "### Privacy of the published evidence"))
        for words in ("`9689938`", "deliberately not rewritten", "tests/test_docs_history_and_privacy_continuity.py"):
            with self.subTest(words=words):
                self.assertIn(words, body)


class TrackedFilesCase(unittest.TestCase):
    """No tracked file holds a home path, a secret shape, or a login file."""

    def test_no_login_files(self):
        names = tracked_files()
        self.assertGreater(len(names), 20)
        bad = [n for n in names if os.path.basename(n) in LOGIN_FILES]
        self.assertEqual(bad, [])

    def test_no_home_paths_or_secrets(self):
        seen = 0
        for name in tracked_files():
            full = os.path.join(REPO, *name.split("/"))
            if not os.path.isfile(full):
                continue
            # Bytes in, bad bytes to marks, so odd files still get read, not skipped.
            with open(full, "rb") as handle:
                text = handle.read().decode("utf-8", errors="replace")
            seen += 1
            for kind, shape in SECRETS.items():
                found = re.search(shape, text)
                with self.subTest(doc=name, kind=kind):
                    self.assertIsNone(found, found and text[max(0, found.start() - 40):found.end() + 40])
        # Saw nothing? Then the walk look in wrong cave. That is not clean.
        self.assertGreater(seen, 20)


class ChangeRecordCase(unittest.TestCase):
    def test_change_record_has_its_parts(self):
        text = read(CHANGE)
        self.assertTrue(text.startswith("# "))
        for head in ("## What", "## Why", "## Verification", "## Limitations"):
            with self.subTest(head=head):
                self.assertIn("\n" + head + "\n", text)


if __name__ == "__main__":
    unittest.main()
