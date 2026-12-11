# SPDX-License-Identifier: MIT
"""Check that page and docs say hooks are built in and wake up by self, not "optional, where host allow".

Why this file live: old words said "Where the host supports them, optional context-injection hooks...". Sound
like maybe-hooks, maybe-not, ask-nicely hooks. Wrong! Hooks ship in the box. In Claude Code they run by self
once plug-in is on, or once `install.py --agent claude --hooks` put them in. Codex plug-in no can carry hooks,
so there `SKILL.md` and the always-on rule do the job. Words must say that straight, and stay true.

What this file guards, part by part:
  - SiteCase: web page (plain AND cave voice) say "built in" and "active automatically", say what Codex and
    other bots use, and the old wishy-washy lines are gone.
  - DocsCase: README.md and docs/ENFORCEMENT_GATE.md say the same straight thing; no doc call the context
    hooks "optional" any more.
  - TruthCase: true limits still said. `--hooks` still off unless asked, and Codex still no get hooks by plug-in.

Needs: Python 3.9+ standard library and the repo files. Read only, no write, no network.
Fail here means someone brought back the maybe-words, or dropped a true limit while fixing words.
Ug change these words on purpose? Change the matching string here in the same commit.
"""
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True

from tests.test_website import page, read  # noqa: E402
from tests.test_website_alpha2_copy_and_voice_fix import section, words  # noqa: E402

# Old maybe-words. Each one made hooks sound like a side dish. All must be gone from page and docs.
OLD_SITE = (
    "Where the host supports them",
    "optional context-injection hooks",
    "where the host supports them",
)
# Docs where hooks get talked about. None may call context hooks "optional" now.
DOCS = ("README.md", "docs/ENFORCEMENT_GATE.md", "docs/INSTALL.md", "docs/ARCHITECTURE.md")
# Catch "optional context hooks", "optional context-injection hooks", any case. Structural hook words (the
# deferred checker) are a different beast and stay allowed, so this pattern only bite on "context".
OPTIONAL_CONTEXT = re.compile(r"optional\s+context[- ](?:injection\s+)?hooks?", re.IGNORECASE)


def flat(text):
    # Squash every space run (new lines too) to one space, so a phrase split over two Markdown lines still match.
    return " ".join(text.split())


class SiteCase(unittest.TestCase):
    def test_old_maybe_words_gone(self):
        text = words(page())
        for line in OLD_SITE:
            with self.subTest(line=line):
                self.assertNotIn(line, text)
        self.assertIsNone(OPTIONAL_CONTEXT.search(read("site/index.html")))

    def test_what_part_says_built_in_and_automatic(self):
        plain = " ".join(words(p) for p in section("what").find("p", "plain"))
        for part in ("Context-injection hooks are built in",
                     "In Claude Code they are active automatically once installed, through the Claude Code plugin or "
                     "install.py --agent claude --hooks",
                     "Codex plugins cannot bring hooks, so in Codex and other agents the skill’s SKILL.md and the "
                     "always-on rule carry the rules instead"):
            with self.subTest(part=part):
                self.assertIn(part, plain)

    def test_cave_twin_says_it_too(self):
        cave = " ".join(words(p) for p in section("what").find("p", "cave"))
        for part in ("Hooks built in!", "hooks wake up by self", "SKILL.md and always-on rule do the job"):
            with self.subTest(part=part):
                self.assertIn(part, cave)

    def test_install_parts_say_automatic(self):
        text = words(page())
        for part in ("The plugin includes the built-in context-injection hooks, active automatically while the "
                     "plugin is enabled.",
                     "add --hooks to also install the built-in context-injection hooks; once installed they are "
                     "active automatically in every session.",
                     "the built-in context-injection hooks. A clone of the main branch"):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_meta_description(self):
        self.assertIn("with built-in context-injection hooks that run automatically in Claude Code.",
                      read("site/index.html"))


class DocsCase(unittest.TestCase):
    def test_no_doc_calls_context_hooks_optional(self):
        for name in DOCS:
            with self.subTest(doc=name):
                self.assertIsNone(OPTIONAL_CONTEXT.search(read(name)))

    def test_readme_says_built_in_and_automatic(self):
        text = flat(read("README.md"))
        for part in ("**Built-in context hooks**", "In Claude Code they are active automatically",
                     "Codex plugins cannot bring hooks, so in Codex and other agents `SKILL.md` and the always-on "
                     "rule carry the rules instead.",
                     "**Built-in context hooks.** The Claude Code plugin includes them, and they are active "
                     "automatically while the plugin is enabled."):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_gate_says_built_in_and_automatic(self):
        text = flat(read("docs/ENFORCEMENT_GATE.md"))
        for part in ("The hooks are built in. In Claude Code they are active automatically",
                     "Codex plugins cannot bring hooks, so in Codex and other agents `SKILL.md` and the always-on "
                     "rule carry the rules instead."):
            with self.subTest(part=part):
                self.assertIn(part, text)


class TruthCase(unittest.TestCase):
    def test_hooks_flag_still_off_unless_asked(self):
        # Fixing words no make install.py turn hooks on by self. Flag still opt-in, and page still say so.
        self.assertIn("It works only with --agent claude and is off unless you ask for it.", words(page()))
        self.assertIn("the flag is off unless given", flat(read("docs/ENFORCEMENT_GATE.md")))

    def test_codex_still_manual(self):
        # Codex still need hand setup and a trust click. Words must not claim Codex hooks run by self.
        self.assertIn("Codex users add the hooks by hand", words(page()))
        gate = flat(read("docs/ENFORCEMENT_GATE.md"))
        self.assertIn("a documented manual setup for Codex", gate)
        for name in ("site/index.html",) + DOCS:
            with self.subTest(doc=name):
                self.assertNotRegex(flat(read(name)), r"(?i)in codex[^.]{0,40}active automatically")


if __name__ == "__main__":
    unittest.main()
