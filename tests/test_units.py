import unittest
from fractions import Fraction

from exactcalc import evaluate, format_result


def ev(s, env=None):
    return evaluate(s, env)


def fmt(s):
    return format_result(evaluate(s))


class ConversionTests(unittest.TestCase):
    def test_km_to_m(self):
        self.assertEqual(fmt("3 km to m"), "3000 m")

    def test_m_to_km(self):
        self.assertEqual(fmt("1500 m to km"), "1.5 km")

    def test_h_to_min(self):
        self.assertEqual(fmt("2 h to min"), "120 min")

    def test_gib_to_mib(self):
        self.assertEqual(fmt("1 GiB to MiB"), "1024 MiB")

    def test_kb_to_b_decimal(self):
        self.assertEqual(fmt("1 KB to B"), "1000 B")

    def test_inch_to_cm_exact(self):
        self.assertEqual(fmt("1 in to cm"), "2.54 cm")

    def test_lb_to_oz(self):
        self.assertEqual(fmt("1 lb to oz"), "16 oz")

    def test_kmh_to_ms(self):
        self.assertEqual(
            fmt("60 km/h to m/s"),
            "50/3 (\u224816.666666666667) m/s")

    def test_bare_unit(self):
        self.assertEqual(fmt("km to m"), "1000 m")

    def test_day_to_h(self):
        self.assertEqual(fmt("1 day to h"), "24 h")

    def test_litre_to_ml(self):
        self.assertEqual(fmt("1 L to mL"), "1000 mL")

    def test_alias_hours(self):
        self.assertEqual(fmt("2 hours to min"), "120 min")

    def test_alias_metres(self):
        self.assertEqual(fmt("3 metres to cm"), "300 cm")

    def test_display_value_and_label(self):
        q = ev("1500 m to km")
        self.assertEqual(q.display_value, Fraction(3, 2))
        self.assertEqual(q.display_label, "km")

    def test_base_value_in_metres(self):
        self.assertEqual(ev("3 km").value, Fraction(3000))


class UnitArithmeticTests(unittest.TestCase):
    def test_add_keeps_left_unit(self):
        self.assertEqual(fmt("3 m + 200 cm"), "5 m")

    def test_add_keeps_left_unit_cm(self):
        self.assertEqual(fmt("200 cm + 3 m"), "500 cm")

    def test_scalar_times_unit(self):
        self.assertEqual(fmt("3 m * 2"), "6 m")

    def test_speed_from_division(self):
        self.assertEqual(fmt("6 m / 2 s"), "3 m/s")

    def test_same_dims_cancel(self):
        self.assertEqual(fmt("6 m / 3 m"), "2")

    def test_area_power(self):
        self.assertEqual(fmt("(3 m)^2"), "9 m^2")

    def test_subtract_units(self):
        self.assertEqual(fmt("5 m - 200 cm"), "3 m")

    def test_length_dims(self):
        self.assertEqual(ev("3 m").dims, (1, 0, 0, 0, 0))

    def test_speed_dims(self):
        self.assertEqual(ev("6 m / 2 s").dims, (1, 0, -1, 0, 0))

    def test_implicit_unit_mul(self):
        self.assertEqual(fmt("2 km"), "2 km")


class VariableTests(unittest.TestCase):
    def test_assignment_stores_in_env(self):
        env = {}
        evaluate("x = 3 m", env)
        self.assertIn("x", env)

    def test_variable_reuse(self):
        env = {}
        evaluate("x = 3 m", env)
        got = format_result(evaluate("x * 2", env))
        self.assertEqual(got, "6 m")

    def test_implicit_mul_variable(self):
        env = {}
        evaluate("x = 3 m", env)
        got = format_result(evaluate("2 x", env))
        self.assertEqual(got, "6 m")

    def test_reassignment(self):
        env = {}
        evaluate("x = 1", env)
        evaluate("x = 2", env)
        self.assertEqual(
            format_result(evaluate("x", env)), "2")


class RoundTripTests(unittest.TestCase):
    def check(self, x, u, v):
        q = ev(f"{x} {u} to {v} to {u}")
        self.assertEqual(q.display_value, Fraction(x))

    def test_roundtrip_km_m(self):
        for x in (1, 3, 17):
            self.check(x, "km", "m")

    def test_roundtrip_h_s(self):
        for x in (1, 2, 9):
            self.check(x, "h", "s")

    def test_roundtrip_gib_mib(self):
        for x in (1, 4, 16):
            self.check(x, "GiB", "MiB")

    def test_roundtrip_lb_oz(self):
        for x in (1, 5, 12):
            self.check(x, "lb", "oz")


if __name__ == "__main__":
    unittest.main()
