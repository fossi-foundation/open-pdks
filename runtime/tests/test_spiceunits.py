import importlib.util
import math
import unittest
from pathlib import Path


SPICEUNITS_PATH = Path(__file__).resolve().parents[1] / "spiceunits.py"
SPEC = importlib.util.spec_from_file_location("spiceunits", SPICEUNITS_PATH)
spiceunits = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(spiceunits)

spice_unit_convert = spiceunits.spice_unit_convert
spice_unit_unconvert = spiceunits.spice_unit_unconvert


class SquaredUnitConversionTests(unittest.TestCase):
    def assertConvertsTo(self, unit, value, expected, restrict=""):
        result = spice_unit_convert([unit, value], restrict)
        self.assertIsInstance(result, str)
        self.assertTrue(
            math.isclose(float(result), expected, rel_tol=1e-12, abs_tol=0.0),
            "%r != %r" % (result, expected),
        )

    def test_prefixed_squared_units_numeric(self):
        self.assertConvertsTo("cm\u00b2", 1, 1e-4)
        self.assertConvertsTo("\u00b5m\u00b2", 1, 1e-12)
        self.assertConvertsTo("mm\u00b2", 2, 2e-6)
        self.assertConvertsTo("mV\u00b2", 3, 3e-6)

    def test_prefixed_squared_units_numeric_strings(self):
        self.assertConvertsTo("cm\u00b2", "1", 1e-4)
        self.assertConvertsTo("cm\u00b2", "1.0", 1e-4)
        self.assertConvertsTo("\u00b5m\u00b2", "1.0", 1e-12)
        self.assertConvertsTo("mm\u00b2", "2", 2e-6)
        self.assertConvertsTo("mV\u00b2", "3.0", 3e-6)

    def test_unprefixed_squared_meter(self):
        self.assertConvertsTo("m\u00b2", 2, 2.0)
        self.assertConvertsTo("m\u00b2", "2", 2.0)
        self.assertConvertsTo("m\u00b2", "2.5", 2.5)

    def test_zero_and_negative_squared_values(self):
        self.assertConvertsTo("cm\u00b2", 0, 0.0)
        self.assertConvertsTo("cm\u00b2", "0", 0.0)
        self.assertConvertsTo("mm\u00b2", -2, -2e-6)
        self.assertConvertsTo("m\u00b2", -3, -3.0)

    def test_squared_conversion_respects_restriction(self):
        self.assertConvertsTo("cm\u00b2", 1, 1e-4, restrict="distance")
        self.assertConvertsTo("mV\u00b2", 3, 3e-6, restrict="voltage")
        with self.assertRaises(ValueError):
            spice_unit_convert(["cm\u00b2", 1], restrict="time")

    def test_linear_conversion_unchanged(self):
        result = spice_unit_convert(["cm", 5])
        self.assertIsInstance(result, str)
        self.assertAlmostEqual(float(result), 0.05, places=12)
        self.assertAlmostEqual(float(spice_unit_convert(["mm", "2"])), 0.002, places=12)
        self.assertEqual(spice_unit_convert(["m", 5]), 5)
        self.assertEqual(spice_unit_convert(["", 7]), 7)

    def test_unconvert_round_trip_scalar_and_list(self):
        self.assertAlmostEqual(spice_unit_unconvert(["cm\u00b2", 1e-4]), 1.0, places=12)
        self.assertAlmostEqual(spice_unit_unconvert(["mm\u00b2", 2e-6]), 2.0, places=12)

        converted = float(spice_unit_convert(["mm\u00b2", "2"]))
        self.assertAlmostEqual(spice_unit_unconvert(["mm\u00b2", converted]), 2.0, places=12)

        result = spice_unit_unconvert(["mm\u00b2", [2e-6, 3e-6]])
        self.assertIsInstance(result, list)
        self.assertAlmostEqual(result[0], 2.0, places=12)
        self.assertAlmostEqual(result[1], 3.0, places=12)


if __name__ == "__main__":
    unittest.main()
