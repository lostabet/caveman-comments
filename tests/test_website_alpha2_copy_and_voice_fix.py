# SPDX-License-Identifier: MIT
"""Check web page words after the alpha.2 copy and voice fix.

Why this file live: old page said "two text files, nothing checks", like that was the whole product. Real
product is bigger: bot MUST write thorough code docs while it code, in funny cartoon Caveman talk a kid can
read, and built-in context-injection hooks say the rules again by self in Claude Code. Page must say that
goal, AND say plain that today is early alpha, so goal no read like promise. Also the "Caveman" knob words
must sound like a funny cartoon Caveman, not just plain English with small words. Also page must thank Pony,
in Nate's own words, and keep every way to install.

What this file guards, part by part:
  - OldFramingCase: old "two text files... nothing checks" lines are gone, in both voices.
  - WhatItIsCase: first part of page say goal, hooks, and alpha truth, in that order, with right words.
  - HooksCase: hook names on page match hooks/hooks.json, `--hooks` is real in install.py, and page never
    say a hook block or check work.
  - CreditCase: thank-you line hold Nate's words letter for letter.
  - DistributionCase: every install way still on page: npx, user-wide, plug-in, install.py, by hand, no net.
  - VoiceCase: each cave line differ from its plain twin, sound like Caveman (short sentences, Caveman name,
    some cries), and never use Ug as the one who talk.

Needs: Python 3.9+ standard library and the repo files. Read only, no write, no network.
Fail here means site/index.html lost a fact this feature put in, or the cave voice slid back to plain English.
Ug change page words on purpose? Change the matching string here in the same commit.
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

NPX = "npx skills add lostabet/caveman-comments"
# Nate's thank-you words. Letter for letter, odd grammar and all: the caveman talk IS the joke.
# Ug no "fix" it here or on page.
CREDIT = "Pony, caveman see pony, caveman like pony, caveman steal pony, go use pony"
# Lines from the old page. Each one framed product as "just two files, nothing checks". All must be gone.
OLD_LINES = (
    "It is two text files and an installer",
    "Nothing checks or rewrites what your agent writes",
    "Two text files and a thing that puts them in place",
    "No word cop",
    "Skill for code bots. Bot writes code notes like blunt cave man.",
)
# Old cave lines that were only plain English with small words. Gone now, swapped for Caveman character.
OLD_FLAT_CAVE = (
    "This cave man is made up, like in a strip.",
    "Notes are part of the job, not a gift.",
    "We say only what tests show.",
    "We do not say it works on all bots.",
    "Put-in tool does not call out. Your bot may.",
)
# Ug used as the one who talk or do. Ug is only the reader being told what to do, so these shapes are wrong.
UG_AS_NARRATOR = re.compile(r"\bUg (?:make|made|try|tried|say|said|think|want|know|add|added|write|wrote)\b")
# Slang a small kid (or reader with other first language) no can decode. SKILL.md ban these in notes; page
# cave talk follow same rule.
SLANG = ("mean squat", "ballpark", "kosher", "nuke", "no-op city", "meh")


def words(node):
    # Seen text of a node, all space runs squashed to one space.
    return " ".join(node.text().split())


def kids(node):
    # Only tag kids, no loose text.
    return [kid for kid in node.kids if isinstance(kid, Node)]


def section(name):
    # The one <section> whose aria-labelledby is `name`. More or less than one? Fail loud.
    found = [s for s in page().find("section") if s.attrs.get("aria-labelledby") == name]
    assert len(found) == 1, name
    return found[0]


def pairs():
    '''Give back list of (plain text, cave text) twins, in page order.

    Page rule: each class="plain" node sit right before its class="cave" twin, same parent.
    tests/test_website.py already check that rule, so here just walk and pair up.
    '''
    out = []
    for node in page().walk():
        row = kids(node)
        for at, kid in enumerate(row[:-1]):
            if "plain" in kid.classes() and "cave" in row[at + 1].classes():
                out.append((words(kid), words(row[at + 1])))
    return out


def per_sentence(text):
    '''Mean words per sentence in `text`. Sentence end at ".", "!" or "?" with space or end after.

    Used to show cave talk is short and blunt next to plain talk. Rough count: "e.g." or a dotted file name
    can split one sentence in two. Same rough rule hit both voices, so compare is still fair.
    '''
    parts = [p for p in re.split(r"[.!?](?:\s+|$)", text) if p.strip()]
    return sum(len(p.split()) for p in parts) / len(parts)


class OldFramingCase(unittest.TestCase):
    def test_old_lines_gone(self):
        text = words(page())
        for line in OLD_LINES + OLD_FLAT_CAVE:
            with self.subTest(line=line):
                self.assertNotIn(line, text)


class WhatItIsCase(unittest.TestCase):
    def setUp(self):
        self.plain = [words(p) for p in section("what").find("p", "plain")]

    def test_goal_hooks_then_maturity(self):
        # First three plain lines, in this order: goal, hooks, alpha truth. Order matter: truth come right
        # after goal, so nobody read goal as done deal.
        goal, hooks, now = self.plain[:3]
        for part in ("thorough source-code documentation a mandatory part of coding",
                     "While your agent writes or changes code", "entertaining cartoon caveman",
                     "simple enough for a child to read"):
            with self.subTest(part=part):
                self.assertIn(part, goal)
        for part in ("Context-injection hooks are built in", "In Claude Code they are active automatically",
                     "They never block a prompt, grade a comment or edit a file"):
            with self.subTest(part=part):
                self.assertIn(part, hooks)
        for part in ("That is the intended product. Today it is an early alpha.",
                     "results vary between agents, models and sessions",
                     "only Claude Code and Codex have live tests of the skill",
                     "the hooks have had one recorded live test, in Claude Code"):
            with self.subTest(part=part):
                self.assertIn(part, now)

    def test_maturity_links_to_alpha_part(self):
        links = [a.attrs["href"] for a in section("what").find("a")]
        # Both voices point to the alpha part.
        self.assertGreaterEqual(links.count("#alpha"), 2)

    def test_alpha_part_says_hooks_tried_once(self):
        text = words(section("alpha"))
        self.assertIn("The context-injection hooks had one later recorded live test in Claude Code: they delivered the rules, "
                      "and the output matched the sessions without hooks", text)


class HooksCase(unittest.TestCase):
    def test_events_match_hooks_file(self):
        with open(os.path.join(REPO, "hooks", "hooks.json"), encoding="utf-8") as handle:
            events = set(json.load(handle)["hooks"])
        self.assertEqual(events, {"SessionStart", "SubagentStart", "UserPromptSubmit"})
        part = section("what")
        for voice in ("plain", "cave"):
            shown = {c.text() for p in part.find("p", voice) for c in p.find("code")}
            with self.subTest(voice=voice):
                self.assertTrue(events <= shown, events - shown)

    def test_hooks_flag_is_real_and_claude_only(self):
        source = read("install.py")
        self.assertIn('"--hooks"', source)
        self.assertIn("--hooks works only with --agent claude", source)
        text = words(page())
        self.assertIn("install.py --agent claude --hooks", text)
        self.assertIn("It works only with --agent claude and is off unless you ask for it.", text)

    def test_says_who_gets_hooks(self):
        text = words(page())
        for part in ("The plugin includes the built-in context-injection hooks, active automatically while the "
                     "plugin is enabled.",
                     "This way installs the skill only, not the hooks.",
                     "Codex users add the hooks by hand", "Other agents have no hooks"):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_never_says_hooks_block(self):
        # Owner pushed off any hook that block or check work. Page must not hint it exists.
        text = words(page()).lower()
        for word in ("posttooluse", "pretooluse", "hooks block", "hooks check", "hooks enforce",
                     "hook blocks", "hook checks"):
            with self.subTest(word=word):
                self.assertNotIn(word, text)


class CreditCase(unittest.TestCase):
    def test_credit_in_footer_with_exact_words(self):
        foot = page().find("footer")
        self.assertEqual(len(foot), 1)
        text = words(foot[0])
        self.assertIn("“" + CREDIT + ".”", text)
        self.assertIn("In Nate’s words", text)
        self.assertIn("take inspiration from Pony", text)

    def test_credit_shows_once(self):
        # One thank-you line, not sprinkled all over.
        self.assertEqual(words(page()).count(CREDIT), 1)


class DistributionCase(unittest.TestCase):
    def test_every_way_still_shown(self):
        text = words(page())
        for part in (NPX, "/plugin marketplace add lostabet/caveman-comments",
                     "/plugin install caveman-comments@caveman-comments", "Manual install", "Offline",
                     "install.py (optional)", "A specific version", "git clone",
                     "By default the skill is installed for your user account, so it applies to every project."):
            with self.subTest(part=part):
                self.assertIn(part, text)
        self.assertEqual([c.text() for c in page().find("code", "npx")], [NPX])


class VoiceCase(unittest.TestCase):
    def setUp(self):
        self.pairs = pairs()

    def test_every_twin_differs(self):
        self.assertGreater(len(self.pairs), 50)
        for plain, cave in self.pairs:
            with self.subTest(plain=plain[:60]):
                self.assertNotEqual(plain, cave)

    def test_knob_still_says_caveman(self):
        # Knob name stay "Caveman". Ug is the reader, not the voice, so the knob is never "Ug".
        labels = [words(n.up) for n in page().find("input") if n.attrs.get("type") == "radio"]
        self.assertEqual(labels, ["Plain English", "Caveman"])

    def test_caveman_is_the_character(self):
        caves = [cave for _plain, cave in self.pairs]
        named = [c for c in caves if "Caveman" in c]
        self.assertGreaterEqual(len(named), 15)
        cries = [c for c in caves if "!" in c]
        self.assertGreaterEqual(len(cries), 8)

    def test_cave_sentences_are_shorter(self):
        plain = " ".join(p for p, _c in self.pairs)
        cave = " ".join(c for _p, c in self.pairs)
        # Cave talk must be clearly blunter, not just a word or two off.
        self.assertLess(per_sentence(cave), per_sentence(plain) * 0.8)

    def test_ug_only_for_the_reader(self):
        for _plain, cave in self.pairs:
            with self.subTest(cave=cave[:60]):
                self.assertIsNone(UG_AS_NARRATOR.search(cave))

    def test_no_slang(self):
        for _plain, cave in self.pairs:
            for word in SLANG:
                with self.subTest(cave=cave[:60], word=word):
                    self.assertIsNone(re.search(r"\b" + re.escape(word) + r"\b", cave.lower()))

    def test_no_we_or_us_voice(self):
        # Old cave lines said "we" and "us". Character is Caveman now, so cave lines name Caveman instead.
        for _plain, cave in self.pairs:
            with self.subTest(cave=cave[:60]):
                self.assertIsNone(re.search(r"\b(?:We|we|us)\b", cave))


if __name__ == "__main__":
    unittest.main()
