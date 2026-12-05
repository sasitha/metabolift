import json
import re
import unittest

from helpers import ROOT

import profile_io
import targets

CONTRACT = ROOT / "contract"
SCHEMA = json.loads((CONTRACT / "profile.schema.json").read_text())
CASES = json.loads((CONTRACT / "profile-cases.json").read_text())


def validate(value, schema, path="$"):
    """Checks the JSON Schema subset the contract uses. Returns a list of errors."""
    if "$ref" in schema:
        schema = {**SCHEMA["$defs"][schema["$ref"].rsplit("/", 1)[1]], **{k: v for k, v in schema.items() if k != "$ref"}}
    errors = []
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    kind = schema.get("type")
    checks = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "boolean": lambda v: isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    }
    if kind and not checks[kind](value):
        return errors + [f"{path}: expected {kind}"]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above {schema['maximum']}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10**9):
            errors.append(f"{path}: length out of range")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: doesn't match {schema['pattern']}")
    if isinstance(value, list):
        if len(value) > schema.get("maxItems", 10**9):
            errors.append(f"{path}: too many items")
        if schema.get("uniqueItems") and len(set(map(json.dumps, value))) != len(value):
            errors.append(f"{path}: items not unique")
        for i, item in enumerate(value):
            errors += validate(item, schema.get("items", {}), f"{path}[{i}]")
    if isinstance(value, dict):
        for key, sub in value.items():
            if key in schema.get("properties", {}):
                errors += validate(sub, schema["properties"][key], f"{path}.{key}")
    return errors


class TestSchema(unittest.TestCase):
    def test_validator_rejects_bad_values(self):
        self.assertTrue(validate({"goal": "cut"}, SCHEMA))
        self.assertTrue(validate({"age": 12}, SCHEMA))
        self.assertTrue(validate({"safetyFlags": ["insulin", "insulin"]}, SCHEMA))
        self.assertTrue(validate({"eatingWindow": "noon"}, SCHEMA))
        self.assertFalse(validate({"goal": "muscle", "age": 40, "eatingWindow": "10:00-18:00"}, SCHEMA))

    def test_safety_flags_match_plugin(self):
        self.assertEqual(SCHEMA["properties"]["safetyFlags"]["items"]["enum"], list(profile_io.SAFETY_FLAGS))

    def test_goal_values_map_to_targets(self):
        self.assertEqual(set(profile_io.GOAL_TO_WIRE), set(targets.GOAL_ADJUST))
        self.assertEqual(sorted(profile_io.GOAL_TO_WIRE.values()), sorted(SCHEMA["properties"]["goal"]["enum"]))

    def test_experience_and_sex_values(self):
        self.assertEqual(sorted(profile_io.EXPERIENCE_TO_WIRE.values()), sorted(SCHEMA["properties"]["experience"]["enum"]))
        self.assertEqual(sorted([*profile_io.SEX_TO_WIRE.values(), "x"]), sorted(SCHEMA["properties"]["sex"]["enum"]))

    def test_example_profile_is_valid(self):
        """The save_profile example in shared/profile-schema.md matches the contract."""
        doc = (ROOT / "shared" / "profile-schema.md").read_text()
        example = json.loads(doc.split("```json\n", 1)[1].split("```", 1)[0])
        self.assertEqual(validate(example["profile"], SCHEMA), [])
        local = profile_io.from_wire(example["profile"])
        self.assertIn("kcal", targets.from_profile(local))


class TestConversions(unittest.TestCase):
    def test_cases(self):
        for case in CASES["conversions"]:
            with self.subTest(case=case["name"]):
                self.assertEqual(profile_io.to_wire(case["plugin"]), case["wire"])
                self.assertEqual(profile_io.from_wire(case["wire"]), case["plugin"])
                self.assertEqual(validate(case["wire"], SCHEMA), [])

    def test_unknown_backend_keys_survive_a_round_trip(self):
        wire = {"goal": "muscle", "diets": ["Halal"], "avoid": "mushrooms", "preferredStore": "paknsave"}
        self.assertEqual(profile_io.to_wire(profile_io.from_wire(wire)), wire)

    def test_batch_cook_alone_sets_meal_prep(self):
        self.assertEqual(profile_io.from_wire({"batchCook": True})["meal_prep"], "batch")
        self.assertEqual(profile_io.from_wire({"batchCook": False})["meal_prep"], "daily")

    def test_local_only_and_empty_fields_are_not_sent(self):
        wire = profile_io.to_wire({"name": "Sam", "created": "2026-01-01", "country": None, "goal": "cut"})
        self.assertEqual(wire, {"goal": "lose"})


class TestSafetyState(unittest.TestCase):
    def test_cases(self):
        for case in CASES["safety"]:
            p = case["profile"]
            got = profile_io.safety_state(p.get("age"), p.get("safetyFlags"), p.get("nutritionMode"), p.get("eatingWindow"))
            exp = case["expect"]
            with self.subTest(case=case["name"]):
                self.assertEqual(got["safety_flags"], exp["safetyFlags"])
                self.assertEqual(got["nutrition_mode"], exp["nutritionMode"])
                self.assertEqual(got["numbers_withheld"], exp["numbersWithheld"])
                if "eatingWindow" in exp:
                    self.assertEqual(got["eating_window"], exp["eatingWindow"])

    def test_withheld_profiles_get_no_targets(self):
        """targets.py and the contract agree on when numbers are withheld."""
        base = {"age": 30, "sex": "female", "height_cm": 165, "weight_kg": 63, "activity_level": "light", "goal": "recomp"}
        for case in CASES["safety"]:
            p = case["profile"]
            local = {**base, **profile_io.from_wire({k: v for k, v in p.items() if k != "goal"})}
            if "age" not in p:
                local["age"] = base["age"]
            withheld = profile_io.profile_safety(local)["numbers_withheld"]
            with self.subTest(case=case["name"]):
                if withheld:
                    with self.assertRaises(targets.SafetyBlock):
                        targets.from_profile(local)
                else:
                    self.assertIn("kcal", targets.from_profile(local))


if __name__ == "__main__":
    unittest.main()
