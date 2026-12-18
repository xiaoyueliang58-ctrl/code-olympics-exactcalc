import random
import unittest
from fractions import Fraction

from exactcalc import (
    CalcError,
    Quantity,
    evaluate,
    format_quantity,
    format_result,
)


def ev(s, env=None):
    return evaluate(s, env)


def fmt(s):
    return format_result(evaluate(s))


class ExactnessTests(unittest.TestCase):
    def test_decimal_addition_is_exact(self):
        self.assertEqual(fmt("0.1+0.2"), "0.3")

    def test_third_times_three_is_one(self):
        self.assertEqual(fmt("1/3*3"), "1")

    def test_integer_power(self):
        self.assertEqual(fmt("2^10"), "1024")

    def test_negative_exponent(self):
        self.assertEqual(fmt("2^-2"), "0.25")

    def test_unary_minus_binds_looser_than_power(self):
        self.assertEqual(fmt("-2^2"), "-4")

    def test_parenthesised_negative_power(self):
        self.assertEqual(fmt("(-2)^2"), "4")

    def test_power_is_right_associative(self):
        self.assertEqual(fmt("2^3^2"), "512")

    def test_scientific_notation(self):
        self.assertEqual(fmt("1e3"), "1000")

    def test_small_scientific_notation(self):
        self.assertEqual(fmt("1.5e-3"), "0.0015")

    def test_leading_dot_decimals(self):
        self.assertEqual(fmt(".5+.5"), "1")

    def test_underscore_digit_separator(self):
        self.assertEqual(fmt("1_000+1"), "1001")

    def test_percent_literal(self):
        self.assertEqual(fmt("50%"), "0.5")

    def test_percent_in_product(self):
        self.assertEqual(fmt("200*10%"), "20")

    def test_mod(self):
        self.assertEqual(fmt("10 mod 3"), "1")

    def test_floor_division(self):
        self.assertEqual(fmt("10 // 3"), "3")

    def test_floor_division_rounds_down(self):
        self.assertEqual(fmt("-10 // 3"), "-4")

    def test_implicit_mul_number_paren(self):
        self.assertEqual(fmt("2(3+4)"), "14")

    def test_implicit_mul_paren_paren(self):
        self.assertEqual(fmt("(2)(3)"), "6")

    def test_precedence_mul_before_add(self):
        self.assertEqual(fmt("2+3*4"), "14")

    def test_parentheses_override_precedence(self):
        self.assertEqual(fmt("(2+3)*4"), "20")

    def test_value_is_fraction(self):
        q = ev("0.1+0.2")
        self.assertIsInstance(q, Quantity)
        self.assertEqual(q.value, Fraction(3, 10))

    def test_dimensionless_dims(self):
        self.assertEqual(ev("42").dims, (0, 0, 0, 0, 0))

    def test_zero_power(self):
        self.assertEqual(fmt("5^0"), "1")

    def test_subtraction_and_negation(self):
        self.assertEqual(fmt("3-10"), "-7")
        self.assertEqual(fmt("--5"), "5")


class ComparisonTests(unittest.TestCase):
    def test_less_than_true(self):
        self.assertIs(ev("3<4"), True)
        self.assertEqual(fmt("3<4"), "true")

    def test_less_than_false(self):
        self.assertIs(ev("4<3"), False)
        self.assertEqual(fmt("4<3"), "false")

    def test_unit_less_than(self):
        self.assertIs(ev("3 m < 4 m"), True)

    def test_unit_equality_across_units(self):
        self.assertIs(ev("3 m == 300 cm"), True)

    def test_cross_dimension_equality_false(self):
        self.assertIs(ev("3 m == 3 s"), False)

    def test_greater_equal(self):
        self.assertIs(ev("3>=3"), True)
        self.assertIs(ev("2>=3"), False)

    def test_not_equal(self):
        self.assertIs(ev("3!=4"), True)


class FunctionTests(unittest.TestCase):
    def test_abs(self):
        self.assertEqual(fmt("abs(-3)"), "3")

    def test_sqrt_perfect_square(self):
        self.assertEqual(fmt("sqrt(4)"), "2")

    def test_sqrt_fraction(self):
        self.assertEqual(fmt("sqrt(1/4)"), "0.5")

    def test_floor(self):
        self.assertEqual(fmt("floor(7/2)"), "3")

    def test_ceil(self):
        self.assertEqual(fmt("ceil(7/2)"), "4")

    def test_min_many_args(self):
        self.assertEqual(fmt("min(3,1,2)"), "1")

    def test_max_with_units(self):
        self.assertEqual(fmt("max(3 m, 200 cm)"), "3 m")

    def test_gcd(self):
        self.assertEqual(fmt("gcd(12,18)"), "6")

    def test_lcm(self):
        self.assertEqual(fmt("lcm(4,6)"), "12")

    def test_factorial(self):
        self.assertEqual(fmt("fact(5)"), "120")

    def test_factorial_zero(self):
        self.assertEqual(fmt("fact(0)"), "1")

    def test_floor_negative(self):
        self.assertEqual(fmt("floor(-7/2)"), "-4")


class FormattingTests(unittest.TestCase):
    def test_repeating_decimal_shows_fraction(self):
        self.assertEqual(
            fmt("1/3"), "1/3 (\u22480.333333333333)")

    def test_fraction_style(self):
        q = ev("1/2")
        self.assertEqual(
            format_quantity(q, style="fraction"), "1/2")

    def test_pi_approx_fraction(self):
        self.assertTrue(fmt("22/7").startswith(
            "22/7 (\u22483.142857142857)"))

    def test_negative_repeating(self):
        self.assertTrue(fmt("-1/3").startswith("-1/3"))

    def test_terminating_no_approx(self):
        self.assertEqual(fmt("1/8"), "0.125")

    def test_integer_formatting(self):
        self.assertEqual(fmt("100/10"), "10")

    def test_format_quantity_default(self):
        self.assertEqual(format_quantity(ev("3/2")), "1.5")


class PropertyTests(unittest.TestCase):
    def test_random_fraction_addition(self):
        rng = random.Random(20261219)
        for _ in range(60):
            a, b = rng.randint(-50, 50), rng.randint(-20, 20)
            c, d = rng.randint(-50, 50), rng.randint(-20, 20)
            if b == 0 or d == 0:
                continue
            got = ev(f"{a}/{b} + {c}/{d}").value
            want = Fraction(a, b) + Fraction(c, d)
            self.assertEqual(got, want)

    def test_random_expression_tree(self):
        rng = random.Random(42)

        def gen(depth):
            if depth == 0 or rng.random() < 0.3:
                n = rng.randint(-9, 9)
                return str(n), Fraction(n)
            op = rng.choice("+-*/")
            ls, lv = gen(depth - 1)
            rs, rv = gen(depth - 1)
            if op == "/" and rv == 0:
                rs, rv = "1", Fraction(1)
            # Compute only the chosen op: a dict of all four
            # results would evaluate lv / rv even for other ops
            # and raise ZeroDivisionError when rv == 0.
            if op == "+":
                val = lv + rv
            elif op == "-":
                val = lv - rv
            elif op == "*":
                val = lv * rv
            else:
                val = lv / rv
            return f"({ls} {op} {rs})", val

        for _ in range(60):
            src, want = gen(3)
            self.assertEqual(ev(src).value, want, src)


class ExtraCoreTests(unittest.TestCase):
    def test_abs_fraction(self):
        self.assertEqual(fmt("abs(-1/2)"), "0.5")

    def test_ceil_negative(self):
        self.assertEqual(fmt("ceil(-7/2)"), "-3")


    def test_min_units(self):
        self.assertEqual(ev("min(3 m, 200 cm)").value, 2)

    def test_max_plain(self):
        self.assertEqual(fmt("max(3,1,2)"), "3")

    def test_gcd_zero(self):
        self.assertEqual(fmt("gcd(0,5)"), "5")

    def test_percent_of_fraction(self):
        self.assertEqual(fmt("50%*50%"), "0.25")

    def test_mod_negative_dividend(self):
        self.assertEqual(ev("-10 mod 3").value,
                         Fraction(-10) % 3)

    def test_large_exact_product(self):
        self.assertEqual(fmt("123456789*9"),
                         "1111111101")


if __name__ == "__main__":
    unittest.main()
