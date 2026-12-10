# SPDX-License-Identifier: MIT
# Check issue forms, form links and CONTRIBUTING.md all agree. No YAML lib in stdlib, so read lines by hand.
import os
import re
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORMS = os.path.join(REPO, ".github", "ISSUE_TEMPLATE")
# Form file and the one label each must add. Ug change one side? Ug change CONTRIBUTING.md too.
LABELS = {
    "bug.yml": "bug",
    "feature.yml": "enhancement",
    "documentation.yml": "documentation",
    "language-quality.yml": "language-quality",
    "compatibility.yml": "compatibility",
    "qa-finding.yml": "qa",
    "feedback.yml": "feedback",
}
DISCUSSIONS = "https://github.com/lostabet/caveman-comments/discussions"
ADVISORY = "https://github.com/lostabet/caveman-comments/security/advisories/new"


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


class FormCase(unittest.TestCase):
    def test_seven_forms_each_with_its_label(self):
        for name, label in LABELS.items():
            with self.subTest(form=name):
                text = read(".github", "ISSUE_TEMPLATE", name)
                self.assertTrue(text.startswith("# SPDX-License-Identifier: MIT\n"))
                self.assertRegex(text, r"(?m)^name: \S")
                self.assertRegex(text, r"(?m)^description: \S")
                self.assertRegex(text, r"(?m)^labels: \[" + re.escape(label) + r"\]$")
                self.assertRegex(text, r"(?m)^body:$")

    def test_no_stray_forms(self):
        found = {n for n in os.listdir(FORMS) if n.endswith((".yml", ".yaml"))}
        self.assertEqual(found, set(LABELS) | {"config.yml"})

    def test_no_tabs(self):
        # YAML say no to tabs. One tab break whole form, and GitHub show no form at all.
        for name in sorted(os.listdir(FORMS)):
            with self.subTest(form=name):
                self.assertNotIn("\t", read(".github", "ISSUE_TEMPLATE", name))


class ConfigCase(unittest.TestCase):
    def test_links(self):
        text = read(".github", "ISSUE_TEMPLATE", "config.yml")
        self.assertIn("blank_issues_enabled: false", text)
        self.assertIn("name: Questions & Community Discussions", text)
        self.assertIn("url: " + DISCUSSIONS, text)
        self.assertIn("name: Private Vulnerability Reporting", text)
        self.assertIn("url: " + ADVISORY, text)
        self.assertIn("SECURITY.md", text)


class ContributingCase(unittest.TestCase):
    def test_lists_every_label(self):
        text = read("CONTRIBUTING.md")
        for label in LABELS.values():
            with self.subTest(label=label):
                self.assertIn("| `" + label + "` |", text)

    def test_points_to_discussions_and_security(self):
        text = read("CONTRIBUTING.md")
        self.assertIn(DISCUSSIONS, text)
        self.assertIn(ADVISORY, text)
        self.assertIn("(SECURITY.md)", text)
        self.assertIn("issues/new/choose", text)

    def test_keeps_license_and_test_rules(self):
        text = read("CONTRIBUTING.md")
        for words in ("## License of contributions", "Inbound equals outbound", "## Run the tests",
                      "python3 -m unittest discover"):
            with self.subTest(words=words):
                self.assertIn(words, text)


if __name__ == "__main__":
    unittest.main()
