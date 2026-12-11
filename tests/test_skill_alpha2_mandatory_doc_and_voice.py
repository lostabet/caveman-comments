# SPDX-License-Identifier: MIT
"""Guard the alpha.2 fix for three retest flaws: Codex skip Ug, deletes stay quiet, and slang hide meaning.

Phase 14 retest found three holes. Codex told the reader what to do ("Change here to change pace.") but
never said Ug. Codex docs only hinted that a script delete files dated in the future. Codex used slang
like "mean squat" that a child (or a reader new to English) can not decode. SKILL.md must close all
three on its own, because many agents never open references/style.md.

What each case check:
  - ContractCase: contract name destructive boundaries, five-year-old words, no slang, and a
    self-check that covers Ug and deletes. Two goals stay equal, with no rank between them.
  - UgCase: Ug is required for every instruction, and SKILL.md show full-sentence Ug samples in
    Python, JavaScript, HTML and shell. Every Ug in them gives an order.
  - SampleCase: new JavaScript sample in SKILL.md spell out what a delete remove, what it keep, and
    that no undo exist. Samples carry no slang and copy no acceptance fixture.
  - StyleCase: style.md has matching Ug, destructive and slang parts, and SKILL.md point at them.
  - KeptCase: Scope (strict), Leave alone and the `.caveman.json` opt-out still sit where they were.
  - RecordCase: change record for this feature is there, in right shape.

Needs only standard library. Reads repo files, compiles one Python sample in memory, writes nothing.
Fail mean skill text slid back toward a retest flaw. Ug change skill wording on purpose? Change the
matching words here too, but keep what each test guards.
"""
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Slang and idioms named as failing. None may show up in a sample an agent could copy; they may only
# appear where the skill quotes them as wrong.
SLANG = ("mean squat", "ballpark", "kosher", "nuke", "no-op city")

# Verbs Ug may lead with in the new samples. Ug only ever gets told to act, so Ug + one of these.
UG_VERBS = ("change", "keep", "no", "run", "check", "bump", "set", "fix", "copy", "measure", "make", "time")

# Words that would put one goal above the other. Any of these back in SKILL.md mean a rank came back.
RANKS = (r"(?i)\b(documentation|accuracy|thoroughness|facts?) (comes? first|wins|outranks?|beats?)",
         r"(?i)\bvoice (comes? (last|second)|is secondary|is optional|may be dropped)",
         r"(?i)\bpriority order\b")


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
    """Give back body of every fenced code block tagged exactly `lang`, in file order."""
    return re.findall(r"```" + re.escape(lang) + r"\n(.*?)```", text, re.S)


def section(text, head):
    """Give back text under markdown heading `head`, up to next heading of same or higher level.

    Lines inside ``` fences no count as headings: Python and shell comments there start with "# " too,
    and would cut section short.

    Args:
        text: Whole markdown file.
        head: Full heading line, like "## Samples".

    Returns:
        str: Section body, heading line left out.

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


def ug_verbs(text):
    """Give back the word after each "Ug " in `text`, lower case, so caller can check each is an order."""
    return [hit.lower() for hit in re.findall(r"\bUg (\w+)", text)]


class ContractCase(unittest.TestCase):
    """Contract must name deletes, child-level words, no slang, and keep both goals equal."""

    def setUp(self):
        self.part = flat(section(skill(), "## Completion contract (mandatory)"))

    def test_destructive_boundaries_listed(self):
        self.assertIn("**Destructive boundaries:**", self.part)
        for word in ("deletes, overwrites, truncates", "what goes and what stays", "future dates",
                     "whether any undo exists", "Never leave a destructive rule implicit"):
            with self.subTest(word=word):
                self.assertIn(word, self.part)

    def test_voice_goal_is_five_year_old_and_uses_ug(self):
        self.assertIn("2. **Entertaining caveman voice.**", self.part)
        self.assertIn("cartoon caveman speech that a five-year-old could understand", self.part)
        self.assertIn("Every sentence that tells the developer to do something calls them Ug.", self.part)

    def test_simple_does_not_mean_short(self):
        self.assertIn("**Simple words, full story.**", self.part)
        self.assertIn("Simple language does not mean short explanations.", self.part)
        self.assertIn("a hard idea gets more short sentences, not fewer facts", self.part)
        # Same promise in Two equal goals of both files, so no file hint that simple mean short.
        for name, text in (("SKILL.md", skill()), ("style.md", style())):
            with self.subTest(file=name):
                self.assertIn("Simple language does not mean short explanations",
                              flat(section(text, "### Two equal goals")))

    def test_slang_named_as_failing(self):
        self.assertIn("Opaque slang and idioms", self.part)
        self.assertIn("fail the voice goal just like formal English does", self.part)
        for word in SLANG:
            self.assertIn(word, self.part)
        grammar = flat(section(skill(), "### Caveman grammar"))
        self.assertIn("**Plain words, no slang.**", grammar)
        self.assertIn("Words a five-year-old knows.", grammar)

    def test_self_check_covers_ug_and_deletes(self):
        self.assertIn("Check that every delete, overwrite, or other step with no undo is stated with its exact "
                      "conditions.", self.part)
        self.assertIn("every sentence telling the developer to act names Ug", self.part)
        self.assertIn("no opaque slang", self.part)
        # Old self-check words still hold, so this fix add to the check and take nothing away.
        self.assertIn("Fix every omission in the file itself.", self.part)
        self.assertIn("Only then say the work is done.", self.part)

    def test_no_rank_between_goals(self):
        text = flat(skill())
        self.assertIn("Neither ranks above the other", text)
        self.assertIn("There is no ranking between them.", text)
        for rank in RANKS:
            with self.subTest(rank=rank):
                self.assertIsNone(re.search(rank, text))

    def test_imagery_still_neither_forced_nor_banned(self):
        part = flat(section(skill(), "### Prehistoric imagery: allowed, never forced"))
        self.assertIn("It is not mandatory and not forbidden.", part)

    def test_description_names_child_level_and_ug(self):
        head = skill().split("\n---\n", 1)[0]
        desc = re.search(r"^description: (.*)$", head, re.M).group(1)
        self.assertLessEqual(len(desc), 1024)
        self.assertIn("a five-year-old can follow", desc)
        self.assertIn("calling the developer Ug in every instruction", desc)


class UgCase(unittest.TestCase):
    """Ug must be required for every instruction, with full-sentence samples right in SKILL.md."""

    def test_rule_works_both_ways(self):
        part = flat(section(skill(), "### Who is Ug"))
        self.assertIn("The rule works both ways.", part)
        self.assertIn("Ug is required, not optional.", part)
        # Codex's real line from the retest, named as the wrong shape.
        self.assertIn('("Change here to change pace.")', part)
        self.assertIn("never say Ug fail the voice goal", part)
        # Old guard against Ug as narrator stays.
        self.assertIn("If not, leave Ug out.", part)

    # Ponytail-style redo moved "### Ug in full sentences" from SKILL.md into style.md (under "## Ug in every
    # instruction"), so the next checks read it there. SKILL.md keep the both-ways rule above and short Ug
    # samples under "## Caveman at work".

    def test_full_sentence_samples_in_four_languages(self):
        part = section(style(), "### Ug in full sentences")
        for lang in ("python", "js", "html", "bash"):
            with self.subTest(lang=lang):
                self.assertTrue(fences(part, lang), lang)

    def test_every_right_sample_gives_an_order_with_reason(self):
        part = section(style(), "### Ug in full sentences")
        right = part.split("Wrong, then right:", 1)[0]
        blocks = [b for lang in ("python", "js", "html", "bash") for b in fences(right, lang)]
        self.assertEqual(len(blocks), 4)
        for block in blocks:
            with self.subTest(block=block.splitlines()[0]):
                verbs = ug_verbs(block)
                self.assertTrue(verbs, "sample has no Ug")
                for verb in verbs:
                    self.assertIn(verb, UG_VERBS)
                # Full sentence with a reason: a cause word ("or", "so", "because") or a question as condition.
                self.assertRegex(block, r"(?i)\b(or|so|because|otherwise)\b|\?")

    def test_wrong_line_has_no_ug_and_right_line_does(self):
        part = section(style(), "### Ug in full sentences").split("Wrong, then right:", 1)[1]
        wrong = re.search(r"Wrong \(instruction with no Ug\): (.*)", part).group(1)
        right = re.search(r"Right: (.*)", part).group(1)
        self.assertNotIn("Ug", wrong)
        self.assertTrue(right.startswith("Ug "))

    def test_python_ug_sample_compiles(self):
        block = fences(section(style(), "### Ug in full sentences"), "python")[0]
        compile(block, "style.md Ug sample", "exec")

    def test_ug_samples_sit_outside_samples_part(self):
        # Ug samples live under the Ug parts, so the counted samples in "## Samples" keep their shape.
        text = style()
        self.assertLess(text.index("### Ug in full sentences"), text.index("## Documentation first"))
        self.assertLess(text.index("## Who is Ug"), text.index("### Ug in full sentences"))
        self.assertLess(text.index("## Ug in every instruction"), text.index("### Ug in full sentences"))


class SampleCase(unittest.TestCase):
    """SKILL.md must carry a delete sample that say exactly what go, what stay, and that no undo exist."""

    def block(self):
        """Give back the JavaScript `pruneSessions` sample from "## Samples" in style.md (moved there in the
        ponytail-style redo; SKILL.md keep a short delete sample under "## Caveman at work")."""
        return [b for b in fences(section(style(), "## Samples"), "js") if "function pruneSessions" in b][0]

    def test_delete_sample_states_boundaries(self):
        block = self.block()
        for part in ("What goes:", "What stays:", "in the future", "is KEPT, not", "No `lastSeen` at all",
                     "Danger:", "No trash, no undo.", "@param", "@returns", "@throws {RangeError}",
                     "bad config delete nothing"):
            with self.subTest(part=part):
                self.assertIn(part, block)

    def test_delete_sample_code_matches_its_words(self):
        # No JS engine assumed, so check code shape the docs promise: future skip, missing skip, guard first.
        block = self.block()
        self.assertIn("if (!(maxIdleMs > 0))", block)
        self.assertIn('if (typeof session.lastSeen !== "number") continue;', block)
        self.assertIn("if (session.lastSeen > now)", block)
        self.assertLess(block.index("throw new RangeError"), block.index("for (const [id, session] of store)"))
        self.assertLess(block.index("if (session.lastSeen > now)"), block.index("store.delete(id)"))

    def test_samples_carry_no_slang(self):
        parts = (section(style(), "## Samples") + section(style(), "### Ug in full sentences")
                 + section(skill(), "## Caveman at work") + section(skill(), "## Red Flags"))
        for word in SLANG:
            with self.subTest(word=word):
                self.assertNotIn(word, parts.lower())

    def test_ug_in_new_sample_gives_orders(self):
        for verb in ug_verbs(self.block()):
            self.assertIn(verb, UG_VERBS)

    def test_new_samples_are_not_acceptance_fixtures(self):
        text = (section(style(), "## Samples") + section(style(), "### Ug in full sentences")
                + section(skill(), "## Caveman at work") + section(skill(), "## Red Flags"))
        for fixture in ("intervals", "RomanNumerals", "semver", "rotate_backups", "backup_rotate", "dupfind",
                        "markdown_toc", "cron_next", "reconcile", "csv2md", "task_order", "disk_alert",
                        "ini_get", "hexdump", "pomodoro", "inventory", "low-stock"):
            with self.subTest(fixture=fixture):
                self.assertNotIn(fixture, text)

    def test_no_license_line_in_new_samples(self):
        self.assertNotIn("SPDX-License-Identifier", section(style(), "### Ug in full sentences"))
        self.assertNotIn("SPDX-License-Identifier", section(skill(), "## Caveman at work"))


class StyleCase(unittest.TestCase):
    """style.md must back up the three fixes with more samples, and SKILL.md must point at them."""

    def test_ug_in_every_instruction_part(self):
        part = section(style(), "## Ug in every instruction")
        self.assertIn("MUST name Ug", part)
        pairs = re.findall(r"No Ug, wrong shape: (.*)\n.*Ug shape: (.*)", part)
        self.assertEqual(len(pairs), 3)
        for wrong, right in pairs:
            with self.subTest(wrong=wrong):
                self.assertNotIn("Ug", wrong)
                self.assertTrue(right.startswith("Ug "))
                for verb in ug_verbs(right):
                    self.assertIn(verb, UG_VERBS)

    def test_destructive_part(self):
        part = section(style(), "## Destructive steps: say what goes")
        self.assertIn("Too quiet: Future dates get no bucket.", part)
        self.assertIn("DELETED", part)

    def test_slang_pairs(self):
        part = section(style(), "### No slang, no idioms")
        pairs = re.findall(r"Slang: (.*)\n.*Plain: (.*)", part)
        self.assertEqual(len(pairs), 2)
        for slang, plain in pairs:
            with self.subTest(slang=slang):
                self.assertTrue(any(word in slang.lower() for word in SLANG))
                self.assertFalse(any(word in plain.lower() for word in SLANG))

    def test_slang_part_sits_in_grammar_part(self):
        # SKILL.md point at "Caveman grammar in action" for slang pairs, so they must live under it.
        self.assertIn("### No slang, no idioms", section(style(), "## Caveman grammar in action"))

    def test_skill_says_when_to_read_and_that_it_is_optional(self):
        part = flat(section(skill(), "## When to read references/style.md"))
        self.assertIn("You do not need the reference file to follow any rule", part)
        self.assertIn("skipping it is never a reason to drop a rule", part)
        self.assertIn("Its **Caveman grammar in action** part also holds plain-versus-caveman pairs and "
                      "slang-versus-plain pairs", part)


class KeptCase(unittest.TestCase):
    """Scope, Leave alone and the opt-out must survive the new text, in the same order."""

    def test_scope_leave_alone_and_opt_out_kept(self):
        text = skill()
        spots = [text.index(h) for h in ("## Completion contract (mandatory)", "## Scope (strict)", "## Voice",
                                          "## Leave alone", "## When to read references/style.md")]
        self.assertEqual(spots, sorted(spots))
        self.assertIn("Scope follows **purpose**, not syntax.", text)
        leave = flat(section(text, "## Leave alone"))
        self.assertIn('If the project root has `.caveman.json` with `"enabled": false`, write comments as you '
                      "normally would.", leave)
        self.assertIn("Comments already in the code stay as they are", leave)

    def test_no_triple_double_quotes(self):
        # install.py wrap skill in Ollama SYSTEM triple-double-quote block; one inside would end it early.
        for text in (skill(), style()):
            self.assertNotIn('"' * 3, text)


class RecordCase(unittest.TestCase):
    def test_change_record_shape(self):
        text = read("changes", "skill-alpha2-mandatory-doc-and-voice.md")
        self.assertTrue(text.startswith("# "))
        spots = [text.index(h) for h in ("\n## What\n", "\n## Why\n", "\n## Verification\n", "\n## Limitations\n")]
        self.assertEqual(spots, sorted(spots))


if __name__ == "__main__":
    unittest.main()
