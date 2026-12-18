# ExactCalc

**Code Olympics Winter 2026 — Precision discipline.**

Exact rational calculator with units and dimension checking.
`0.1 + 0.2 = 0.3`, exactly — no floating-point rounding, ever.

## Quick start

Python 3, standard library only, nothing to install.

```sh
python3 -m exactcalc "0.1 + 0.2"
python3 -m exactcalc "60 km/h to m/s"
python3 -m exactcalc                  # interactive REPL
python3 -m exactcalc --batch examples.txt
python3 demo.py                       # scripted demo
python3 -m unittest discover -s tests -v
```

## Worked examples

| Expression | Result |
|---|---|
| `0.1 + 0.2` | `0.3` |
| `1/3` | `1/3 (≈0.333333333333)` |
| `1/3 * 3` | `1` |
| `3 km to m` | `3000 m` |
| `60 km/h to m/s` | `50/3 (≈16.666666666667) m/s` |
| `1 GiB to MiB` | `1024 MiB` |
| `3 m + 200 cm` | `5 m` |
| `200 * 10%` | `20` |
| `sqrt(1/4)` | `0.5` |

Mismatched dimensions are an error, with a caret pointing at the
offending operator:

```text
$ exactcalc "3 m + 2 s"
error: dimension mismatch: cannot add length and time
3 m + 2 s
    ^
```

Results print exactly: a terminating decimal when one exists
(`0.3`, `0.5`), otherwise the reduced fraction plus a 12-digit
decimal approximation in parentheses.

## Language reference

Operators, loosest to tightest binding:

- Comparisons: `==  !=  <  <=  >  >=`, returning `true`/`false`.
  Ordering comparisons require the same dimensions on both sides;
  `==`/`!=` across different dimensions return `false`/`true`
  rather than erroring.
- Conversion: `expr to unit`, e.g. `3 km to m`. Conversion binds
  tighter than comparisons (but looser than addition), and
  chained conversion works: `1 km to m to km`.
- Addition/subtraction: `+  -` (dimensions must match).
- Multiplication/division: `*  /  //  mod`
  (`//` floor division, `mod` remainder; dimensionless or
  matching dimensions as appropriate).
- Power: `^` or `**`, right-associative, binds tighter than
  unary minus, so `-2^2 = -4` and `2^3^2 = 512`.
- Percent postfix: `10%` means exactly `10/100`.
- Implicit multiplication: `2(3+4) = 14`, `3 km` — juxtaposition
  of a value with a unit, variable, or parenthesis.
- Parentheses for grouping; unary `+`/`-`.

Variables: in the REPL and batch files, `name = expression`
assigns and later lines reuse it:

```text
price = 250
price * 12%
```

Functions: `abs`, `sqrt`, `floor`, `ceil`, `min`, `max`,
`gcd`, `lcm`, `fact` (factorial). `min`/`max` take one or more
arguments; `gcd`/`lcm` take integers; `fact(n)` needs a
non-negative integer.

Numbers: integers, decimals (`3.14`, `.5`), scientific notation
parsed exactly (`1.5e3 = 1500`, `2.5e-2 = 1/40` — the exponent
shifts the exact fraction, never a float), and underscores as
digit separators (`1_000_000`).

## Units

| Dimension | Units |
|---|---|
| Length | `mm cm m km in ft yd mi` |
| Mass | `mg g kg t lb oz` |
| Time | `ms s min h day week` |
| Data | `bit B KB MB GB TB KiB MiB GiB TiB` |
| Volume | `mL L gal` |

Compound units combine with `*`, `/`, `^`: `km/h`, `m/s^2`,
`kg*m/s^2`. Adding or comparing requires equal dimensions;
multiplying and dividing combine them.

Definitions are exact fractions, never rounded floats:
`1 in = 25.4 mm` exactly, `1 lb = 0.45359237 kg` exactly,
`1 gal = 3.785411784 L` exactly (US gallon). Decimal data units
are powers of 1000 (`1 KB = 1000 B`); binary units are powers of
1024 (`1 KiB = 1024 B`) — the distinction is kept, not blurred.

## Design decisions

**Exactness first.** Every value is a `fractions.Fraction`.
Decimals and scientific notation parse straight into fractions,
so `0.1 + 0.2` is `3/10`, printed `0.3`. No float ever enters
evaluation; the only approximation is the clearly marked
12-digit decimal shown beside non-terminating fractions.

**Recursive-descent parser.** A hand-written lexer and one
function per precedence level keep the grammar auditable and let
every error carry a character position, rendered with a caret
under the offending token. No `eval`, no regex-only parsing.

**Dimension vector.** Each quantity carries exponents over
(length, mass, time, data, volume). Addition, subtraction, and
comparison require identical vectors; multiplication and
division add/subtract them; conversion checks equality first.
`3 m + 2 s` fails before any arithmetic happens.

**Display-unit preservation.** Values store a canonical base
amount plus a display unit. `3 m + 200 cm` prints `5 m` (left
operand's unit); `200 cm + 3 m` prints in centimetres. `to`
overrides the display unit explicitly. Bare results with no
natural unit print in base units.

**Hostile-input limits.** Input is untrusted, so: at most
10,000 characters per expression; nesting depth at most 100;
exponent magnitude at most 1000 with a cap on result digits;
numeric literals capped in digit count; division by zero is a
clean error; unknown names/units error with a "did you mean"
suggestion when a close match exists. Nothing hangs, nothing
allocates unboundedly.

**Exact-only sqrt.** `sqrt` succeeds only when the result is
exactly rational (`sqrt(1/4) = 0.5`, `sqrt(9) = 3`); `sqrt(2)`
is an error by design. Returning a rounded float would break
the one promise this tool makes, so it refuses instead.

## Testing

Four layers, one command:
`python3 -m unittest discover -s tests -v`

1. **Unit tests** per module: lexer tokens, parser precedence
   and associativity, evaluator arithmetic, unit conversion,
   formatting.
2. **Property tests** against a `Fraction` oracle: random
   expressions from fixed seeds must match exact rational
   arithmetic computed independently.
3. **Hostile-input tests**: oversized input, deep nesting,
   huge exponents, division by zero, unknown names — each must
   fail cleanly and quickly.
4. **CLI tests** via subprocess: argument mode, REPL, batch
   file, exit codes, error output.

Every claim in this README maps to at least one test; if a
behaviour is not tested, it is not claimed.

## Limitations

- No irrational constants or functions: no `pi`, no trig/log;
  `sqrt(2)` errors by design (see above).
- No currency or exchange rates — rates are not exact constants.
- No symbolic algebra: variables hold values, not expressions.
- `floor`/`ceil` accept dimensionless values only.
- No temperature units: affine offsets (°C/°F) break dimension
  algebra, so they are excluded rather than faked.

## AI tools disclosure

Per rule R7: an AI assistant (Muse/Finch) generated the code,
tests, and this documentation from a human-set specification
during the 72-hour window. The human entrant chose the lane and
concept, set the acceptance criteria, and reviews and submits
the entry. The module table below exists so every part can be
explained line by line.

## Modules

| File | Responsibility | Key decision |
|---|---|---|
| `exactcalc/errors.py` | `CalcError` with position | every failure carries a caret position |
| `exactcalc/units.py` | unit table, dimension vectors | exact Fraction factors; KB≠KiB |
| `exactcalc/lexer.py` | tokens with positions | numbers lexed as exact text, not floats |
| `exactcalc/parser.py` | recursive-descent AST | one function per precedence level |
| `exactcalc/evaluator.py` | values, functions, limits | Fraction everywhere; sqrt exact-only |
| `exactcalc/cli.py` | arg/REPL/batch modes, formatting | errors to stderr, non-zero exit |
| `exactcalc/__main__.py` | `python3 -m exactcalc` entry | thin wrapper over `cli.main` |
