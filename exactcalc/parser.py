"""Recursive-descent parser/evaluator for ExactCalc.

Grammar, loosest to tightest: comparison, ``to`` conversion,
addition, multiplication (incl. implicit and ``mod``), unary,
power (right-associative), percent postfix, primary.
"""

import difflib

from .errors import CalcError
from .evaluator import FUNCTIONS, apply_function
from .lexer import tokenize
from .units import UNITS, Quantity, describe_dims

MAX_DEPTH = 100
KEYWORDS = {"to", "mod"}
RESERVED = KEYWORDS | set(UNITS) | set(FUNCTIONS)


class Parser:
    def __init__(self, source, env):
        self.source = source
        self.env = env
        self.tokens = tokenize(source)
        self.i = 0
        self.depth = 0

    # -- token helpers -------------------------------------------------
    def peek(self, ahead=0):
        j = min(self.i + ahead, len(self.tokens) - 1)
        return self.tokens[j]

    def advance(self):
        tok = self.tokens[self.i]
        if tok.kind != "EOF":
            self.i += 1
        return tok

    def error(self, message, pos=None):
        raise CalcError(message,
                        self.peek().pos if pos is None else pos,
                        self.source)

    def at_op(self, *ops):
        tok = self.peek()
        return tok.kind == "OP" and tok.text in ops

    def at_ident(self, *names):
        tok = self.peek()
        return tok.kind == "IDENT" and tok.text in names

    def expect_op(self, op):
        if not self.at_op(op):
            self.error(f"expected {op!r}")
        return self.advance()

    def enter(self, pos):
        self.depth += 1
        if self.depth > MAX_DEPTH:
            self.error(f"nesting deeper than {MAX_DEPTH}", pos)

    def leave(self):
        self.depth -= 1

    def quantity(self, value, pos):
        if not isinstance(value, Quantity):
            self.error("expected a quantity, not a boolean", pos)
        return value

    # -- entry point ---------------------------------------------------
    def parse(self):
        if self.peek().kind == "EOF":
            self.error("empty input", 0)
        name = None
        if (self.peek().kind == "IDENT"
                and self.peek(1).kind == "OP"
                and self.peek(1).text == "="):
            name = self.advance()
            self.advance()  # consume '='
            if name.text in RESERVED:
                self.error(
                    f"cannot assign to reserved name {name.text!r}",
                    name.pos)
        result = self.parse_comparison()
        if self.peek().kind != "EOF":
            tok = self.peek()
            self.error(f"unexpected {tok.text!r}", tok.pos)
        if name is not None and self.env is not None:
            self.env[name.text] = result
        return result

    # -- comparisons and conversion ------------------------------------
    def parse_comparison(self):
        left = self.parse_conversion()
        while self.at_op("<", "<=", ">", ">=", "==", "!="):
            op = self.advance()
            right = self.parse_conversion()
            left = self.compare(op, left, right)
        return left

    def compare(self, op, left, right):
        if isinstance(left, bool) or isinstance(right, bool):
            if op.text == "==":
                return left is right
            if op.text == "!=":
                return left is not right
            self.error("cannot order boolean values", op.pos)
        if left.dims != right.dims:
            if op.text == "==":
                return False
            if op.text == "!=":
                return True
            self.error(
                f"dimension mismatch: cannot compare "
                f"{describe_dims(left.dims)} with "
                f"{describe_dims(right.dims)}", op.pos)
        a, b = left.value, right.value
        return {"<": a < b, "<=": a <= b, ">": a > b,
                ">=": a >= b, "==": a == b, "!=": a != b}[op.text]

    def parse_conversion(self):
        value = self.parse_additive()
        while self.at_ident("to"):
            tok = self.advance()
            q = self.quantity(value, tok.pos)
            dims, factor, label = self.parse_unit_expr()
            if dims != q.dims:
                self.error(
                    f"dimension mismatch: cannot convert "
                    f"{describe_dims(q.dims)} to "
                    f"{describe_dims(dims)}", tok.pos)
            value = Quantity(q.value, q.dims, label, factor)
        return value

    # -- arithmetic ------------------------------------------------------
    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.at_op("+", "-"):
            op = self.advance()
            right = self.parse_multiplicative()
            left = self.apply(op, left, right)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while True:
            if self.at_op("*", "/", "//"):
                op = self.advance()
            elif self.at_ident("mod"):
                op = self.advance()
            elif self.peek().kind == "NUM":
                self.error(
                    "unexpected number; missing operator",
                    self.peek().pos)
            elif self._starts_implicit():
                op = None  # implicit multiplication, e.g. 2(3+4)
            else:
                return left
            pos = self.peek().pos
            right = self.parse_unary()
            if op is None:
                left = self.apply_values("*", pos, left, right)
            else:
                left = self.apply(op, left, right)

    def _starts_implicit(self):
        # A following number is never implicit multiplication
        # (``2 3`` is an error); '(' and identifiers are.
        tok = self.peek()
        if tok.kind == "OP" and tok.text == "(":
            return True
        return tok.kind == "IDENT" and tok.text not in KEYWORDS

    def apply(self, op, left, right):
        return self.apply_values(op.text, op.pos, left, right)

    def apply_values(self, op, pos, left, right):
        a = self.quantity(left, pos)
        b = self.quantity(right, pos)
        try:
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if op == "/":
                return a / b
            if op == "//":
                return a // b
            return a % b
        except CalcError as err:
            if err.pos is None:
                err.pos = pos
            raise

    def parse_unary(self):
        if self.at_op("+", "-"):
            op = self.advance()
            self.enter(op.pos)
            try:
                value = self.parse_unary()
            finally:
                self.leave()
            q = self.quantity(value, op.pos)
            return -q if op.text == "-" else +q
        return self.parse_power()

    def parse_power(self):
        base = self.parse_postfix()
        if not self.at_op("^", "**"):
            return base
        op = self.advance()
        self.enter(op.pos)
        try:
            exponent = self.parse_unary()  # right-associative
        finally:
            self.leave()
        a = self.quantity(base, op.pos)
        b = self.quantity(exponent, op.pos)
        try:
            return a ** b
        except CalcError as err:
            if err.pos is None:
                err.pos = op.pos
            raise

    def parse_postfix(self):
        value = self.parse_primary()
        while self.at_op("%"):
            tok = self.advance()
            q = self.quantity(value, tok.pos)
            value = Quantity(q.value / 100, q.dims,
                             q.display_label, q.display_factor)
        return value

    # -- primaries -------------------------------------------------------
    def parse_primary(self):
        tok = self.peek()
        if tok.kind == "NUM":
            self.advance()
            if self.peek().kind == "IDENT" \
                    and self.peek().text in UNITS:
                dims, factor, label = self.parse_unit_expr()
                return Quantity(tok.value * factor, dims,
                                label, factor)
            return Quantity(tok.value)
        if tok.kind == "OP" and tok.text == "(":
            self.advance()
            self.enter(tok.pos)
            try:
                value = self.parse_comparison()
            finally:
                self.leave()
            self.expect_op(")")
            return value
        if tok.kind == "IDENT":
            return self.parse_identifier()
        if tok.kind == "EOF":
            self.error("unexpected end of input", tok.pos)
        self.error(f"unexpected {tok.text!r}", tok.pos)

    def parse_identifier(self):
        tok = self.peek()
        name = tok.text
        if name in FUNCTIONS:
            return self.parse_call()
        if name in UNITS:
            dims, factor, label = self.parse_unit_expr()
            return Quantity(factor, dims, label, factor)
        if name in KEYWORDS:
            self.error(f"unexpected keyword {name!r}", tok.pos)
        if self.env is not None and name in self.env:
            self.advance()
            value = self.env[name]
            if isinstance(value, (int,)) \
                    and not isinstance(value, bool):
                return Quantity(value)
            return value
        self.advance()
        candidates = list(UNITS) + list(FUNCTIONS)
        if self.env:
            candidates += list(self.env)
        close = difflib.get_close_matches(name, candidates,
                                          n=1, cutoff=0.6)
        hint = f"; did you mean {close[0]!r}?" if close else ""
        self.error(f"unknown name {name!r}{hint}", tok.pos)

    def parse_call(self):
        name_tok = self.advance()
        if not self.at_op("("):
            self.error(
                f"function {name_tok.text!r} needs parentheses",
                name_tok.pos)
        self.advance()
        self.enter(name_tok.pos)
        args = []
        try:
            if not self.at_op(")"):
                args.append(self.parse_comparison())
                while self.at_op(","):
                    self.advance()
                    args.append(self.parse_comparison())
        finally:
            self.leave()
        self.expect_op(")")
        try:
            return apply_function(name_tok.text, args, name_tok.pos)
        except CalcError as err:
            if err.pos is None:
                err.pos = name_tok.pos
            raise

    # -- unit expressions (suffixes and conversion targets) ------------
    def parse_unit_expr(self):
        """Parse e.g. km/h or kg*m/s^2.

        A following * or / is consumed only when the next token is a
        unit name, so ``3 m / 2`` stays a division by a number.
        """
        dims, factor, label = self.parse_unit_factor()
        while (self.at_op("*", "/")
               and self.peek(1).kind == "IDENT"
               and self.peek(1).text in UNITS):
            op = self.advance().text
            d2, f2, label2 = self.parse_unit_factor()
            if op == "*":
                dims = tuple(a + b for a, b in zip(dims, d2))
                factor *= f2
            else:
                dims = tuple(a - b for a, b in zip(dims, d2))
                factor /= f2
            label += op + label2
        return dims, factor, label

    def parse_unit_factor(self):
        tok = self.peek()
        if tok.kind != "IDENT" or tok.text not in UNITS:
            close = []
            if tok.kind == "IDENT":
                close = difflib.get_close_matches(
                    tok.text, list(UNITS), n=1, cutoff=0.6)
            hint = f"; did you mean {close[0]!r}?" if close else ""
            self.error(f"unknown unit {tok.text!r}{hint}", tok.pos)
        self.advance()
        dims, factor = UNITS[tok.text]
        exponent = 1
        if self.at_op("^", "**"):
            self.advance()
            sign = 1
            if self.at_op("+", "-"):
                sign = -1 if self.advance().text == "-" else 1
            num = self.peek()
            if num.kind != "NUM" or num.value.denominator != 1:
                self.error("unit exponent must be an integer",
                           num.pos)
            self.advance()
            exponent = sign * num.value.numerator
            if abs(exponent) > 1000:
                self.error("unit exponent magnitude over 1000",
                           num.pos)
        label = tok.text
        if exponent != 1:
            label += f"^{exponent}"
        dims = tuple(d * exponent for d in dims)
        return dims, factor ** exponent, label
