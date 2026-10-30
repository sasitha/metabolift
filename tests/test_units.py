import unittest

from helpers import run_cli

import units


class TestUnits(unittest.TestCase):
    def test_mass(self):
        self.assertAlmostEqual(units.lb_to_kg(100), 45.359237)
        self.assertAlmostEqual(units.kg_to_lb(units.lb_to_kg(172.4)), 172.4)
        self.assertAlmostEqual(units.convert(1, "oz", "g"), 28.349523125)

    def test_length(self):
        self.assertAlmostEqual(units.ft_in_to_cm(5, 10), 177.8)
        self.assertEqual(units.cm_to_ft_in(177.8), (5, 10.0))
        self.assertEqual(units.cm_to_ft_in(182.88), (6, 0.0))

    def test_volume_energy_glucose(self):
        self.assertAlmostEqual(units.convert(2, "cup", "ml"), 480)
        self.assertAlmostEqual(units.convert(1, "tbsp", "tsp"), 3)
        self.assertAlmostEqual(units.convert(100, "kcal", "kj"), 418.4)
        self.assertAlmostEqual(units.convert(5.5, "mmol", "mgdl"), 99.0)

    def test_parse_height(self):
        for text in ("5ft10in", "5'10\"", "5 ft 10", "5ft10"):
            self.assertAlmostEqual(units.parse_height(text), 177.8, msg=text)
        self.assertAlmostEqual(units.parse_height("178"), 178)
        self.assertAlmostEqual(units.parse_height("1.78m"), 178)
        self.assertAlmostEqual(units.parse_height("70in"), 177.8)
        with self.assertRaises(ValueError):
            units.parse_height("tall")

    def test_bad_conversions(self):
        with self.assertRaises(ValueError):
            units.convert(1, "kg", "cm")
        with self.assertRaises(ValueError):
            units.convert(1, "stone", "kg")

    def test_cli(self):
        self.assertEqual(run_cli(units.main, ["170", "lb", "kg"])[1].strip(), "77.1")
        self.assertEqual(run_cli(units.main, ["5ft10in", "cm", "cm"])[1].strip(), "177.8")
        self.assertEqual(run_cli(units.main, ["kg"])[0], 2)


if __name__ == "__main__":
    unittest.main()
