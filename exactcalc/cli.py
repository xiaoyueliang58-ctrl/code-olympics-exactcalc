"""Command-line interface: one-shot, batch file/stdin, and REPL."""

import sys

from .errors import CalcError
from .evaluator import evaluate, format_quantity, format_result
from .units import UNIT_GROUPS, Quantity

USAGE = """\
usage: python -m exactcalc [--fraction] EXPRESSION...
       python -m exactcalc [--fraction] --batch FILE
       python -m exactcalc --units
       python -m exactcalc            (REPL, or batch from stdin)
"""

EXAMPLES = """\
Exact rational calculator with units. Examples:
  python -m exactcalc "0.1 + 0.2"      -> 0.3
  python -m exactcalc "60 km/h to m/s" -> 50/3 m/s (approx.)
  python -m exactcalc --fraction "1/2" -> 1/2
"""


def _show(result, fraction_style):
    if isinstance(result, Quantity):
        style = "fraction" if fraction_style else "decimal"
        return format_quantity(result, style=style)
    return format_result(result)


def _print_units():
    for title, names in UNIT_GROUPS:
        print(f"{title}: {', '.join(names)}")
    return 0


def _run_lines(lines, fraction_style):
    """Batch mode: persistent env, keep going after errors."""
    env, failed = {}, False
    for number, line in enumerate(lines, 1):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        try:
            result = evaluate(text, env)
        except CalcError as err:
            print(f"line {number}: {err.render()}",
                  file=sys.stderr)
            failed = True
        else:
            print(_show(result, fraction_style))
    return 1 if failed else 0


def _repl(fraction_style):
    env = {}
    while True:
        try:
            line = input("exactcalc> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        text = line.strip()
        if not text:
            continue
        if text in ("quit", "exit"):
            return 0
        try:
            print(_show(evaluate(text, env), fraction_style))
        except CalcError as err:
            print(err.render(), file=sys.stderr)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    fraction_style = False
    batch_file = None
    words = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("-h", "--help"):
            print(USAGE + EXAMPLES, end="")
            return 0
        if arg == "--units":
            return _print_units()
        if arg == "--fraction":
            fraction_style = True
        elif arg == "--batch":
            i += 1
            if i >= len(args):
                print("error: --batch needs a file", file=sys.stderr)
                return 2
            batch_file = args[i]
        elif (arg.startswith("-") and arg != "-"
              and not (len(arg) > 1
                       and (arg[1].isdigit() or arg[1] in ".("))):
            print(f"error: unknown option {arg}", file=sys.stderr)
            print(USAGE, end="", file=sys.stderr)
            return 2
        else:
            words.append(arg)
        i += 1
    if batch_file is not None:
        try:
            with open(batch_file, encoding="utf-8") as handle:
                return _run_lines(handle, fraction_style)
        except OSError as err:
            print(f"error: cannot read {batch_file}: {err}",
                  file=sys.stderr)
            return 2
    if words:
        try:
            result = evaluate(" ".join(words), {})
        except CalcError as err:
            print(err.render(), file=sys.stderr)
            return 2
        print(_show(result, fraction_style))
        return 0
    if sys.stdin.isatty():
        return _repl(fraction_style)
    return _run_lines(sys.stdin, fraction_style)
