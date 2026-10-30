import json
import re
import unittest

import helpers  # noqa: F401

import macros
import render_recipes

DATA = json.loads(macros.RECIPES_PATH.read_text(encoding="utf-8"))
RECIPES = DATA["recipes"]
REQUIRED = {"id", "name", "cuisine", "meal", "diet", "allergens", "batch", "serves", "prep_min",
            "cook_min", "gi", "ingredients", "steps", "macros", "notes"}
ALLERGENS = {"dairy", "egg", "gluten", "soy", "fish", "shellfish", "peanut", "tree-nut", "sesame",
             "mustard", "celery"}
MEALS = {"breakfast", "lunch", "dinner", "snack"}


class TestRecipeData(unittest.TestCase):
    def test_size_and_variety(self):
        self.assertGreaterEqual(len(RECIPES), 15)
        self.assertGreaterEqual(len({r["cuisine"] for r in RECIPES}), 6)
        self.assertTrue(any(r["diet"] == "vegan" for r in RECIPES))
        for meal in MEALS:
            self.assertTrue(any(meal in r["meal"] for r in RECIPES), meal)

    def test_schema(self):
        ids = [r["id"] for r in RECIPES]
        self.assertEqual(len(ids), len(set(ids)), "duplicate ids")
        for r in RECIPES:
            with self.subTest(recipe=r.get("id")):
                self.assertEqual(REQUIRED - set(r), set())
                self.assertRegex(r["id"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertIn(r["diet"], macros.DIET_RANK)
                self.assertTrue(set(r["meal"]) <= MEALS)
                self.assertTrue(set(r["allergens"]) <= ALLERGENS, r["allergens"])
                self.assertIsInstance(r["batch"], bool)
                self.assertIn(r["gi"], ("low", "medium"))
                self.assertGreater(r["serves"], 0)
                self.assertTrue(r["steps"])
                for ing in r["ingredients"]:
                    self.assertIn(ing["section"], macros.SECTIONS)
                    self.assertGreater(ing["qty"], 0)

    def test_kcal_consistent_with_macros(self):
        for r in RECIPES:
            m = r["macros"]
            expected = 4 * m["protein"] + 4 * m["carbs"] + 9 * m["fat"] - 2 * m["fibre"]
            with self.subTest(recipe=r["id"]):
                self.assertLessEqual(abs(m["kcal"] - expected), 0.03 * expected)
                self.assertLessEqual(m["sat_fat"], m["fat"])
                self.assertLessEqual(m["fibre"], m["carbs"])

    def test_heart_and_glucose_rules(self):
        for r in RECIPES:
            m = r["macros"]
            with self.subTest(recipe=r["id"]):
                # Sanity cap per recipe; the 10%-of-energy limit applies to the whole day (macros.py audit).
                self.assertLessEqual(9 * m["sat_fat"], 0.22 * m["kcal"])
                if "snack" not in r["meal"] or m["kcal"] > 300:
                    self.assertGreaterEqual(m["protein"], 18)

    def test_no_brand_names_in_recipe_data(self):
        text = json.dumps(DATA).lower()
        for brand in ("lee kum kee", "maekrua", "kikkoman", "tesco", "walmart"):
            self.assertNotIn(brand, text)

    def test_library_in_sync(self):
        expected = render_recipes.render(list(macros.load_recipes().values()))
        actual = render_recipes.OUT_PATH.read_text(encoding="utf-8")
        self.assertEqual(actual, expected, "run python3 scripts/render_recipes.py")

    def test_library_has_every_recipe(self):
        text = render_recipes.OUT_PATH.read_text(encoding="utf-8")
        for r in RECIPES:
            self.assertIn(f"## {r['name']}", text)
        self.assertEqual(len(re.findall(r"^### Macros per serving", text, re.M)), len(RECIPES))


if __name__ == "__main__":
    unittest.main()
