"""Tokenizer for ExactCalc expressions.

Numbers become exact Fractions here (0.1 is 1/10, never a float),
which is what makes 0.1 + 0.2 == 0.3 hold exactly.
"""

from fractions import Fraction

from .errors import CalcError

MAX_SOURCE = 10000
MAX_DIGITS = 1000


class Token:
    """One lexical token; ``value`` holds the Fraction for numbers."""

    __slots__ = ("kind", "text", "pos", "value")

    def __init__(self, kind, text, pos, value=None):
        self.kind = kind      # "NUM", "IDENT", "OP" or "EOF"
        self.text = text
        self.pos = pos
        self.value = value

    def __repr__(self):
        return f"Token({self.kind}, {self.text!r}, {self.pos})"


# Friendly Unicode aliases; any other non-ASCII is rejected so
# look-alike characters cannot silently change meaning.
ALIASES = {"×": "*", "÷": "/", "−": "-"}
TWO_CHAR_OPS = ("**", "//", "<=", ">=", "==", "!=")
ONE_CHAR_OPS = "+-*/^%(),=<>"

def _is_digit(ch):
    return "0" <= ch <= "9"


def _is_ident_start(ch):
    return ch == "_" or "a" <= ch <= "z" or "A" <= ch <= "Z"


def _is_ident(ch):
    return _is_ident_start(ch) or _is_digit(ch)


def _check_run(run, source, pos):
    """Underscores are allowed only between digits: 1_000, not 1__0."""
    if run.startswith("_") or run.endswith("_") or "__" in run:
        raise CalcError(f"malformed number near {run!r}", pos, source)
    return run.replace("_", "")


def _scan_digits(source, i):
    start = i
    while i < len(source) and (_is_digit(source[i])
                               or source[i] == "_"):
        i += 1
    return source[start:i], i


def _scan_number(source, i):
    """Scan a numeric literal; return (exact Fraction, next index)."""
    start = i
    int_run, i = _scan_digits(source, i)
    frac_run = ""
    if i < len(source) and source[i] == ".":
        i += 1
        frac_run, i = _scan_digits(source, i)
    exponent = 0
    if i < len(source) and source[i] in "eE":
        nxt = source[i + 1] if i + 1 < len(source) else ""
        if not nxt:
            # End of input right after e/E ("1e", "8.e"): without
            # this check, "" in "+-" is True and the sign test
            # below reads past the end, leaking IndexError.
            raise CalcError("malformed number: missing exponent",
                            start, source)
        if _is_digit(nxt) or nxt in "+-":
            i += 1
            sign = 1
            if i < len(source) and source[i] in "+-":
                sign = -1 if source[i] == "-" else 1
                i += 1
            exp_run, i = _scan_digits(source, i)
            if not exp_run:
                raise CalcError("malformed number: missing exponent",
                                start, source)
            exp_digits = _check_run(exp_run, source, start)
            if len(exp_digits) > 5:
                raise CalcError("number exponent too large",
                                start, source)
            exponent = sign * int(exp_digits)
    if i < len(source) and source[i] == ".":
        raise CalcError("malformed number", start, source)
    int_digits = _check_run(int_run, source, start) if int_run else ""
    frac_digits = (_check_run(frac_run, source, start)
                   if frac_run else "")
    digits = int_digits + frac_digits
    if not digits:
        raise CalcError("malformed number", start, source)
    if len(digits) > MAX_DIGITS:
        raise CalcError(
            f"number literal longer than {MAX_DIGITS} digits",
            start, source)
    if abs(exponent) > 10000:
        raise CalcError("number exponent too large", start, source)
    scale = exponent - len(frac_digits)
    mantissa = int(digits)
    if scale >= 0:
        value = Fraction(mantissa * 10 ** scale)
    else:
        value = Fraction(mantissa, 10 ** (-scale))
    return value, i


def tokenize(source):
    """Split source into tokens, ending with an EOF token."""
    if len(source) > MAX_SOURCE:
        raise CalcError(
            f"input longer than {MAX_SOURCE} characters", 0, source)
    tokens, i, n = [], 0, len(source)
    while i < n:
        ch = source[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch in ALIASES:
            tokens.append(Token("OP", ALIASES[ch], i))
            i += 1
            continue
        if _is_digit(ch) or (ch == "." and i + 1 < n
                             and _is_digit(source[i + 1])):
            value, j = _scan_number(source, i)
            tokens.append(Token("NUM", source[i:j], i, value))
            i = j
            continue
        if _is_ident_start(ch):
            j = i
            while j < n and _is_ident(source[j]):
                j += 1
            tokens.append(Token("IDENT", source[i:j], i))
            i = j
            continue
        two = source[i:i + 2]
        if two in TWO_CHAR_OPS:
            tokens.append(Token("OP", two, i))
            i += 2
            continue
        if ch in ONE_CHAR_OPS:
            tokens.append(Token("OP", ch, i))
            i += 1
            continue
        raise CalcError(f"illegal character {ch!r}", i, source)
    tokens.append(Token("EOF", "", n))
    return tokens
