import json
import tempfile
import unittest
from pathlib import Path

from helpers import run_cli

import macros
import targets

RECIPES = macros.load_recipes()
TARGETS = targets.compute(age=34, sex="female", height_cm=165, weight_kg=63, activity="light", goal="recomp")

SHAKE = {"name": "Whey shake", "macros": {"protein": 24, "carbs": 3, "fat": 2}}
GOOD_DAY = {"day": "Mon", "items": [
    {"recipe": "overnight-oats-berries"},
    {"recipe": "thai-basil-chicken"},
    {"recipe": "miso-salmon-traybake"},
    {"recipe": "post-workout-shake"},
    {"recipe": "chilli-garlic-edamame", "servings": 0.5},
]}
LOW_DAY = {"day": "Tue", "items": [{"recipe": "egg-veg-muffins"}, SHAKE]}


class TestSums(unittest.TestCase):
    def test_recipe_item_scales_with_servings(self):
        one = macros.item_macros({"recipe": "dal-tadka-spinach"}, RECIPES)
        two = macros.item_macros({"recipe": "dal-tadka-spinach", "servings": 2}, RECIPES)
        for k in macros.FIELDS:
            self.assertAlmostEqual(two[k], 2 * one[k])

    def test_adhoc_item_kcal_default(self):
        m = macros.item_macros(SHAKE, RECIPES)
        self.assertEqual(m["kcal"], 4 * 24 + 4 * 3 + 9 * 2)
        self.assertEqual(m["fibre"], 0)

    def test_errors(self):
        with self.assertRaises(ValueError):
            macros.item_macros({"recipe": "does-not-exist"}, RECIPES)
        with self.assertRaises(ValueError):
            macros.item_macros({"name": "x", "macros": {"protein": 1}}, RECIPES)
        with self.assertRaises(ValueError):
            macros.item_macros({"name": "x"}, RECIPES)
        with self.assertRaises(ValueError):
            macros.audit({"days": []}, RECIPES)


class TestAudit(unittest.TestCase):
    def test_flags_low_day_not_good_day(self):
        result = macros.audit({"days": [GOOD_DAY, LOW_DAY]}, RECIPES, TARGETS)
        good, low = result["days"]
        self.assertEqual(good["flags"], [], good)
        self.assertTrue(any(f.startswith("protein") for f in low["flags"]))
        self.assertTrue(any(f.startswith("kcal") for f in low["flags"]))
        self.assertTrue(any(f.startswith("fibre") for f in low["flags"]))
        self.assertEqual(result["days_flagged"], 1)

    def test_weekly_average(self):
        result = macros.audit({"days": [GOOD_DAY, LOW_DAY]}, RECIPES, TARGETS)
        p = [d["totals"]["protein"] for d in result["days"]]
        self.assertAlmostEqual(result["average"]["protein"], round(sum(p) / 2, 1))

    def test_no_targets_no_flags(self):
        result = macros.audit({"days": [LOW_DAY]}, RECIPES, None)
        self.assertEqual(result["days"][0]["flags"], [])

    def test_kidney_profile_skips_protein_flag(self):
        t = targets.compute(age=55, sex="male", height_cm=175, weight_kg=80, flags=["kidney"])
        result = macros.audit({"days": [LOW_DAY]}, RECIPES, t)
        self.assertFalse(any(f.startswith("protein") for f in result["days"][0]["flags"]))

    def test_markdown(self):
        md = macros.audit_markdown(macros.audit({"days": [GOOD_DAY]}, RECIPES, TARGETS))
        self.assertIn("| Mon |", md)
        self.assertIn("**Weekly avg**", md)


class TestGrocery(unittest.TestCase):
    def test_scaling_and_sections(self):
        plan = {"days": [{"day": "Mon", "items": [{"recipe": "turkey-black-bean-chili", "servings": 3}, SHAKE]}]}
        g = macros.grocery(plan, RECIPES)
        turkey = next(i for i in g["proteins"] if i["item"].startswith("lean turkey"))
        self.assertEqual(turkey["qty"], 380)  # 750 g * 3/6 = 375, rounded up to 10 g
        self.assertEqual(g["other"], [{"item": "Whey shake", "qty": 1, "unit": "x"}])
        self.assertEqual(list(g)[0], "proteins")

    def test_combines_same_ingredient(self):
        plan = {"days": [{"day": d, "items": [{"recipe": "overnight-oats-berries"}]} for d in ("Mon", "Tue")]}
        g = macros.grocery(plan, RECIPES)
        oats = next(i for i in g["pantry"] if i["item"] == "rolled oats")
        self.assertEqual(oats["qty"], 100)

    def test_markdown(self):
        md = macros.grocery_markdown(macros.grocery({"days": [GOOD_DAY]}, RECIPES))
        self.assertIn("### Proteins", md)
        self.assertIn("- chicken thighs, skinless boneless: 150 g", md)
        self.assertIn("- spring onions: 1\n", md)  # 0.5 rounds up to a whole item


class TestList(unittest.TestCase):
    def test_diet_filter_is_hierarchical(self):
        vegan = macros.list_recipes(RECIPES, diet="vegan")
        self.assertTrue(vegan and all(r["diet"] == "vegan" for r in vegan))
        veg = macros.list_recipes(RECIPES, diet="vegetarian")
        self.assertTrue(all(r["diet"] in ("vegan", "vegetarian") for r in veg))
        self.assertGreater(len(veg), len(vegan))

    def test_allergen_exclusion(self):
        ids = {r["id"] for r in macros.list_recipes(RECIPES, exclude=["peanut"])}
        self.assertNotIn("bun-ga-noodle-salad", ids)

    def test_meal_and_batch(self):
        rows = macros.list_recipes(RECIPES, meal="breakfast", batch=True)
        self.assertTrue(rows and all(r["batch"] and "breakfast" in r["meal"] for r in rows))


class TestCLI(unittest.TestCase):
    def test_audit_and_grocery_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.json"
            plan.write_text(json.dumps({"days": [GOOD_DAY, LOW_DAY]}))
            tfile = Path(tmp) / "targets.json"
            tfile.write_text(json.dumps(TARGETS))
            code, out, _ = run_cli(macros.main, ["audit", str(plan), "--targets", str(tfile), "--json"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["days_flagged"], 1)
            code, out, _ = run_cli(macros.main, ["grocery", str(plan)])
            self.assertEqual(code, 0)
            self.assertIn("### Produce", out)

    def test_audit_withheld_for_general_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan = Path(tmp) / "plan.json"
            plan.write_text(json.dumps({"days": [GOOD_DAY]}))
            prof = Path(tmp) / "profile.json"
            prof.write_text(json.dumps({"profile": {"age": 30, "heightCm": 165, "weightKg": 60, "nutritionMode": "general"}}))
            code, out, _ = run_cli(macros.main, ["audit", str(plan), "--app-profile", str(prof)])
            self.assertEqual(code, 3)
            self.assertEqual(out, "")

    def test_show_and_list(self):
        code, out, _ = run_cli(macros.main, ["show", "post-workout-shake", "--servings", "2"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["macros"]["protein"], 66)
        code, out, _ = run_cli(macros.main, ["list", "--diet", "vegan"])
        self.assertIn("gochujang-tofu-bowls", out)
        self.assertEqual(run_cli(macros.main, ["show", "nope"])[0], 2)


if __name__ == "__main__":
    unittest.main()
