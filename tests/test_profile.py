import json
import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401

import profile_io


def write(tmp, data):
    path = Path(tmp) / "profile.json"
    path.write_text(json.dumps(data))
    return path


class TestLoadAppProfile(unittest.TestCase):
    def test_get_profile_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = profile_io.load_app_profile(write(tmp, {
                "profile": {"goal": "muscle", "sex": "f", "age": 34, "heightCm": 165, "weightKg": 63,
                            "trainingDaysPerWeek": 3, "experience": "new", "safetyFlags": ["insulin"]},
                "targets": {"calories": 2100}, "numbersWithheld": False, "userId": "u1",
            }))
        self.assertEqual(app["profile"]["goal"], "lean_bulk")
        self.assertEqual(app["profile"]["days_per_week"], 3)
        self.assertEqual(app["profile"]["experience"], "beginner")
        self.assertEqual(app["profile"]["sex"], "female")
        self.assertEqual(profile_io.flags(app["profile"]), ["insulin"])
        self.assertFalse(app["numbers_withheld"])
        self.assertEqual(app["targets"], {"calories": 2100})

    def test_bare_profile_uses_the_shared_safety_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = profile_io.load_app_profile(write(tmp, {"age": 16, "goal": "muscle"}))
        self.assertTrue(app["numbers_withheld"])
        self.assertIsNone(app["targets"])

    def test_server_withholding_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = profile_io.load_app_profile(write(tmp, {"profile": {"age": 30}, "numbersWithheld": True}))
        self.assertTrue(app["numbers_withheld"])

    def test_local_rules_apply_even_if_the_server_flag_is_missing_or_wrong(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = profile_io.load_app_profile(write(tmp, {"profile": {"safetyFlags": ["disordered_eating"]}, "numbersWithheld": False}))
        self.assertTrue(app["numbers_withheld"])

    def test_not_an_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                profile_io.load_app_profile(write(tmp, ["nope"]))


class TestHelpers(unittest.TestCase):
    def test_flags_and_lists(self):
        self.assertEqual(profile_io.flags({"safety_flags": ["Insulin", " heart "]}), ["insulin", "heart"])
        self.assertEqual(profile_io.flags({}), [])
        self.assertEqual(profile_io.as_list(None), [])
        self.assertEqual(profile_io.as_list("x"), ["x"])


if __name__ == "__main__":
    unittest.main()
