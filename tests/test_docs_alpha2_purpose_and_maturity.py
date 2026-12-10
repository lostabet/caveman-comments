# SPDX-License-Identifier: MIT
# Tests for the "purpose and maturity" words in README.md, site/index.html,
# docs/COMPATIBILITY.md and docs/QA_HISTORY.md.
#
# Why this file is here: the project has two musts, thorough true code docs AND funny
# cartoon caveman voice. Alpha is the first stones, not the end. Bots do not all act the
# same yet. These four pages must say all that, in plain words, so no reader thinks the
# voice is a bonus or that "alpha" makes a fail OK.
#
# What the tests hold:
#   - Each page says the big goal, that both musts are musts, that alpha lays the base and
#     work goes on, that bots differ, and that claims follow proof.
#   - Each page also says this does NOT lower a bar, waive a fail, OK the alpha.2 release,
#     or push fixes back. Words that only say "alpha" with no such line would let a fail
#     slide by, so the tests want the "does not" lines by name.
#   - The alpha.2 candidate FAIL is still on record, and the version on README and site is
#     still alpha.1, so no page sneaks in a release.
#   - On the site, the new part sits in the "alpha" section with a plain twin for each cave
#     line, same as the rest of the page.
#
# Needs: Python 3.9+ and its own library. No net, no writes. Ug run this only through the
# project test runner.
import html
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Words every page must hold, after all runs of space are squashed to one. Each is one of the
# five facts the feature asks for. Ug change one here? Change it on all four pages too.
CORE = (
    "consistently thorough, meaningful, technically accurate source-code documentation",
    "entertaining cartoon caveman voice",
    "Both requirements are mandatory",
    "current alpha releases establish the foundation",
    "under active development",
    "varies between agents",
    "demonstrated capabilities",
)

# The "this lowers no bar" lines, page by page. Pages word them a bit different to fit their
# own flow, so each page has its own list. Every list covers the same four things in order:
# no weaker criterion, no waived fail, no alpha.2 release OK, no fixes put off.
NOT_WEAKER = {
    "README.md": (
        "does not weaken any acceptance criterion",
        "does not turn a failed requirement into a pass",
        "does not authorize the release of `0.1.0-alpha.2`",
        "does not put off the work to fix what failed",
    ),
    "docs/COMPATIBILITY.md": (
        "None of this weakens an acceptance criterion",
        "waives a failure",
        "authorizes the `0.1.0-alpha.2` release",
        "defers the work to fix what failed",
    ),
    "docs/QA_HISTORY.md": (
        "It does not weaken any acceptance criterion",
        "It does not waive any failure",
        "It does not authorize the `0.1.0-alpha.2` release",
        "It does not defer corrective work",
    ),
    "site/index.html": (
        "does not lower any acceptance criterion",
        "does not turn a failure into a pass",
        "does not authorize the 0.1.0-alpha.2 release",
        "does not put off the fixes",
    ),
}

# Heading of the new part on each markdown page. The part must exist under this exact name,
# so a rename fails loud and the README anchor link does not go dead.
HEADS = {
    "README.md": "## Purpose and maturity",
    "docs/COMPATIBILITY.md": "### Goal, requirements and maturity",
    "docs/QA_HISTORY.md": "## Project purpose and maturity: how to read these results",
}


def read(name):
    # Give back text of a repo file, path given with `/`.
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    # Squash all runs of space and line breaks to one space, so a phrase split across
    # wrapped lines still matches.
    return " ".join(text.split())


def section(text, head):
    # Text under heading `head` up to the next heading of same or higher rank. Raise if the
    # heading is gone, so a renamed part fails loud and does not pass on empty text.
    level = len(head) - len(head.lstrip("#"))
    start = ("\n" + text).index("\n" + head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def site_section(name):
    # Raw HTML of the `<section aria-labelledby="NAME">` part of the site, up to its close tag.
    # Sections do not nest on this page, so first `</section>` after the start is the end.
    page = read("site/index.html")
    start = page.index('<section aria-labelledby="%s">' % name)
    return page[start:page.index("</section>", start)]


def site_words(raw):
    # Words a reader sees: drop HTML comments and tags, turn `&amp;` and such back into
    # characters, squash space. Comments go first, so words in them never count as page text.
    raw = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)
    return flat(html.unescape(re.sub(r"<[^>]+>", " ", raw))).replace(" ,", ",").replace(" .", ".")


def page_text(name):
    # Text to search for one page. Site gives seen words of the "alpha" part only; markdown
    # pages give the whole file, squashed.
    if name == "site/index.html":
        return site_words(site_section("alpha"))
    return flat(read(name))


class CoreFactsCase(unittest.TestCase):
    def test_every_page_states_every_fact(self):
        for name in NOT_WEAKER:
            text = page_text(name)
            for words in CORE:
                with self.subTest(page=name, words=words):
                    self.assertIn(words, text)

    def test_new_parts_hold_the_facts(self):
        # Facts must live in the new part, not just somewhere far off on the page.
        for name, head in HEADS.items():
            body = flat(section(read(name), head))
            for words in CORE:
                with self.subTest(page=name, words=words):
                    self.assertIn(words, body)

    def test_both_agents_named_for_variance(self):
        # "Bots differ" means nothing without the bots. Each page names the one that passed
        # the voice and the one that failed it.
        for name in NOT_WEAKER:
            text = page_text(name)
            for agent in ("Claude Code", "Codex"):
                with self.subTest(page=name, agent=agent):
                    self.assertIn(agent, text)

    def test_priority_order_is_not_a_way_out(self):
        # The skill ranks the voice fourth. Pages must say that rank is a tie-break, not
        # leave to drop the voice.
        for name, words in (("README.md", "does not make either requirement optional"),
                            ("docs/QA_HISTORY.md", "It is not a ranking of which requirement may be dropped"),
                            ("site/index.html", "it does not make either one optional")):
            with self.subTest(page=name):
                self.assertIn(words, page_text(name))


class NoWeakerBarCase(unittest.TestCase):
    def test_every_page_says_the_bar_holds(self):
        for name, lines in NOT_WEAKER.items():
            text = page_text(name)
            for words in lines:
                with self.subTest(page=name, words=words):
                    self.assertIn(words, text)

    def test_candidate_fail_is_still_on_record(self):
        self.assertIn("Overall acceptance for this candidate: **FAIL**.", read("docs/COMPATIBILITY.md"))
        self.assertIn("Overall acceptance: **FAIL**.", read("docs/QA_HISTORY.md"))
        for name in HEADS:
            with self.subTest(page=name):
                self.assertIn("FAIL", section(read(name), HEADS[name]).upper())

    def test_no_part_claims_a_pass_or_release(self):
        # New parts may say "FAIL" and "does not authorize"; they must never mark a bold
        # **PASS**, say alpha.2 passed, or say alpha.2 is out. A plain "a new test passes"
        # is fine: that tells what must come first, not that it came.
        bad = re.compile(r"\*\*PASS(?:ED)?\*\*|alpha\.2`? (?:is|was) (?:released|published|accepted)"
                         r"|alpha\.2`? passed", re.I)
        for name, head in HEADS.items():
            with self.subTest(page=name):
                self.assertIsNone(bad.search(flat(section(read(name), head))))
        self.assertIsNone(bad.search(page_text("site/index.html")))

    def test_shown_version_is_still_alpha_one(self):
        # This change explains; it does not ship. README and site still show alpha.1.
        self.assertIn("Version `0.1.0-alpha.1`, an early alpha.", read("README.md"))
        self.assertIn("<p class=\"version\">Version <code>0.1.0-alpha.1</code>", read("site/index.html"))


class PlacementCase(unittest.TestCase):
    def test_readme_part_comes_before_documentation_first(self):
        text = read("README.md")
        self.assertLess(text.index("\n## Purpose and maturity\n"), text.index("\n## Documentation first\n"))
        self.assertIn("(#purpose-and-maturity)", text)

    def test_qa_part_is_listed_and_sits_after_phase_13(self):
        text = read("docs/QA_HISTORY.md")
        self.assertIn("(#project-purpose-and-maturity-how-to-read-these-results)", text)
        head = text.index("\n" + HEADS["docs/QA_HISTORY.md"] + "\n")
        self.assertLess(text.index("\n## Phase 13: fresh-session acceptance test"), head)
        self.assertLess(head, text.index("\n## What this history does not show\n"))

    def test_compat_part_is_in_read_this_first(self):
        text = read("docs/COMPATIBILITY.md")
        head = text.index("\n" + HEADS["docs/COMPATIBILITY.md"] + "\n")
        self.assertLess(text.index("\n## Read this first\n"), head)
        self.assertLess(head, text.index("\n## Host and operating system matrix\n"))

    def test_site_part_has_heading_and_twins(self):
        raw = site_section("alpha")
        self.assertIn('<h3 id="goal">Goal and maturity</h3>', raw)
        part = raw[raw.index('<h3 id="goal">'):raw.index("<h3>Known limitations</h3>")]
        plain = re.findall(r'<p class="plain">', part)
        cave = re.findall(r'<p class="cave">', part)
        self.assertEqual(len(plain), 4)
        self.assertEqual(len(plain), len(cave))
        # Each plain line has its cave twin right after it, like the rest of the page.
        classes = re.findall(r'<p class="(plain|cave)">', part)
        self.assertEqual(classes, ["plain", "cave"] * 4)


if __name__ == "__main__":
    unittest.main()
