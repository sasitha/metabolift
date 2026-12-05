import json
import unittest

from helpers import run_cli

import targets


class TestBMR(unittest.TestCase):
    def test_mifflin_male(self):
        # 10*84 + 6.25*182 - 5*40 + 5
        self.assertAlmostEqual(targets.bmr_mifflin(84, 182, 40, "male"), 1782.5)

    def test_mifflin_female(self):
        # 10*60 + 6.25*165 - 5*30 - 161
        self.assertAlmostEqual(targets.bmr_mifflin(60, 165, 30, "female"), 1320.25)

    def test_unspecified_sex_is_midpoint(self):
        m = targets.bmr_mifflin(70, 170, 40, "male")
        f = targets.bmr_mifflin(70, 170, 40, "female")
        self.assertAlmostEqual(targets.bmr_mifflin(70, 170, 40, None), (m + f) / 2)


class TestCompute(unittest.TestCase):
    def base(self, **kw):
        args = dict(age=40, sex="male", height_cm=182, weight_kg=84, activity="light", goal="maintain")
        args.update(kw)
        return targets.compute(**args)

    def test_tdee_and_goal(self):
        t = self.base()
        self.assertEqual(t["tdee_kcal"], round(1782.5 * 1.375))
        self.assertEqual(t["kcal"]["target"], round(1782.5 * 1.375, -1))
        cut = self.base(goal="cut")
        self.assertEqual(cut["kcal"]["target"], round(1782.5 * 1.375 * 0.8, -1))
        bulk = self.base(goal="lean_bulk")
        self.assertEqual(bulk["kcal"]["target"], round(1782.5 * 1.375 * 1.1, -1))

    def test_kcal_audit_range(self):
        t = self.base()
        self.assertEqual(t["kcal"]["max"] - t["kcal"]["min"], 2 * targets.KCAL_TOLERANCE)

    def test_protein_range(self):
        t = self.base()
        self.assertEqual(t["protein"]["min_g"], round(1.6 * 84))
        self.assertEqual(t["protein"]["max_g"], round(2.2 * 84))

    def test_protein_uses_reference_weight_when_bmi_30_plus(self):
        t = self.base(weight_kg=110, height_cm=175)
        ref = 25 * 1.75 ** 2
        self.assertEqual(t["protein"]["min_g"], round(1.6 * ref))
        self.assertTrue(any("reference weight" in w for w in t["warnings"]))

    def test_fibre_and_fat(self):
        t = self.base()
        self.assertGreaterEqual(t["fibre_min_g"], 25)
        self.assertEqual(t["fibre_min_g"], max(25, round(14 * t["kcal"]["target"] / 1000)))
        self.assertGreaterEqual(t["fat"]["min_g"], round(0.6 * 84))
        self.assertGreaterEqual(t["fat"]["range_g"][0], t["fat"]["min_g"])
        self.assertEqual(t["fat"]["sat_fat_max_g"], round(0.10 * t["kcal"]["target"] / 9))

    def test_calorie_floor(self):
        t = targets.compute(age=60, sex="female", height_cm=150, weight_kg=45, activity="sedentary", goal="cut")
        self.assertEqual(t["kcal"]["target"], 1200)
        self.assertTrue(any("safety floor" in w for w in t["warnings"]))

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.base(height_cm=90)
        with self.assertRaises(ValueError):
            self.base(goal="shred")
        with self.assertRaises(ValueError):
            self.base(activity="extreme")


class TestSafety(unittest.TestCase):
    def test_under_18_blocked(self):
        with self.assertRaises(targets.SafetyBlock):
            targets.compute(age=16, sex="male", height_cm=170, weight_kg=60)

    def test_disordered_eating_blocked(self):
        with self.assertRaises(targets.SafetyBlock):
            targets.compute(age=30, sex="female", height_cm=165, weight_kg=60, flags=["disordered_eating"])

    def test_general_mode_blocked(self):
        with self.assertRaises(targets.SafetyBlock):
            targets.compute(age=30, sex="female", height_cm=165, weight_kg=60, nutrition_mode="general")

    def test_insulin_caps_deficit(self):
        t = targets.compute(age=50, sex="male", height_cm=175, weight_kg=90, goal="cut", flags=["insulin"])
        self.assertEqual(t["goal_adjustment_pct"], -10)
        self.assertTrue(any("clinician" in w for w in t["warnings"]))

    def test_sulfonylurea_caps_deficit(self):
        t = targets.compute(age=50, sex="male", height_cm=175, weight_kg=90, goal="cut", flags=["sulfonylurea"])
        self.assertEqual(t["goal_adjustment_pct"], -10)

    def test_pregnancy_no_deficit(self):
        t = targets.compute(age=30, sex="female", height_cm=165, weight_kg=65, goal="cut", flags=["pregnancy"])
        self.assertEqual(t["goal_adjustment_pct"], 0)

    def test_kidney_no_protein_target(self):
        t = targets.compute(age=55, sex="male", height_cm=175, weight_kg=80, flags=["kidney"])
        self.assertIsNone(t["protein"])
        self.assertIn("Set with your clinician", targets.to_markdown(t))


class TestProfileAndCLI(unittest.TestCase):
    def test_default_activity(self):
        self.assertEqual(targets.default_activity("desk", 0), "sedentary")
        self.assertEqual(targets.default_activity("desk", 3), "light")
        self.assertEqual(targets.default_activity("desk", 5), "moderate")
        self.assertEqual(targets.default_activity("manual", 3), "moderate")

    def test_from_profile_missing_fields(self):
        with self.assertRaises(ValueError):
            targets.from_profile({"age": 30})

    def test_cli_json(self):
        code, out, _ = run_cli(targets.main, ["--age", "40", "--sex", "male", "--height-cm", "182",
                                              "--weight-kg", "84", "--goal", "recomp", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["bmr_kcal"], round(1782.5))

    def test_cli_imperial_inputs(self):
        code, out, _ = run_cli(targets.main, ["--age", "45", "--sex", "female", "--height", "5ft5in",
                                              "--weight-lb", "150", "--json"])
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["inputs"]["weight_kg"], 68.0, places=0)

    def test_cli_safety_exit_code(self):
        code, out, err = run_cli(targets.main, ["--age", "15", "--height-cm", "160", "--weight-kg", "50"])
        self.assertEqual(code, 3)
        self.assertEqual(out, "")
        self.assertIn("under 18", err)

    def test_cli_missing_profile_file(self):
        code, _, err = run_cli(targets.main, ["--app-profile", "/nonexistent/profile.json"])
        self.assertEqual(code, 2)

    def test_cli_app_profile(self):
        """A get_profile result, as the skills save it, gives the same numbers as direct values."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps({
                "profile": {"age": 40, "sex": "m", "heightCm": 182, "weightKg": 84, "goal": "recomp",
                            "activityLevel": "light"},
                "targets": {"calories": 2300}, "numbersWithheld": False,
            }))
            code, out, _ = run_cli(targets.main, ["--app-profile", str(path), "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["bmr_kcal"], round(1782.5))
            self.assertEqual(json.loads(out)["kcal"]["target"], 2330)

    def test_cli_app_profile_withheld(self):
        """The server's numbersWithheld wins, even if the profile alone would allow numbers."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            path.write_text(json.dumps({"profile": {"age": 30, "heightCm": 165}, "numbersWithheld": True}))
            code, out, err = run_cli(targets.main, ["--app-profile", str(path)])
            self.assertEqual(code, 3)
            self.assertEqual(out, "")
            self.assertIn("withheld", err)


if __name__ == "__main__":
    unittest.main()
