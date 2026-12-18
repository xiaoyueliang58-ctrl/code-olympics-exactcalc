import random
import unittest

from exactcalc import CalcError, evaluate


def ev(s, env=None):
    return evaluate(s, env)


class HostileTests(unittest.TestCase):
    def bad(self, src, needle=None):
        with self.assertRaises(CalcError) as cm:
            ev(src)
        if needle is not None:
            self.assertIn(needle, str(cm.exception).lower())

    def test_empty_input(self):
        self.bad("")

    def test_whitespace_only(self):
        self.bad("   ")

    def test_dimension_mismatch_add(self):
        self.bad("3 m + 2 s", "dimension")

    def test_dimension_mismatch_convert(self):
        self.bad("3 km to s")

    def test_division_by_zero(self):
        self.bad("1/0")

    def test_mod_by_zero(self):
        self.bad("1 mod 0")

    def test_zero_negative_power(self):
        self.bad("0^-1")

    def test_sqrt_irrational_not_exact(self):
        self.bad("sqrt(2)", "exact")

    def test_sqrt_negative(self):
        self.bad("sqrt(-1)")

    def test_unknown_name(self):
        self.bad("unknownname")

    def test_unknown_unit_named(self):
        with self.assertRaises(CalcError) as cm:
            ev("3 blargh")
        self.assertIn("blargh", str(cm.exception))

    def test_dangling_operator(self):
        self.bad("2 +")

    def test_unclosed_paren(self):
        self.bad("(2+3")

    def test_number_number_no_implicit(self):
        self.bad("2 3")

    def test_assign_to_unit(self):
        self.bad("m = 3")

    def test_assign_to_keyword(self):
        self.bad("to = 3")

    def test_abs_no_args(self):
        self.bad("abs()")

    def test_abs_too_many_args(self):
        self.bad("abs(1,2)")

    def test_floor_rejects_units(self):
        self.bad("floor(3 m)")

    def test_fractional_exponent(self):
        self.bad("2^0.5", "integer")

    def test_exponent_limit(self):
        self.bad("2^1001", "exponent")

    def test_power_tower_rejected(self):
        self.bad("9^9^9")

    def test_deep_nesting_rejected(self):
        self.bad("(" * 150 + "1" + ")" * 150)

    def test_overlong_input_rejected(self):
        self.bad("1" * 10001)

    def test_illegal_character(self):
        self.bad("3 $ 4")

    def test_double_dot_number(self):
        self.bad("1..2")

    def test_malformed_number_at_end_of_input(self):
        # Regression: "1e"/"8.e" used to leak IndexError from the
        # lexer's exponent scan instead of raising CalcError.
        for src in ("1e", "8.e", "1e+", "1_", "1._5"):
            with self.subTest(src=src):
                self.bad(src, "malformed")

    def test_valid_scientific_notation_still_parses(self):
        self.assertEqual(ev("1e3").value, 1000)
        self.assertEqual(ev("1e+3").value, 1000)
        self.assertEqual(ev("1e-3").value, ev("0.001").value)
        self.assertEqual(ev("1.5e3").value, 1500)

    def test_fuzz_only_raises_calc_error(self):
        rng = random.Random(42)
        alphabet = "0123456789.+-*/^()%<>=! abcdefghkmstox_"
        for _ in range(3000):
            src = "".join(rng.choice(alphabet)
                          for _ in range(rng.randint(0, 40)))
            try:
                evaluate(src, {})
            except CalcError:
                pass
            # Any other exception propagates and fails the test.

    def test_gcd_non_integer(self):
        self.bad("gcd(1.5, 3)")

    def test_factorial_negative(self):
        self.bad("fact(-1)")

    def test_factorial_limit(self):
        self.bad("fact(1001)")

    def test_error_render_has_caret(self):
        with self.assertRaises(CalcError) as cm:
            ev("3 m + 2 s")
        text = str(cm.exception)
        self.assertIn("^", text)
        self.assertIn("3 m + 2 s", text)

    def test_more_syntax_errors(self):
        for src in (")", "2 * * 3", ",", "2,,3"):
            with self.subTest(src=src):
                self.bad(src)

    def test_more_dimension_errors(self):
        for src in ("3 m - 2 s", "3 kg + 2 m",
                    "3 m < 4 s", "2 L + 3 kg"):
            with self.subTest(src=src):
                self.bad(src)


if __name__ == "__main__":
    unittest.main()
