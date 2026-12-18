"""Units registry and the Quantity type.

A Quantity stores an exact Fraction value in base units (m, kg, s,
B, L) plus a dimension vector.  Display label/factor remember how
the user wrote it (e.g. km) so results print in familiar units.
"""

from fractions import Fraction

from .errors import CalcError

# Dimension order everywhere: length, mass, time, data, volume.
Dims = tuple
DIM_NAMES = ("length", "mass", "time", "data", "volume")
BASE_LABELS = ("m", "kg", "s", "B", "L")
DIMENSIONLESS = (0, 0, 0, 0, 0)


def canonical_label(dims):
    """Base-unit label such as 'm/s', 'm^2', 'kg*m/s^2' or ''."""
    num, den = [], []
    for label, exp in zip(BASE_LABELS, dims):
        if exp > 0:
            num.append(label if exp == 1 else f"{label}^{exp}")
        elif exp < 0:
            den.append(label if exp == -1 else f"{label}^{-exp}")
    if not den:
        return "*".join(num)
    return ("*".join(num) or "1") + "/" + "*".join(den)


def describe_dims(dims):
    """Human name for error messages, e.g. 'length' or 'length/time'."""
    if dims == DIMENSIONLESS:
        return "dimensionless"
    for i, exp in enumerate(dims):
        if exp == 1 and sum(abs(e) for e in dims) == 1:
            return DIM_NAMES[i]
    num, den = [], []
    for name, exp in zip(DIM_NAMES, dims):
        part = name if abs(exp) == 1 else f"{name}^{abs(exp)}"
        if exp > 0:
            num.append(part)
        elif exp < 0:
            den.append(part)
    text = "*".join(num) or "1"
    return text + ("/" + "*".join(den) if den else "")


class Quantity:
    """Exact value in base units, with dimension and display info."""

    __slots__ = ("value", "dims", "display_label", "display_factor")

    def __init__(self, value, dims=DIMENSIONLESS,
                 display_label=None, display_factor=Fraction(1)):
        self.value = Fraction(value)
        self.dims = tuple(dims)
        if display_label is None:
            display_label = canonical_label(self.dims)
        self.display_label = display_label
        self.display_factor = Fraction(display_factor)

    @property
    def display_value(self):
        """Value expressed in the display unit (exact Fraction)."""
        return self.value / self.display_factor

    @property
    def is_dimensionless(self):
        return self.dims == DIMENSIONLESS

    def __repr__(self):
        return (f"Quantity({self.value}, dims={self.dims}, "
                f"label={self.display_label!r})")

    def _check_same_dims(self, other, verb):
        if self.dims != other.dims:
            raise CalcError(
                f"dimension mismatch: cannot {verb} "
                f"{describe_dims(self.dims)} and "
                f"{describe_dims(other.dims)}")

    def __add__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        self._check_same_dims(other, "add")
        return Quantity(self.value + other.value, self.dims,
                        self.display_label, self.display_factor)

    def __sub__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        self._check_same_dims(other, "subtract")
        return Quantity(self.value - other.value, self.dims,
                        self.display_label, self.display_factor)

    def __neg__(self):
        return Quantity(-self.value, self.dims,
                        self.display_label, self.display_factor)

    def __pos__(self):
        return Quantity(self.value, self.dims,
                        self.display_label, self.display_factor)

    def __mul__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        dims = tuple(a + b for a, b in zip(self.dims, other.dims))
        # Scaling a quantity keeps its display unit.
        if other.is_dimensionless:
            label, factor = self.display_label, self.display_factor
        elif self.is_dimensionless:
            label, factor = other.display_label, other.display_factor
        else:
            label, factor = None, Fraction(1)
        return Quantity(self.value * other.value, dims, label, factor)

    def __truediv__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        if other.value == 0:
            raise CalcError("division by zero")
        dims = tuple(a - b for a, b in zip(self.dims, other.dims))
        if other.is_dimensionless:
            label, factor = self.display_label, self.display_factor
        else:
            label, factor = None, Fraction(1)
        return Quantity(self.value / other.value, dims, label, factor)

    def __floordiv__(self, other):
        """Floor division.

        Dimensionless right side: floor in base units, keep dims.
        Same dims on both sides: dimensionless floor of the ratio.
        """
        if not isinstance(other, Quantity):
            return NotImplemented
        if other.value == 0:
            raise CalcError("division by zero")
        if other.is_dimensionless:
            floored = self.value // other.value
            return Quantity(floored, self.dims,
                            self.display_label, self.display_factor)
        if self.dims == other.dims:
            return Quantity(self.value // other.value)
        self._check_same_dims(other, "floor-divide")

    def __mod__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        if other.value == 0:
            raise CalcError("modulo by zero")
        if other.is_dimensionless or self.dims == other.dims:
            return Quantity(self.value % other.value, self.dims,
                            self.display_label, self.display_factor)
        self._check_same_dims(other, "take modulo of")

    def __pow__(self, other):
        if isinstance(other, int) and not isinstance(other, bool):
            other = Quantity(other)
        if not isinstance(other, Quantity):
            return NotImplemented
        if not other.is_dimensionless:
            raise CalcError("exponent must be dimensionless, not "
                            + describe_dims(other.dims))
        exp = other.value
        if exp.denominator != 1:
            raise CalcError("exponent must be an integer in exact mode")
        exp = exp.numerator
        if abs(exp) > 1000:
            raise CalcError("exponent magnitude over 1000")
        if self.value == 0 and exp < 0:
            raise CalcError("zero to a negative power")
        # Refuse before computing: estimate result digits so a
        # hostile power cannot allocate a gigantic integer.
        if self.value not in (0, 1, -1) and exp:
            size = (len(str(abs(self.value.numerator)))
                    + len(str(self.value.denominator)))
            if abs(exp) * size > 10000:
                raise CalcError(
                    "power result would exceed 10000 digits")
        dims = tuple(d * exp for d in self.dims)
        if exp == 1:
            label, factor = self.display_label, self.display_factor
        else:
            label, factor = None, Fraction(1)
        return Quantity(self.value ** exp, dims, label, factor)

    def __eq__(self, other):
        if not isinstance(other, Quantity):
            return NotImplemented
        return self.dims == other.dims and self.value == other.value

    def __hash__(self):
        return hash((self.value, self.dims))

    def _ordered(self, other, verb):
        if not isinstance(other, Quantity):
            return NotImplemented
        self._check_same_dims(other, verb)
        return other

    def __lt__(self, other):
        other = self._ordered(other, "compare")
        return NotImplemented if other is NotImplemented \
            else self.value < other.value

    def __le__(self, other):
        other = self._ordered(other, "compare")
        return NotImplemented if other is NotImplemented \
            else self.value <= other.value

    def __gt__(self, other):
        other = self._ordered(other, "compare")
        return NotImplemented if other is NotImplemented \
            else self.value > other.value

    def __ge__(self, other):
        other = self._ordered(other, "compare")
        return NotImplemented if other is NotImplemented \
            else self.value >= other.value


# name -> (dims, exact factor in base units per one of this unit)
UNITS = {}


def _add(names, dims, factor):
    for name in names.split():
        UNITS[name] = (dims, Fraction(factor))


_LENGTH = (1, 0, 0, 0, 0)
_MASS = (0, 1, 0, 0, 0)
_TIME = (0, 0, 1, 0, 0)
_DATA = (0, 0, 0, 1, 0)
_VOLUME = (0, 0, 0, 0, 1)

# Length, base metre.  Imperial factors are exact by definition.
_add("mm", _LENGTH, Fraction(1, 1000))
_add("cm", _LENGTH, Fraction(1, 100))
_add("m metre metres meter meters", _LENGTH, 1)
_add("km", _LENGTH, 1000)
_add("in", _LENGTH, Fraction(127, 5000))
_add("ft", _LENGTH, Fraction(381, 1250))
_add("yd", _LENGTH, Fraction(1143, 1250))
_add("mi", _LENGTH, Fraction(201168, 125))

# Mass, base kilogram.  The pound is exact by definition.
_add("mg", _MASS, Fraction(1, 1000000))
_add("g gram grams", _MASS, Fraction(1, 1000))
_add("kg kilogram kilograms", _MASS, 1)
_add("t", _MASS, 1000)
_POUND = Fraction(45359237, 100000000)
_add("lb", _MASS, _POUND)
_add("oz", _MASS, _POUND / 16)

# Time, base second.
_add("ms", _TIME, Fraction(1, 1000))
_add("s second seconds", _TIME, 1)
_add("min minute minutes", _TIME, 60)
_add("h hour hours", _TIME, 3600)
_add("day", _TIME, 86400)
_add("week", _TIME, 604800)

# Data, base byte.  KB is decimal, KiB is binary: keep both exact.
_add("bit", _DATA, Fraction(1, 8))
_add("B byte bytes", _DATA, 1)
_add("KB", _DATA, 1000)
_add("MB", _DATA, 1000 ** 2)
_add("GB", _DATA, 1000 ** 3)
_add("TB", _DATA, 1000 ** 4)
_add("KiB", _DATA, 1024)
_add("MiB", _DATA, 1024 ** 2)
_add("GiB", _DATA, 1024 ** 3)
_add("TiB", _DATA, 1024 ** 4)

# Volume, base litre.  US gallon is exact by definition.
_add("mL", _VOLUME, Fraction(1, 1000))
_add("L litre litres liter liters", _VOLUME, 1)
_add("gal", _VOLUME, Fraction(3785411784, 1000000000))


# Canonical names only, for the --units listing.
UNIT_GROUPS = [
    ("length (base m)", "mm cm m km in ft yd mi".split()),
    ("mass (base kg)", "mg g kg t lb oz".split()),
    ("time (base s)", "ms s min h day week".split()),
    ("data (base B)",
     "bit B KB MB GB TB KiB MiB GiB TiB".split()),
    ("volume (base L)", "mL L gal".split()),
]
