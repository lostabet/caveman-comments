# SPDX-License-Identifier: MIT
# Tests for full skill injection in the context hooks (`hooks/caveman_comments_context.py` and
# its inline twin in `.claude-plugin/marketplace.json`).
#
# What this file check:
#   - BodyCase: SessionStart and SubagentStart get the WHOLE `SKILL.md` body (front matter cut,
#     nothing else cut), inside `<EXTREMELY_IMPORTANT>` tags, built the very way the module doc
#     say. Body is found here a second, simpler way, so test does not just trust the hook.
#   - EdgeCase: odd skill files. No front matter: whole file is body. Front matter never closed,
#     or marker lines gone or out of order: hook print nothing, say why on stderr, exit 0.
#     A `---` line deep in the body stay in.
#   - PromptCase: UserPromptSubmit get the short punchy reminder: persona, both mandatory
#     goals, Ug, normal-English list. Far shorter than the long text.
#   - TwinCase: inline marketplace code print byte-for-byte the same as the script on those odd
#     files too, honor `.caveman.json` opt-out, exit 0, and hold no char that break shell or
#     Python quoting.
#   - GateCase: still no `PostToolUse` or `Stop` hook anywhere we ship.
#
# Needs: Python 3.9+ and its own library. No net. All writes go in temp folders that vanish
# after. Ug run this only through the project test runner.
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True

SCRIPT = os.path.join(REPO, "hooks", "caveman_comments_context.py")
SKILL_DIR = os.path.join(REPO, "skills", "caveman-comments")
SKILL_MD = os.path.join(SKILL_DIR, "SKILL.md")
EVENTS = ("SessionStart", "SubagentStart", "UserPromptSubmit")
LONG_EVENTS = ("SessionStart", "SubagentStart")


def load_hook():
    # Load hook script by path under its own name, so it no clash with other test files that
    # load the same script. `hooks/` is not a package, so no plain import.
    spec = importlib.util.spec_from_file_location("caveman_hook_for_full_injection_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hook = load_hook()


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def write(path, text):
    # `newline=""` keep CRLF as CRLF, so Windows line end tests get real CRLF bytes.
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def body_by_lines(text):
    # Second way to find the body: walk lines. Line 1 is `---`? Skip till the next `---` line.
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0] == "---":
        lines = lines[lines.index("---", 1) + 1:]
    return "\n".join(lines).strip()


class Base(unittest.TestCase):
    # Shared kit. `setUp` make a fresh temp project folder (gone after each test) and point
    # `CLAUDE_PROJECT_DIR` at it, so a real `.caveman.json` somewhere else never leak in.
    # `call` run `hook.main` in-process with fake streams and give back (exit code, stdout,
    # stderr). `context` also check the JSON shape and give back just the injected text.
    # `skill_copy` write a changed `SKILL.md` into the temp folder and give back its path.
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = os.path.realpath(temp.name)
        self.env = {"CLAUDE_PROJECT_DIR": self.project}

    def call(self, argv, payload="{}"):
        out, err = io.StringIO(), io.StringIO()
        code = hook.main(argv, io.StringIO(payload), out, err, self.env)
        return code, out.getvalue(), err.getvalue()

    def context(self, event, path=SKILL_MD):
        code, out, err = self.call([event, "--skill", path])
        self.assertEqual(code, 0, err)
        found = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(found["hookEventName"], event)
        return found["additionalContext"]

    def skill_copy(self, text, name="SKILL.md"):
        path = os.path.join(self.project, "skill", name)
        write(path, text)
        return path


class BodyCase(Base):
    def test_exact_long_text(self):
        body = body_by_lines(read_text(SKILL_MD))
        want = ("<EXTREMELY_IMPORTANT>\n" + hook.SESSION_HEAD.format(path=SKILL_MD) + "\n\n" + body + "\n\n"
                + hook.SESSION_TAIL + "\n</EXTREMELY_IMPORTANT>")
        for event in LONG_EVENTS:
            with self.subTest(event=event):
                self.assertEqual(self.context(event), want)

    def test_every_part_of_the_skill_is_there(self):
        text = self.context("SessionStart")
        body = body_by_lines(read_text(SKILL_MD))
        self.assertIn(body, text)
        # Every heading and every Red Flags row, not just the contract.
        for line in body.splitlines():
            if line.startswith("#") or line.startswith("| "):
                with self.subTest(line=line[:50]):
                    self.assertIn(line, text)
        for words in ("**You are Caveman.**", "## Red Flags", "### Caveman grammar", "## Caveman at work",
                      "## Leave alone", "references/style.md", "TOKEN_TTL_S"):
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_front_matter_is_cut(self):
        text = self.context("SubagentStart")
        for line in read_text(SKILL_MD).split("\n---\n", 1)[0].splitlines()[1:]:
            with self.subTest(line=line[:30]):
                self.assertNotIn(line, text.splitlines())
        # Body start right after the head line and one blank line.
        self.assertEqual(text.split("\n\n", 1)[1].splitlines()[0], "# Caveman Comments")

    def test_tags_appear_once_and_wrap_it_all(self):
        text = self.context("SessionStart")
        self.assertEqual(text.count(hook.WRAP_OPEN), 1)
        self.assertEqual(text.count(hook.WRAP_CLOSE), 1)
        self.assertEqual((hook.WRAP_OPEN, hook.WRAP_CLOSE), ("<EXTREMELY_IMPORTANT>", "</EXTREMELY_IMPORTANT>"))
        self.assertIn("mandatory", text.splitlines()[1])

    def test_skill_edit_shows_up_next_run(self):
        path = self.skill_copy(read_text(SKILL_MD).replace("## Leave alone", "## Leave alone (edited)"))
        self.assertIn("## Leave alone (edited)", self.context("SessionStart", path))


class EdgeCase(Base):
    def quiet(self, path):
        for event in EVENTS:
            with self.subTest(event=event):
                code, out, err = self.call([event, "--skill", path])
                self.assertEqual((code, out), (0, ""))
                self.assertIn("no usable rules in " + path, err)

    def test_no_front_matter_means_whole_file(self):
        body = body_by_lines(read_text(SKILL_MD))
        path = self.skill_copy("\n" + body + "\n")
        self.assertIn("\n\n" + body + "\n\n", self.context("SessionStart", path))

    def test_rule_line_in_body_stays(self):
        text = read_text(SKILL_MD).replace("## Red Flags", "---\n\n## Red Flags")
        path = self.skill_copy(text)
        self.assertIn("---\n\n## Red Flags", self.context("SessionStart", path))

    def test_empty_front_matter(self):
        body = body_by_lines(read_text(SKILL_MD))
        path = self.skill_copy("---\n---\n" + body)
        self.assertIn(body, self.context("SessionStart", path))

    def test_unclosed_front_matter_is_quiet(self):
        self.quiet(self.skill_copy(read_text(SKILL_MD).replace("\n---\n", "\n", 1)))

    def test_missing_or_swapped_markers_are_quiet(self):
        text = read_text(SKILL_MD)
        broken = (text.replace(hook.SECTION_START, "## Contract"),
                  text.replace(hook.SECTION_END, "Apply it."),
                  # END only before START: not a real skill.
                  text.replace(hook.SECTION_END, "x").replace("# Caveman Comments\n", "# Caveman Comments\n"
                                                              + hook.SECTION_END + "\n"))
        for number, bad in enumerate(broken):
            with self.subTest(number=number):
                self.quiet(self.skill_copy(bad, "SKILL{}.md".format(number)))

    def test_crlf_gives_same_text(self):
        path = self.skill_copy(read_text(SKILL_MD).replace("\n", "\r\n"))
        for event in EVENTS:
            with self.subTest(event=event):
                self.assertEqual(self.context(event, path), self.context(event).replace(SKILL_MD, path))


class PromptCase(Base):
    def test_reminder_words(self):
        text = self.context("UserPromptSubmit")
        for words in ("You are Caveman", "funny cartoon caveman", "careful engineer", "equally mandatory",
                      "thorough documentation", "exit codes", "side effects", "whether any undo exists",
                      "five-year-old", "no slang", "Ug in every instruction", "never Ug for the narrator",
                      "6-point check", "stay in normal English", SKILL_MD):
            with self.subTest(words=words):
                self.assertIn(words, text)
        self.assertNotIn(hook.WRAP_OPEN, text)

    def test_reminder_is_short(self):
        short = self.context("UserPromptSubmit")
        long_text = self.context("SessionStart")
        self.assertLess(len(short), 1500)
        self.assertLess(len(short) * 4, len(long_text))


class TwinCase(Base):
    def setUp(self):
        super().setUp()
        self.full_env = dict(os.environ, CLAUDE_PROJECT_DIR=self.project, PYTHONDONTWRITEBYTECODE="1")

    def pair(self, event, skill_text):
        root = os.path.join(self.project, "cache-" + str(len(os.listdir(self.project))))
        os.makedirs(root)
        if skill_text is not None:
            write(os.path.join(root, "SKILL.md"), skill_text)
        inline = subprocess.run([sys.executable, "-I", "-c", hook.INLINE_PROGRAM, event, root], input="{}",
                                capture_output=True, text=True, timeout=60, env=self.full_env)
        script = subprocess.run([sys.executable, "-I", SCRIPT, event, "--skill", os.path.join(root, "SKILL.md")],
                                input="{}", capture_output=True, text=True, timeout=60, env=self.full_env)
        return inline, script

    def test_same_output_on_odd_files(self):
        text = read_text(SKILL_MD)
        cases = {
            "real": text,
            "crlf": text.replace("\n", "\r\n"),
            "no front matter": body_by_lines(text),
            "unclosed": text.replace("\n---\n", "\n", 1),
            "no marker": text.replace(hook.SECTION_END, "x"),
            "missing": None,
        }
        for name, skill_text in cases.items():
            for event in EVENTS:
                with self.subTest(case=name, event=event):
                    inline, script = self.pair(event, skill_text)
                    self.assertEqual(inline.returncode, 0, inline.stderr)
                    self.assertEqual(script.returncode, 0, script.stderr)
                    self.assertEqual(inline.stdout, script.stdout)
                    if name in ("real", "crlf", "no front matter"):
                        self.assertIn("EXTREMELY_IMPORTANT" if event != "UserPromptSubmit" else "You are Caveman",
                                      json.loads(inline.stdout)["hookSpecificOutput"]["additionalContext"])
                    else:
                        self.assertEqual(inline.stdout, "")
                        self.assertIn("no usable rules", inline.stderr)

    def test_opt_out_still_silences_twin(self):
        write(os.path.join(self.project, ".caveman.json"), '{"enabled": false}')
        for event in EVENTS:
            with self.subTest(event=event):
                inline, script = self.pair(event, read_text(SKILL_MD))
                self.assertEqual((inline.returncode, inline.stdout, inline.stderr), (0, "", ""))
                self.assertEqual((script.returncode, script.stdout, script.stderr), (0, "", ""))

    def test_text_constants_are_quote_safe(self):
        for name in ("SESSION_HEAD", "SESSION_TAIL", "PROMPT_TEXT", "WRAP_OPEN", "WRAP_CLOSE", "SECTION_START",
                     "SECTION_END"):
            value = getattr(hook, name)
            for bad in ('"', "'", "$", "`", "\\"):
                with self.subTest(name=name, bad=bad):
                    self.assertNotIn(bad, value)
            with self.subTest(name=name):
                self.assertIn(value, hook.INLINE_PROGRAM)

    def test_marketplace_carries_new_program(self):
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as handle:
            entry = json.load(handle)["plugins"][0]
        self.assertEqual(entry["hooks"], hook.plugin_hooks())
        for event, groups in entry["hooks"].items():
            with self.subTest(event=event):
                self.assertIn("EXTREMELY_IMPORTANT", groups[0]["hooks"][0]["command"])


class GateCase(unittest.TestCase):
    def test_no_checker_events(self):
        docs = [json.loads(read_text(os.path.join(REPO, "hooks", "hooks.json")))["hooks"]]
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json"), encoding="utf-8") as handle:
            docs.append(json.load(handle)["plugins"][0]["hooks"])
        for doc in docs:
            self.assertEqual(set(doc), set(EVENTS))

    def test_unknown_events_stay_quiet(self):
        out, err = io.StringIO(), io.StringIO()
        for event in ("PostToolUse", "Stop"):
            with self.subTest(event=event):
                self.assertEqual(hook.main([event, "--skill", SKILL_MD], io.StringIO("{}"), out, err, {}), 0)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
