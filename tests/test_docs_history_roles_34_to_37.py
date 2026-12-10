# SPDX-License-Identifier: MIT
# Check the history page keep every old role and add four new owner jobs, 34 to 37, for 37 in all.
# Also check the alpha-2 proof files lose their home paths, and that the proof page tell truth: old public
# commit 9689938 still hold those paths, and a new fix commit no wipe that.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = "DEVELOPMENT_HISTORY.md"
PROOF = "docs/qa/alpha-2/README.md"
SESSIONS = "docs/qa/alpha-2/sessions"
# New four jobs, in page order. Ug: if you rename one, rename it here too.
LATE_FOUR = ("Acceptance Authority", "Change Control Board Chair", "Chief Product Purpose Officer",
             "Data Protection Officer")
# Old words that must live on. Each one stand for a part of the story that must not be lost.
KEPT = ("That makes 28 roles in all", "That makes 33 roles in all, every one held by Nate: the 28 above and these five.",
        "Nate held all 28 roles", "33 in all", "28 titles", "Role (29-33)", "Director of Evidence Preservation",
        "Standards and Interoperability Officer", "CFO & Sole Financier", "What Nate contributed",
        "Distribution: what Nate contributed", "The docstring exclusion", "The distribution requirements failure",
        "Rubber-stamping, probation and remedial QA training", "Token consumption", "The titles are a joke.")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    return " ".join(text.split())


def part(text, head):
    # Cut one part, from its head line down to next head of same or more rank.
    level = len(head) - len(head.lstrip("#"))
    start = text.index(head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def grid(body, first):
    # Rows of the md grid whose top row start with `first`, as lists of cells. Skip the dash row.
    lines = body.splitlines()
    at = next(i for i, line in enumerate(lines) if line.startswith("| " + first + " |"))
    rows = []
    for line in lines[at:]:
        if not line.startswith("|"):
            break
        if rows and set(line) <= set("|-: "):
            continue
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


class RoleCase(unittest.TestCase):
    def setUp(self):
        self.text = read(HISTORY)
        self.body = part(self.text, "### Four more: owner appointments for `0.1.0-alpha.2`")

    def test_four_new_roles_in_order_with_reasons(self):
        rows = grid(self.body, "Role (34-37)")
        self.assertEqual(rows[0], ["Role (34-37)", "Why it became necessary"])
        self.assertEqual([row[0] for row in rows[1:]], list(LATE_FOUR))
        for role, why in rows[1:]:
            with self.subTest(role=role):
                self.assertGreater(len(why.split()), 15)

    def test_each_new_role_appears_once(self):
        for role in LATE_FOUR:
            with self.subTest(role=role):
                self.assertEqual(len(re.findall(r"^\| " + re.escape(role) + r" \|", self.text, re.M)), 1)

    def test_total_is_37(self):
        text = flat(self.text)
        self.assertIn("That makes 37 roles in all, every one held by Nate: the 33 above and these four.", text)
        self.assertIn("he picked up 37 titles", text)
        self.assertIn("37 in all", flat(part(self.text, "### Three AIs and one human")))
        self.assertNotIn("picked up 33 titles", text)

    def test_new_part_sits_after_the_distribution_roles(self):
        five = self.text.index("### Five more: evidence, community and distribution\n")
        four = self.text.index("### Four more: owner appointments for `0.1.0-alpha.2`\n")
        gifts = self.text.index("### What Nate contributed\n")
        self.assertLess(five, four)
        self.assertLess(four, gifts)

    def test_new_roles_point_at_real_records(self):
        for target in ("docs/QA_HISTORY.md", "docs/ENFORCEMENT_GATE.md", "docs/qa/alpha-2/README.md"):
            with self.subTest(target=target):
                self.assertIn("](" + target, self.body)
                self.assertTrue(os.path.isfile(os.path.join(REPO, *target.split("/"))))
        self.assertIn("\n## Phase 12: Product Owner QA process correction\n", read("docs/QA_HISTORY.md"))
        self.assertIn("\n## Path redaction after publication\n", read(PROOF))


class KeptCase(unittest.TestCase):
    def test_old_history_kept(self):
        text = flat(read(HISTORY))
        for words in KEPT:
            with self.subTest(words=words):
                self.assertIn(words, text)

    def test_every_old_section_kept(self):
        heads = re.findall(r"^#{2,3} .+$", read(HISTORY), re.M)
        for head in ("## Version 1: an engine", "## Where the requirements were misunderstood",
                     "## What testing revealed", "## What the reference comparison showed",
                     "## Why the minimal skill became the product", "## What was given up",
                     "## The diagnostic series and the `Ug` convention",
                     "## The docstring exclusion: an AI requirements interpretation failure",
                     "## The distribution requirements failure", "## Lessons",
                     "## The human in the loop: one owner, many hats",
                     "### Five more: evidence, community and distribution", "### What Nate contributed",
                     "### Distribution: what Nate contributed", "### Three AIs and one human",
                     "### Separation of responsibilities", "### Why a human had to do this",
                     "### Token consumption", "## Further reading"):
            with self.subTest(head=head):
                self.assertIn(head, heads)

    def test_old_lessons_kept_and_new_one_added(self):
        body = part(read(HISTORY), "## Lessons")
        numbers = [int(n) for n in re.findall(r"^(\d+)\. ", body, re.M)]
        self.assertEqual(numbers, list(range(1, 9)))
        self.assertIn("does not erase what earlier public commits already hold", flat(body))


class RedactionCase(unittest.TestCase):
    def transcripts(self):
        top = os.path.join(REPO, *SESSIONS.split("/"))
        return sorted(name for name in os.listdir(top) if name.startswith("claude-"))

    def test_claude_transcripts_use_home_mark(self):
        # Three Claude runs held the five paths. Each must now say <home>/.claude, and no run folder home.
        total = 0
        names = self.transcripts()
        self.assertEqual(names, ["claude-npx-c", "claude-npx-py", "claude-plugin-js"])
        for name in names:
            text = read(SESSIONS + "/" + name + "/SESSION_TRANSCRIPT.jsonl")
            with self.subTest(session=name):
                self.assertNotIn("/home/", text)
                self.assertNotIn("sessions/" + name + "/home", text)
                total += text.count("<home>/.claude/")
        self.assertEqual(total, 5)

    def test_transcripts_still_parse_line_by_line(self):
        # Swap must not break the JSON. Each line still one whole thing.
        import json
        for name in self.transcripts():
            for number, line in enumerate(read(SESSIONS + "/" + name + "/SESSION_TRANSCRIPT.jsonl").splitlines(), 1):
                if line.strip():
                    with self.subTest(session=name, line=number):
                        json.loads(line)

    def test_proof_page_says_old_history_stays(self):
        body = flat(part(read(PROOF), "## Path redaction after publication"))
        for words in ("`9689938`", "`origin/alpha2-candidate`", "does not erase the earlier public history",
                      "was deliberately not rewritten", "`<home>`", "`tests/test_docs_token_redaction.py`"):
            with self.subTest(words=words):
                self.assertIn(words, body)
        self.assertNotIn("/home/", body)


if __name__ == "__main__":
    unittest.main()
