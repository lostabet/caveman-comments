# SPDX-License-Identifier: MIT
"""Guard the alpha.2 voice fix: completion contract, equal goals, self-sufficient SKILL.md, real caveman samples.

Codex and other agents read alpha.1 skill, wrote plain formal English, and skipped docs on normal edits.
Two causes: skill ranked caveman voice 4th (so agent dropped it first), and SKILL.md lean on style.md
for samples agent never opened. These tests hold the fix in place.

What each case check:
  - ContractCase: contract say both goals mandatory and equal, fire on any code change, and end with self-check.
  - SampleCase: SKILL.md samples are real and right. Python sample get run here, so its claims are true facts.
  - StyleCase: every "Enough" sample in style.md is caveman voice, not plain English, and Python ones compile.
  - PointerCase: SKILL.md say when to read which style.md part, and each named part really exist.
  - RecordCase: change record for this feature is there, in right shape.

Needs only standard library. Reads repo files, runs one sample function in memory, writes nothing.
Fail mean skill text drift back toward alpha.1 flaw. Ug change skill wording on purpose? Change the
matching words here too, but keep what each test guards.
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "skills", "caveman-comments")

# Words that only formal, plain English comments use. One of these in a "Enough" sample mean voice slid back.
FORMAL = ("utilize", "in order to", "is responsible for", "ensure that", "it should be noted", "the following")

# Verbs Ug may lead with in SKILL.md samples. Ug only ever gets told to act, so Ug + one of these, nothing else.
UG_VERBS = ("measure", "set", "check", "no", "change", "make", "fix", "copy", "time", "run")


def read(*parts):
    """Give back whole text of one repo file.

    Args:
        parts: Path pieces under repo root, like ("skills", "caveman-comments", "SKILL.md").

    Returns:
        str: File text, read as UTF-8.

    Raises:
        OSError: File missing or no can read. Test then errors, which is right: file must ship.
    """
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


def skill():
    """Give back SKILL.md text."""
    return read("skills", "caveman-comments", "SKILL.md")


def style():
    """Give back references/style.md text."""
    return read("skills", "caveman-comments", "references", "style.md")


def flat(text):
    """Squash every run of white space to one space, so line wraps no break phrase search."""
    return " ".join(text.split())


def fences(text, lang):
    """Give back body of every fenced code block tagged `lang`, in file order."""
    return re.findall(r"```" + re.escape(lang) + r"\n(.*?)```", text, re.S)


def section(text, head):
    """Give back text under markdown heading `head`, up to next heading of same or higher level.

    Args:
        text: Whole markdown file.
        head: Full heading line, like "## Samples".

    Lines inside ``` fences no count as headings: Python and shell comments there start with "# " too,
    and would cut section short.

    Raises:
        ValueError: Heading not in text. Caller test then errors and names the missing part.
    """
    level = len(head) - len(head.lstrip("#"))
    body = text.split(head + "\n", 1)
    if len(body) != 2:
        raise ValueError("missing heading: " + head)
    kept, in_fence = [], False
    stop = re.compile(r"#{1," + str(level) + r"} ")
    for line in body[1].splitlines(True):
        if line.startswith("```"):
            in_fence = not in_fence
        elif not in_fence and stop.match(line):
            break
        kept.append(line)
    return "".join(kept)


class ContractCase(unittest.TestCase):
    """Contract must be the first part an agent hit, and must make docs and voice tie."""

    def test_contract_comes_before_scope(self):
        text = skill()
        self.assertLess(text.index("## Completion contract (mandatory)"), text.index("## Scope (strict)"))

    def test_both_goals_named_and_equal(self):
        part = flat(section(skill(), "## Completion contract (mandatory)"))
        self.assertIn("1. **Thorough documentation.**", part)
        self.assertIn("2. **Entertaining caveman voice.**", part)
        self.assertIn("Neither ranks above the other, and neither is a tiebreaker you may drop.", part)
        # Both ways to fail must be said, so neither goal look like the one that can bend.
        self.assertIn("Plain, formal English comments fail this skill even when they are complete.", part)
        self.assertIn("Funny comments fail this skill when they are thin or wrong.", part)

    def test_no_rank_left_anywhere(self):
        for name, text in (("SKILL.md", skill()), ("style.md", style())):
            with self.subTest(file=name):
                self.assertNotIn("Priority order", text)
                self.assertNotRegex(text, r"\d\. Entertaining caveman personality")
                self.assertNotRegex(text, r"(?i)humor comes last")
                self.assertIn("There is no ranking between them.", flat(text))

    def test_fires_without_being_asked(self):
        part = flat(section(skill(), "## Completion contract (mandatory)"))
        self.assertIn("The user does not have to mention comments, documentation, or this skill.", part)
        for kind in ("new files", "new functions", "bug fixes", "feature changes", "refactors"):
            self.assertIn(kind, part)

    def test_self_inspection_and_no_excuses(self):
        part = flat(section(skill(), "## Completion contract (mandatory)"))
        self.assertIn("Before you report the task complete, reread every new or modified source file.", part)
        self.assertIn("Fix every omission in the file itself.", part)
        self.assertIn("Only then say the work is done.", part)
        self.assertIn("There is no minimum or maximum number of comments", part)
        for excuse in ("self-documenting", "the names say it all", "it is obvious", "the tests explain it"):
            self.assertIn(excuse, part)

    def test_description_carries_contract(self):
        head = skill().split("\n---\n", 1)[0]
        desc = re.search(r"^description: (.*)$", head, re.M).group(1)
        self.assertLessEqual(len(desc), 1024)
        for word in ("all normal coding work", "even when nobody mentions comments", "refactor",
                     "Thorough documentation and the caveman voice are equally mandatory"):
            self.assertIn(word, desc)


class SampleCase(unittest.TestCase):
    """Real, multi-language samples must ship, and SKILL.md must still carry short samples of its own.

    Ponytail-style redo (skill-alpha2-ponytail-style-redo) cut SKILL.md to a short core. Long worked
    samples moved to "## Samples" in style.md, so sample checks here read them there. SKILL.md keep
    three short samples under "## Caveman at work"; `tests/test_skill_alpha2_ponytail_style_redo.py`
    guard those.
    """

    def pick_shard(self):
        """Run style.md Python sample and give back its `pick_shard` function."""
        block = [b for b in fences(style(), "python") if "def pick_shard" in b][0]
        space = {}
        exec(compile(block, "style.md sample", "exec"), space)
        return space["pick_shard"]

    def test_grammar_mechanics_listed(self):
        part = flat(section(skill(), "### Caveman grammar"))
        for label in ("**Short words.**", "**Short, blunt sentences.**", "**Plain present verbs.**",
                      "**Little words may go.**", "**Question as condition.**", "**Blunt negation.**",
                      '**Cause with "so", "or", "because".**', "**Ug for instructions only.**"):
            self.assertIn(label, part)
        # Dropping little words must never eat meaning words.
        self.assertIn('Never drop "not", "no", "only", "before", "after", numbers, or units.', part)

    def test_ug_is_the_developer(self):
        part = flat(section(skill(), "### Who is Ug"))
        self.assertIn("Ug means YOU: the human developer who reads the source code and its documentation.", part)
        self.assertIn("the AI or agent writing the comment", part)
        self.assertIn('Call that person "user"', part)

    def test_imagery_allowed_not_forced(self):
        part = flat(section(skill(), "### Prehistoric imagery: allowed, never forced"))
        self.assertIn("It is not mandatory and not forbidden.", part)
        self.assertIn("never let a prop replace the real technical name", part)

    def test_three_languages_and_three_ways(self):
        text = section(style(), "## Samples")
        self.assertEqual(len(fences(text, "python")), 2)
        self.assertEqual(len(fences(text, "go")), 1)
        self.assertEqual(len(fences(text, "sh")), 1)
        self.assertIn("Wrong (plain English, voice lost)", text)
        self.assertIn("Wrong (voice kept, facts lost)", text)
        self.assertRegex(text, r"# Right: .*\?")

    def test_python_sample_documents_and_holds_true(self):
        block = [b for b in fences(style(), "python") if "def pick_shard" in b][0]
        for part in ("Args:", "Returns:", "Raises:", "Cost:", "Why not", "O(N)"):
            self.assertIn(part, block)
        pick = self.pick_shard()
        shards = ["s{}".format(n) for n in range(5)]
        keys = ["user:{}".format(n) for n in range(2000)]
        before = {k: pick(k, shards) for k in keys}
        # Same answer for str and its UTF-8 bytes, and same answer when list order flip.
        self.assertEqual(pick("user:7", shards), pick(b"user:7", shards))
        self.assertEqual(pick("user:7", shards), pick("user:7", list(reversed(shards))))
        # Docstring claim: only keys of shard that left move. Check it for real.
        after = {k: pick(k, shards[:-1]) for k in keys}
        moved = [k for k in keys if before[k] != after[k]]
        self.assertTrue(moved)
        self.assertTrue(all(before[k] == "s4" for k in moved))
        # Docstring claim: empty list raise ValueError.
        with self.assertRaises(ValueError):
            pick("x", [])

    def test_go_sample_covers_failure_and_recovery(self):
        block = fences(section(style(), "## Samples"), "go")[0]
        for part in ("ErrLocked", "O_CREATE|O_EXCL", "Stale lock:", "Known gap:", "Recovery by hand:",
                     "staleAfter", "exit non-zero", "return nil, ErrLocked"):
            self.assertIn(part, block)

    def test_shell_sample_covers_operations(self):
        block = fences(section(style(), "## Samples"), "sh")[0]
        for part in ("Needs:", "Usage:", "Exit 0:", "Exit 1:", "Exit 2:", "Danger:", "Rollback:", "set -eu"):
            self.assertIn(part, block)

    def test_samples_are_not_acceptance_fixtures(self):
        # Acceptance tasks must test agent, not let it copy answer from skill. Both files, so moved samples count.
        text = skill() + style()
        for fixture in ("intervals", "RomanNumerals", "semver", "rotate_backups", "dupfind", "markdown_toc",
                        "cron_next", "reconcile", "csv2md", "task_order", "disk_alert", "ini_get", "hexdump"):
            with self.subTest(fixture=fixture):
                self.assertNotIn(fixture, text)

    def test_ug_in_samples_only_gives_orders(self):
        for line in (section(style(), "## Samples") + section(skill(), "## Caveman at work")).splitlines():
            for hit in re.finditer(r"\bUg (\w+)", line):
                with self.subTest(line=line.strip()):
                    self.assertIn(hit.group(1), UG_VERBS)

    def test_no_license_line_in_samples(self):
        # Agents copy samples. No license line, or agent stamp license on code nobody asked to license.
        self.assertNotIn("SPDX-License-Identifier", section(style(), "## Samples"))
        self.assertNotIn("SPDX-License-Identifier", section(skill(), "## Caveman at work"))


class StyleCase(unittest.TestCase):
    """Every "Enough" sample in style.md must be caveman voice and engineering-grade, not plain English."""

    def enough_blocks(self):
        """Give back (language, body) for the code block after each "Enough:" line in style.md."""
        part = style().split("## Depth: too thin versus enough", 1)[1]
        return re.findall(r"Enough:\n\n```(\w+)\n(.*?)```", part, re.S)

    def test_five_languages(self):
        self.assertEqual([lang for lang, _ in self.enough_blocks()], ["python", "js", "c", "sh", "css"])

    def test_old_plain_lines_gone(self):
        text = style()
        for line in ("Read app settings from TOML file and fill gaps with defaults.",
                     "Read command-line flags for the `sync` command and make sure they fit together.",
                     "Fixed-size byte queue between serial port interrupt and main loop.",
                     "Keys the file skips get their value from `DEFAULTS`. File is only read,"):
            self.assertNotIn(line, text)

    def test_each_enough_sample_has_caveman_shape(self):
        for lang, body in self.enough_blocks():
            with self.subTest(lang=lang):
                # Question as condition, blunt negation, and no formal-English tells.
                self.assertRegex(body, r"\w\? ")
                self.assertRegex(body, r"(?i)\b(no|not)\b")
                for word in FORMAL:
                    self.assertNotIn(word, body.lower())

    def test_python_enough_compiles(self):
        for lang, body in self.enough_blocks():
            if lang == "python":
                compile(body, "style.md sample", "exec")

    def test_grammar_samples_pair_plain_and_caveman(self):
        part = style().split("## Caveman grammar in action", 1)[1].split("\n## ", 1)[0]
        pairs = re.findall(r"Plain English: (.*)\n.*Caveman: (.*)", part)
        self.assertEqual(len(pairs), 3)
        for plain, cave in pairs:
            self.assertNotEqual(plain, cave)

    def test_style_defers_to_skill(self):
        self.assertIn("if the two ever differ, `SKILL.md` wins", style())


class PointerCase(unittest.TestCase):
    """SKILL.md must say when to read style.md, and each named part must exist there."""

    def test_named_parts_exist(self):
        part = section(skill(), "## When to read references/style.md")
        names = re.findall(r"^- \*\*(.+?)\*\* when", part, re.M) + re.findall(r"^- \*\*(.+?)\*\* before", part, re.M)
        self.assertEqual(len(names), 4)
        heads = re.findall(r"^#+ (.+)$", style(), re.M)
        for name in names:
            with self.subTest(name=name):
                self.assertTrue(any(h.startswith(name) for h in heads), name)

    def test_skill_says_it_is_enough_alone(self):
        text = flat(skill())
        self.assertIn("This file holds every mandatory rule. You can do the whole job from this file alone.", text)


class RecordCase(unittest.TestCase):
    def test_change_record_shape(self):
        text = read("changes", "skill-alpha2-codex-voice-fix.md")
        self.assertTrue(text.startswith("# "))
        spots = [text.index(h) for h in ("\n## What\n", "\n## Why\n", "\n## Verification\n", "\n## Limitations\n")]
        self.assertEqual(spots, sorted(spots))


if __name__ == "__main__":
    unittest.main()
