# SPDX-License-Identifier: MIT
'''Guard the ponytail-style redo of SKILL.md: short core, Caveman persona, Red Flags, 6-point check.

Why this file: acceptance cycle 3 failed. Agents read a 370-line SKILL.md and still wrote thin headers
for "simple" files, dropped little words and called that caveman (boring robot English), hid deletes,
and skipped Ug. Redo cut SKILL.md to a punchy core (about 90 to 110 lines) and moved long samples to
references/style.md. These tests hold the new shape in place.

What each case check:
  - ShapeCase: SKILL.md stay short, open with Caveman persona, and keep parts in right order.
  - RedFlagCase: Red Flags table name every cycle 3 failure and say what to do instead.
  - CheckCase: 6-point check sit inside the contract, before the hook stop line, so hook inject it.
  - ExampleCase: three short cartoon-caveman samples, real facts, Ug only for orders, no fixtures.
  - KeptCase: Scope, Ug = YOU, Leave alone, opt-out, and style.md long samples all still there.
  - RecordCase: change record for this feature is there, in right shape.

Needs only standard library. Reads repo files, imports the hook script, compiles one Python sample in
memory. Writes nothing. Ug change skill wording on purpose? Change matching words here too, but keep
what each test guards.
'''
import importlib.util
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_MD = os.path.join(REPO, "skills", "caveman-comments", "SKILL.md")
STYLE_MD = os.path.join(REPO, "skills", "caveman-comments", "references", "style.md")
HOOK = os.path.join(REPO, "hooks", "caveman_comments_context.py")

# Line budget for SKILL.md, front matter included. Feature ask for about 90 to 110; 115 leave a small
# margin so one wrapped line no fail the build. Ug grow SKILL.md past this? Move long text to style.md.
MIN_LINES = 90
MAX_LINES = 115

# Verbs Ug may lead with in SKILL.md samples. Ug only ever get told to act, so Ug + one of these.
UG_VERBS = ("change", "run", "make", "check", "keep", "no", "set", "fix")

# Names from acceptance tasks. Samples must not hand agent the answer to a real test task.
FIXTURES = ("intervals", "RomanNumerals", "semver", "rotate_backups", "backup_rotate", "dupfind", "markdown_toc",
            "cron_next", "reconcile", "csv2md", "task_order", "disk_alert", "ini_get", "hexdump", "pomodoro",
            "inventory", "low-stock")


def read(path):
    '''Give back whole text of file at `path`, read as UTF-8.

    Raises:
        OSError: file missing or no can read. Test then errors, which is right: both skill files must ship.
    '''
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    '''Squash every run of white space to one space, so line wraps no break phrase search.'''
    return " ".join(text.split())


def fences(text, lang):
    '''Give back body of every fenced code block tagged exactly `lang`, in file order.'''
    return re.findall(r"```" + re.escape(lang) + r"\n(.*?)```", text, re.S)


def section(text, head):
    '''Give back text under markdown heading `head`, up to next heading of same or higher level.

    Lines inside ``` fences no count as headings: shell and Python comments start with "# " too.

    Raises:
        ValueError: heading not in text. Test then errors and names the missing part.
    '''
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


def load_hook():
    '''Import hooks/caveman_comments_context.py as a module and give it back.

    Loaded by path, because `hooks/` is not a package. Import run no hook code: script only act
    under `if __name__ == "__main__"`.
    '''
    spec = importlib.util.spec_from_file_location("caveman_hook_for_redo_test", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ShapeCase(unittest.TestCase):
    '''SKILL.md must be a short core that open with the Caveman persona.'''

    def test_line_budget(self):
        count = len(read(SKILL_MD).splitlines())
        self.assertGreaterEqual(count, MIN_LINES)
        self.assertLessEqual(count, MAX_LINES)

    def test_persona_opens_the_body(self):
        body = read(SKILL_MD).split("\n---\n", 1)[1]
        # First paragraph after the title is the persona, so agent meet Caveman before any rule.
        first = body.split("# Caveman Comments\n\n", 1)[1].split("\n\n", 1)[0]
        for word in ("**You are Caveman.**", "funny cartoon caveman", "careful engineer", "Ug",
                     "five-year-old", "engineering-grade information delivered in caveman-grade vocabulary"):
            with self.subTest(word=word):
                self.assertIn(word, first)
        self.assertLess(body.index("**You are Caveman.**"), body.index("## Completion contract (mandatory)"))

    def test_part_order(self):
        text = read(SKILL_MD)
        heads = ("## Completion contract (mandatory)", "### Two equal goals", "### The 6-point check",
                 "## Red Flags", "## Scope (strict)", "## Voice", "### Who is Ug", "## Caveman at work",
                 "## Leave alone", "## When to read references/style.md")
        spots = [text.index(h) for h in heads]
        self.assertEqual(spots, sorted(spots))

    def test_old_prose_wall_gone_from_skill(self):
        # Long parts moved to style.md. Back in SKILL.md? Core grow fat again.
        text = read(SKILL_MD)
        for gone in ("### What good documentation covers", "### How deep to go", "## Samples\n",
                     "### Ug in full sentences", "**Modules and files:**", "def pick_shard", "func acquireLock"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, text)


class RedFlagCase(unittest.TestCase):
    '''Red Flags table must call out each cycle 3 failure and the fix.'''

    def setUp(self):
        self.part = section(read(SKILL_MD), "## Red Flags")
        self.rows = [line for line in self.part.splitlines() if line.startswith("| ")]

    def test_is_a_real_table(self):
        self.assertEqual(self.rows[0], "| Thought | Reality |")
        self.assertEqual(self.rows[1], "| --- | --- |")
        self.assertGreaterEqual(len(self.rows) - 2, 4)
        for row in self.rows[2:]:
            with self.subTest(row=row[:40]):
                # Two cells each: the excuse in quotes, then what is true.
                cells = [c.strip() for c in row.strip("|").split(" | ")]
                self.assertEqual(len(cells), 2)
                self.assertTrue(cells[0].startswith('"') and cells[0].endswith('"'))

    def test_each_cycle3_failure_named(self):
        text = flat(self.part)
        for words in (("Simple file", "races between check and act", "hard links"),
                      ("articles", "boring robot English, not Caveman"),
                      ("what gets deleted", "Implicit deletion fails.", "no undo"),
                      ("without Ug", "names Ug")):
            for word in words:
                with self.subTest(word=word):
                    self.assertIn(word, text)

    def test_no_old_example_table_marker(self):
        # Old example tables (banned by test_skill_creative_reset) used `|---|`. Red Flags use spaced cells.
        self.assertNotIn("|---|", read(SKILL_MD))
        self.assertNotIn("| Normal | Caveman |", read(SKILL_MD))


class CheckCase(unittest.TestCase):
    '''6-point check must be mandatory, complete, and inside the text the hook inject.'''

    def test_six_points_in_contract(self):
        part = section(read(SKILL_MD), "### The 6-point check")
        points = re.findall(r"^(\d)\. \*\*(.+?):\*\*", part, re.M)
        self.assertEqual([n for n, _ in points], ["1", "2", "3", "4", "5", "6"])
        text = flat(part)
        for word in ("exit code", "each parameter", "its unit", "deletes, overwrites", "whether any undo exists",
                     "hard links", "races", "every sentence telling the developer to act names Ug",
                     "Only then say the work is done."):
            with self.subTest(word=word):
                self.assertIn(word, text)

    def test_check_sits_before_hook_stop_line(self):
        hook = load_hook()
        text = read(SKILL_MD)
        self.assertLess(text.index(hook.SECTION_START), text.index("### The 6-point check"))
        self.assertLess(text.index("### The 6-point check"), text.index(hook.SECTION_END))

    def test_hook_injects_contract_with_check(self):
        hook = load_hook()
        context = hook.build_context("SessionStart", "SKILL.md", read(SKILL_MD))
        for word in ("**Thorough documentation.**", "**Entertaining caveman voice.**", "### The 6-point check",
                     "6. **Voice and Ug self-check:**", "**Destructive boundaries:**"):
            with self.subTest(word=word):
                self.assertIn(word, context)
        # Hook now inject the whole body, so the line after the contract come along too.
        self.assertIn("**Apply it automatically.**", context)


class ExampleCase(unittest.TestCase):
    '''Three short cartoon-caveman samples right in SKILL.md, with real facts and right Ug.'''

    def setUp(self):
        self.part = section(read(SKILL_MD), "## Caveman at work")
        self.blocks = re.findall(r"```(\w+)\n(.*?)```", self.part, re.S)

    def test_three_languages(self):
        self.assertEqual([lang for lang, _ in self.blocks], ["python", "sh", "js"])

    def test_each_has_voice_and_ug_order(self):
        for lang, body in self.blocks:
            with self.subTest(lang=lang):
                verbs = [v.lower() for v in re.findall(r"\bUg (\w+)", body)]
                self.assertTrue(verbs, "sample has no Ug")
                for verb in verbs:
                    self.assertIn(verb, UG_VERBS)
                # Cartoon flavor: a blunt cry or verdict beside the facts.
                self.assertRegex(body, r"Careful!|Bad\.|Good\.")
                # Question as condition, a core grammar move.
                self.assertRegex(body, r"\w\? ")

    def test_delete_sample_says_what_goes(self):
        body = dict(self.blocks)["sh"]
        for word in ("rm -rf", "INSIDE", "Folder", "itself stays", "no trash, no undo", "Hard link"):
            with self.subTest(word=word):
                self.assertIn(word, flat(body))

    def test_robot_versus_caveman(self):
        body = dict(self.blocks)["js"]
        self.assertIn("Robot English (FAIL)", body)
        self.assertIn("Caveman (PASS)", body)

    def test_python_compiles_and_constant_matches_words(self):
        body = dict(self.blocks)["python"]
        space = {}
        exec(compile(body, "SKILL.md caveman sample", "exec"), space)
        # Comment say 900 s (15 min). Code must agree, or sample teach a wrong number.
        self.assertEqual(space["TOKEN_TTL_S"], 900)

    def test_no_fixture_and_no_license(self):
        for fixture in FIXTURES:
            with self.subTest(fixture=fixture):
                self.assertNotIn(fixture, self.part)
        self.assertNotIn("SPDX-License-Identifier", self.part)


class KeptCase(unittest.TestCase):
    '''Parts the owner said to keep must survive the cut.'''

    def test_scope_ug_leave_alone_opt_out(self):
        text = read(SKILL_MD)
        self.assertIn("Scope follows **purpose**, not syntax.", text)
        self.assertIn("Ug means YOU: the human developer who reads the source code", text)
        leave = flat(section(text, "## Leave alone"))
        self.assertIn('If the project root has `.caveman.json` with `"enabled": false`, write comments as you '
                      "normally would.", leave)
        self.assertIn("[style](references/style.md)", text)

    def test_style_holds_long_samples(self):
        style = read(STYLE_MD)
        samples = section(style, "## Samples")
        for word in ("def pick_shard", "func acquireLock", "function pruneSessions", "Rollback:"):
            with self.subTest(word=word):
                self.assertIn(word, samples)
        self.assertIn("### Ug in full sentences", style)
        self.assertIn("### How deep to go", style)
        self.assertIn("`SKILL.md` wins", style)


class RecordCase(unittest.TestCase):
    def test_change_record_shape(self):
        text = read(os.path.join(REPO, "changes", "skill-alpha2-ponytail-style-redo.md"))
        self.assertTrue(text.startswith("# "))
        spots = [text.index(h) for h in ("\n## What\n", "\n## Why\n", "\n## Verification\n", "\n## Limitations\n")]
        self.assertEqual(spots, sorted(spots))


if __name__ == "__main__":
    unittest.main()
