#!/usr/bin/env python3
"""Runnable demo for ExactCalc (Code Olympics Winter 2026, Precision).

Standard library only. Run: python3 demo.py
"""

from exactcalc import CalcError, evaluate, format_result

EXPRESSIONS = [
    "0.1 + 0.2",
    "1/3",
    "1/3 * 3",
    "200 * 10%",
    "sqrt(1/4)",
]
EXPRESSIONS += [
    "3 km to m",
    "60 km/h to m/s",
    "1 GiB to MiB",
    "3 m + 200 cm",
    "3 m + 2 s",  # intentional dimension error, caught below
]


def main() -> int:
    for expr in EXPRESSIONS:
        print(f"$ exactcalc {expr}")
        try:
            print(format_result(evaluate(expr)))
        except CalcError as exc:
            print(f"error: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
