# SPDX-License-Identifier: MIT
# Check all 28 hats, the 14 things Nate gave, and who did which job.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY = "DEVELOPMENT_HISTORY.md"
PAGE = "docs/QA_HISTORY.md"
CHANGE = "changes/docs-roles-and-attribution.md"

OLD_ROLES = ("Founder", "Product Owner", "Project Lead", "Creative Director", "QA Lead", "Senior QA Analyst",
             "Requirements Engineer", "Release Manager", "Technical Editor", "Scope Control Manager",
             "AI Supervisor", "Chief Common Sense Officer", "Department of Redundancy Prevention",
             "CFO & Sole Financier", "Angel Investor", "Legal Affairs Coordinator", "AI Systems Architect",
             "AI Training and Development Manager", "Director of User Acceptance Testing",
             "Subject Matter Expert", "End-User Experience Director")
NEW_ROLES = ("Professor of English", "Professor of Philosophy", "Director of Semantic Analysis",
             "Chief Requirements Interpretation Officer", "Chief Translator",
             "Director of Engineering Documentation", "Technical Documentation Standards Officer")

# Each gift: a bold tag in the tale, and the full line in the QA page table.
GIFTS = (
    ("Contaminated and repetitive acceptance testing",
     "Identifying contaminated and repetitive acceptance testing"),
    ("Component-by-component fault isolation",
     "Introducing component-by-component fault isolation, based on conventional PC hardware troubleshooting"),
    ("Accuracy is not communication",
     "Establishing that technical accuracy does not necessarily equal effective or correct communication"),
    ("The missing Creative Director",
     "Identifying the absence of Creative Director involvement in stylistic evaluation"),
    ("Option F", "Establishing the preferred creative direction through his selection of Option F"),
    ("The `Ug` reader convention", "Inventing the `Ug` reader convention"),
    ("Prompted translation versus automatic behavior",
     "Correcting the distinction between explicitly prompted translation and persistent, automatic skill behavior"),
    ("Three practical acceptance tests",
     "Designing the three practical acceptance tests based on software he has personally written and used"),
    ("AI source-code documentation falls short",
     "Identifying the inadequacy of naturally generated AI source-code documentation"),
    ("Meaningless HTML section comments",
     "Identifying the meaningless HTML section comments in the earlier acceptance test"),
    ("Comments and docstrings are the same kind of thing",
     "Identifying the semantic equivalence of comments and docstrings"),
    ("Purpose, not syntax", "Establishing the need to classify documentation by purpose rather than syntax"),
    ("Documentation first", "Establishing the documentation-first product direction"),
    ("An engineering documentation standard",
     "Establishing the engineering documentation standard underpinning the revised skill"),
)

JOBS = {
    "Nate": ("Ownership", "creative direction", "requirements", "oversight", "acceptance decisions",
             "release authorization"),
    "Gemini": ("Research", "experimental testing", "test setup preparation", "independent technical verification"),
    "Claude": ("Production implementation", "development testing", "authorized release execution"),
    "ChatGPT": ("Consultation", "critical analysis", "requirements formulation"),
}

LEAKS = (r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", r"(?:/home/|/Users/|[A-Za-z]:\\Users\\|~/)",
         r"(?:\bsk-[\w-]{16,}|\bgh[pousr]_\w{20,}|\bgithub_pat_\w+|\bAKIA[0-9A-Z]{16}\b|PRIVATE KEY)",
         r"(?i)\b(?:harness|worktree|headless worker|dispatcher|ralph)")


def read(name):
    with open(os.path.join(REPO, *name.split("/")), encoding="utf-8") as handle:
        return handle.read()


def flat(text):
    return " ".join(text.split())


def part(text, head):
    # Cut out one part, from its head to the next head of same or more rank.
    level = len(head) - len(head.lstrip("#"))
    start = text.index(head + "\n")
    stop = re.compile(r"^#{1,%d} " % level, re.M).search(text, start + len(head) + 1)
    return text[start:stop.start() if stop else len(text)]


def role_rows(text):
    # Grab first cell of each row in the "Role" tables, and skip all else.
    rows = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.strip().splitlines()
        if lines and lines[0].strip() == "| Role | Why it became necessary |":
            rows += [re.match(r"^\| ([^|]+?) \|", line).group(1) for line in lines[2:]]
    return rows


class RoleCase(unittest.TestCase):
    def test_all_28_roles_in_role_tables(self):
        rows = role_rows(read(HISTORY))
        for role in OLD_ROLES + NEW_ROLES:
            with self.subTest(role=role):
                self.assertEqual(rows.count(role), 1)
        self.assertEqual(len(OLD_ROLES), 21)
        self.assertEqual(len(NEW_ROLES), 7)
        self.assertEqual(sorted(rows), sorted(OLD_ROLES + NEW_ROLES))

    def test_each_role_has_a_reason(self):
        for line in read(HISTORY).splitlines():
            match = re.match(r"^\| ([^|]+?) \| ([^|]+) \|$", line)
            if match and match.group(1) in OLD_ROLES + NEW_ROLES:
                with self.subTest(role=match.group(1)):
                    self.assertGreater(len(match.group(2).split()), 8)

    def test_count_is_28_and_old_count_gone(self):
        text = flat(read(HISTORY))
        self.assertIn("28 titles", text)
        self.assertIn("28 roles in all, every one held by Nate", text)
        self.assertIn("Nate held all 28 roles", text)
        self.assertNotRegex(text.lower(), r"\beighteen\b")
        self.assertIn("all 28 roles", flat(read(PAGE)))


class GiftCase(unittest.TestCase):
    def test_fourteen_numbered_gifts_credited_to_nate(self):
        body = part(read(HISTORY), "### What Nate contributed")
        self.assertIn("came from Nate, not from the AI team", flat(body))
        items = re.findall(r"^(\d+)\. \*\*(.+?)\.\*\*", body, re.M)
        self.assertEqual([int(n) for n, _ in items], list(range(1, 15)))
        self.assertEqual([tag for _, tag in items], [tag for tag, _ in GIFTS])
        self.assertEqual(len(GIFTS), 14)

    def test_qa_page_table_credits_all_fourteen(self):
        body = part(read(PAGE), "## Who originated what, and who did what")
        self.assertIn("came from Nate, not from the AI team collectively", flat(body))
        rows = re.findall(r"^\| ([^|]+?) \| [^|]+ \|$", body, re.M)
        self.assertEqual(rows[0], "Contribution by Nate")
        self.assertEqual(rows[1:], [line for _, line in GIFTS])

    def test_qa_page_lists_new_part(self):
        text = read(PAGE)
        self.assertIn("[Who originated what, and who did what](#who-originated-what-and-who-did-what)", text)
        self.assertIn("](../DEVELOPMENT_HISTORY.md#what-nate-contributed)", text)
        self.assertIn("\n### What Nate contributed\n", read(HISTORY))


class JobCase(unittest.TestCase):
    def test_four_way_split_in_history(self):
        body = part(read(HISTORY), "### Separation of responsibilities")
        cells = dict(re.findall(r"^\| (\w+) \| ([^|]+) \|$", body, re.M))
        self.assertEqual(sorted(cells), sorted(JOBS) + ["Party"])
        for who, duties in JOBS.items():
            for duty in duties:
                with self.subTest(who=who, duty=duty):
                    self.assertIn(duty, cells[who])

    def test_four_way_split_in_qa_page(self):
        body = flat(part(read(PAGE), "## Who originated what, and who did what"))
        for who, duties in JOBS.items():
            match = re.search(r"\*\*%s:?\*\*:?(.*?)(?=- \*\*|$)" % who, body)
            self.assertIsNotNone(match, who)
            for duty in duties:
                with self.subTest(who=who, duty=duty):
                    self.assertIn(duty.lower(), match.group(1).lower())

    def test_only_nate_decides(self):
        text = flat(read(HISTORY))
        for words in ("Nate decided what the requirements were", "only Nate authorized a release",
                      "only Nate accepted it", "Antigravity is the agent through which Gemini did its work"):
            with self.subTest(words=words):
                self.assertIn(words, text)


class LeakCase(unittest.TestCase):
    def test_no_leaks(self):
        for name in (HISTORY, PAGE, CHANGE):
            for shape in LEAKS:
                with self.subTest(doc=name, shape=shape):
                    self.assertIsNone(re.search(shape, read(name)))


if __name__ == "__main__":
    unittest.main()
