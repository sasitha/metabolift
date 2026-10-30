import os
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401

import profile_io

SAMPLE = """---
schema_version: 1
name:
age: 42
weight_kg: 81.5
units: metric
eating_window: "09:00-19:00"
batch_cook: true
equipment: home_dumbbells
cuisines: [thai, mexican, levantine]
safety_flags: []
# a comment
---

## Notes
Free text.
"""


class TestParse(unittest.TestCase):
    def setUp(self):
        front, self.body = profile_io.split_frontmatter(SAMPLE)
        self.p = profile_io.parse_frontmatter(front)

    def test_types(self):
        self.assertEqual(self.p["age"], 42)
        self.assertEqual(self.p["weight_kg"], 81.5)
        self.assertIsNone(self.p["name"])
        self.assertIs(self.p["batch_cook"], True)
        self.assertEqual(self.p["equipment"], "home_dumbbells")

    def test_colon_in_value(self):
        self.assertEqual(self.p["eating_window"], "09:00-19:00")

    def test_lists(self):
        self.assertEqual(self.p["cuisines"], ["thai", "mexican", "levantine"])
        self.assertEqual(self.p["safety_flags"], [])

    def test_body_kept(self):
        self.assertIn("Free text.", self.body)

    def test_flags_helper(self):
        self.assertEqual(profile_io.flags({"safety_flags": ["Insulin", "kidney"]}), ["insulin", "kidney"])
        self.assertEqual(profile_io.flags({"safety_flags": "pregnancy"}), ["pregnancy"])
        self.assertEqual(profile_io.flags({}), [])

    def test_errors(self):
        with self.assertRaises(ValueError):
            profile_io.split_frontmatter("no frontmatter")
        with self.assertRaises(ValueError):
            profile_io.split_frontmatter("---\nage: 3\n")
        with self.assertRaises(ValueError):
            profile_io.parse_frontmatter("not a key value line")
        with self.assertRaises(ValueError):
            profile_io.parse_frontmatter("Bad-Key: 1")


class TestLookup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.home = root / "home" / ".metabolift"
        self.project = root / "project"
        self.project.mkdir(parents=True)
        self.old = os.environ.get("METABOLIFT_HOME")
        os.environ["METABOLIFT_HOME"] = str(self.home)

    def tearDown(self):
        if self.old is None:
            os.environ.pop("METABOLIFT_HOME", None)
        else:
            os.environ["METABOLIFT_HOME"] = self.old
        self.tmp.cleanup()

    def test_none_found(self):
        self.assertIsNone(profile_io.find_profile(self.project))
        self.assertEqual(profile_io.data_dir(self.project), self.home)

    def test_home_then_local_override(self):
        self.home.mkdir(parents=True)
        (self.home / "profile.md").write_text(SAMPLE)
        self.assertEqual(profile_io.find_profile(self.project), self.home / "profile.md")
        local = self.project / ".metabolift"
        local.mkdir()
        (local / "profile.md").write_text(SAMPLE)
        self.assertEqual(profile_io.find_profile(self.project), local / "profile.md")
        self.assertEqual(profile_io.data_dir(self.project), local)

    def test_load_profile(self):
        self.home.mkdir(parents=True)
        path = self.home / "profile.md"
        path.write_text(SAMPLE)
        self.assertEqual(profile_io.load_profile(path)["age"], 42)


if __name__ == "__main__":
    unittest.main()
