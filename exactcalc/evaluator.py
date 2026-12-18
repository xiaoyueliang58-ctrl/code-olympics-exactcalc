"""Public evaluation entry point, built-in functions, formatting.

Formatting never uses floats: terminating decimals print exactly,
non-terminating values print as a fraction plus a 12-decimal
approximation computed with integer arithmetic.
"""

import math
from fractions import Fraction

from .errors import CalcError
from .units import Quantity, describe_dims

FUNCTIONS = {
    "abs", "sqrt", "floor", "ceil", "min", "max",
    "gcd", "lcm", "fact",
}


def evaluate(source, env=None):
    """Evaluate ``source`` exactly; return a Quantity or bool.

    ``x = 3 m`` stores into ``env`` when one is given.  Every
    user-input failure raises CalcError and nothing else.
    """
    from .parser import Parser  # lazy: parser imports this module

    if not isinstance(source, str):
        raise CalcError("expression must be text")
    try:
        return Parser(source, env).parse()
    except CalcError as err:
        if err.source is None:
            err.source = source
        raise
    except RecursionError:
        raise CalcError("expression nested too deeply", 0, source)
    except (ValueError, ZeroDivisionError, OverflowError) as err:
        # Defensive net: user input must only ever raise CalcError.
        raise CalcError(str(err) or "invalid expression", 0, source)


def _require_quantity(value, name, pos):
    if not isinstance(value, Quantity):
        raise CalcError(f"{name} needs a quantity, not a boolean", pos)
    return value


def _check_count(name, args, lo, hi, pos):
    if not lo <= len(args) <= hi:
        want = str(lo) if lo == hi else f"{lo} or more"
        raise CalcError(
            f"{name} takes {want} argument(s), got {len(args)}", pos)


def _dimensionless_int(value, name, pos):
    q = _require_quantity(value, name, pos)
    if not q.is_dimensionless or q.value.denominator != 1:
        raise CalcError(
            f"{name} needs dimensionless integers", pos)
    return q.value.numerator


def _sqrt(q, pos):
    if q.value < 0:
        raise CalcError("sqrt of a negative number", pos)
    if any(exp % 2 for exp in q.dims):
        raise CalcError(
            "sqrt needs even dimension exponents in exact mode", pos)
    num, den = q.value.numerator, q.value.denominator
    root_num, root_den = math.isqrt(num), math.isqrt(den)
    if root_num * root_num != num or root_den * root_den != den:
        raise CalcError(
            "sqrt is exact only: not a perfect-square rational", pos)
    dims = tuple(exp // 2 for exp in q.dims)
    return Quantity(Fraction(root_num, root_den), dims)


def apply_function(name, args, pos):
    """Dispatch a built-in function; all failures are CalcError."""
    if name in ("abs", "sqrt", "floor", "ceil", "fact"):
        _check_count(name, args, 1, 1, pos)
    elif name in ("min", "max", "gcd", "lcm"):
        _check_count(name, args, 1, 10 ** 9, pos)
    if name == "fact":
        n = _dimensionless_int(args[0], name, pos)
        if not 0 <= n <= 1000:
            raise CalcError("fact needs an integer from 0 to 1000", pos)
        return Quantity(math.factorial(n))
    if name in ("gcd", "lcm"):
        ints = [_dimensionless_int(a, name, pos) for a in args]
        fn = math.gcd if name == "gcd" else math.lcm
        return Quantity(fn(*ints))
    quantities = [_require_quantity(a, name, pos) for a in args]
    if name in ("min", "max"):
        first = quantities[0]
        for q in quantities[1:]:
            if q.dims != first.dims:
                raise CalcError(
                    f"dimension mismatch: {name} needs matching "
                    f"dimensions: {describe_dims(first.dims)} vs "
                    f"{describe_dims(q.dims)}", pos)
        pick = min if name == "min" else max
        best = pick(quantities, key=lambda q: q.value)
        return Quantity(best.value, first.dims,
                        first.display_label, first.display_factor)
    q = quantities[0]
    if name == "abs":
        return Quantity(abs(q.value), q.dims,
                        q.display_label, q.display_factor)
    if name == "sqrt":
        return _sqrt(q, pos)
    if name in ("floor", "ceil"):
        if not q.is_dimensionless:
            raise CalcError(
                f"{name} needs a dimensionless value, not "
                f"{describe_dims(q.dims)}", pos)
        fn = math.floor if name == "floor" else math.ceil
        return Quantity(fn(q.value))
    raise CalcError(f"unknown function {name!r}", pos)


def _terminating_decimal(value):
    """Exact decimal string, or None if the decimal repeats."""
    num, den = value.numerator, value.denominator
    twos = fives = 0
    while den % 2 == 0:
        den //= 2
        twos += 1
    while den % 5 == 0:
        den //= 5
        fives += 1
    if den != 1:
        return None
    places = max(twos, fives)
    scaled = num * 2 ** (places - twos) * 5 ** (places - fives)
    sign = "-" if scaled < 0 else ""
    digits = str(abs(scaled)).rjust(places + 1, "0")
    if places == 0:
        return sign + digits
    whole, frac = digits[:-places], digits[-places:]
    return f"{sign}{whole}.{frac.rstrip('0') or '0'}"


def _approximation(value):
    """12-decimal approximation via integer rounding (half up)."""
    scaled, rem = divmod(abs(value.numerator) * 10 ** 12,
                         value.denominator)
    if 2 * rem >= value.denominator:
        scaled += 1
    sign = "-" if value < 0 else ""
    digits = str(scaled).rjust(13, "0")
    return f"{sign}{digits[:-12]}.{digits[-12:]}"


def format_quantity(q, style="decimal"):
    """Format a Quantity: exact decimal, or fraction + approximation.

    style="fraction" forces fraction display (1/2, not 0.5).
    """
    if style not in ("decimal", "fraction"):
        raise ValueError(f"unknown style {style!r}")
    value = q.display_value
    if value.denominator == 1:
        text = str(value.numerator)
    elif style == "fraction":
        text = f"{value.numerator}/{value.denominator}"
    else:
        decimal = _terminating_decimal(value)
        if decimal is not None:
            text = decimal
        else:
            text = (f"{value.numerator}/{value.denominator} "
                    f"(≈{_approximation(value)})")
    if q.display_label:
        text += " " + q.display_label
    return text


def format_result(result):
    """Format an evaluate() result: Quantity or bool."""
    if isinstance(result, bool):
        return "true" if result else "false"
    return format_quantity(result)
