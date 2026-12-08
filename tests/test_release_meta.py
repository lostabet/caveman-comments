# SPDX-License-Identifier: MIT
# the parts list stays true to the code
import json
import os
import unittest

from tests import lexkit  # noqa: F401  adds the scripts dir to the path
import cave

TOP = os.path.join(os.path.dirname(__file__), "..")


def read(*parts):
    with open(os.path.join(TOP, *parts), "rb") as file:
        return file.read()


class PartsListCase(unittest.TestCase):
    def test_same_version(self):
        packs = json.loads(read("sbom.spdx.json"))["packages"]
        self.assertEqual(packs[0]["versionInfo"], cave.__version__)

    def test_license_text_is_whole(self):
        self.assertEqual(read("LICENSES", "MIT.txt").split(), read("LICENSE").split())
        self.assertEqual(read("LICENSES", "LicenseRef-CMUdict.txt").split(),
                         read("skill", "caveman-comments", "data", "cmudict.LICENSE").split())


if __name__ == "__main__":
    unittest.main()
