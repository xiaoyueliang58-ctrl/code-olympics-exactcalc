"""ExactCalc: exact rational arithmetic with units."""

from .errors import CalcError
from .evaluator import evaluate, format_quantity, format_result
from .units import Quantity

__all__ = [
    "evaluate",
    "Quantity",
    "CalcError",
    "format_quantity",
    "format_result",
]
__version__ = "1.0.0"
