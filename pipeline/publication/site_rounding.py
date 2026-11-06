"""One rounding rule for every figure the site prints (Release Layout Plan M1, §12.1, round summary G1).

Rule: a printed figure is its exact value rounded half away from zero at the printed precision.

The site prints every figure through site/src/data/entities.ts formatFig, which applies IEEE scaling and then
Number.prototype.toFixed to the stored double. toFixed rounds the double's exact binary value half up on its
magnitude, so a stored double that sits just below a half (8.749999999999998 for 8.75) prints the lower neighbour,
and a scaled format can miss a half its stored value holds exactly (0.5175 × 100 = 51.74999999999999 in IEEE).

- FORMATS mirrors formatFig case by case (test_site_rounding.py parses formatFig and fails on any drift).
- exact(raw): the exact value; a double is snapped to 12 decimals, a Fraction (from counts) is taken as it is.
- rule(exact, fmt): the exact value rounded half away from zero at the format's precision, with its sign and unit.
- site(stored, fmt): what formatFig prints for a stored double (IEEE scaling, toFixed on the exact binary value).
- store(raw, fmt): the double to store and its tie record. A leaf within 1e-9 of a half that is exact in binary in the
  stored unit is stored as that half; every other leaf stays raw. TieError when site() would not print rule():
  a half that is not exact in binary, or a scaled format whose IEEE product misses. The fix is to store that leaf
  in its printed unit with a raw-unit format (pct1raw for pct1), never a nudged double.
- KNOWN_TIES: the plan's table of halves (§12.1); each exporter confirms its entries against its own record.

The JavaScript twin for the check modules is site/scripts/lib/half-away.mjs (ruleString, siteString).
"""
from __future__ import annotations

import hashlib
import math
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple, Optional, Union

RULE = 'exact value rounded half away from zero at the printed precision'
SNAP_DECIMALS = 12
NEAR = Fraction(1, 10 ** 9)
MINUS = '−'

Number = Union[float, int, Fraction]


class TieError(ValueError):
    """formatFig would not print the exact value rounded half away from zero."""


class Format(NamedTuple):
    kind: str      # 'fixed' (toFixed), 'precision' (toPrecision), 'locale' (toLocaleString), 'round_locale' (Math.round)
    scale: str     # '' | '*100' | '*1000' | '/1e6' — formatFig's IEEE operation on the stored double
    places: int    # decimals (fixed), significant digits (precision), most fraction digits (locale), 0 (round_locale)
    sign: str      # 'js': toFixed's own '-'; 'minus': minus() turns a leading '-' into '−';
                   # 'plus_minus': '+' when raw >= 0 else '−', magnitude printed;
                   # 'blank0': '' when raw === 0, '+' when > 0, else '−', magnitude printed;
                   # 'neg_nonzero': '−' when raw < 0 and the magnitude does not print as zero, magnitude printed
    prefix: str = ''
    suffix: str = ''


FORMATS: dict[str, Format] = {
    'pct1': Format('fixed', '*100', 1, 'js', '', '%'),
    'pct1raw': Format('fixed', '', 1, 'js', '', '%'),
    'pct2raw': Format('fixed', '', 2, 'js', '', '%'),
    'pp1': Format('fixed', '*100', 1, 'plus_minus', '', ' pp'),
    'pp2': Format('fixed', '*100', 2, 'blank0', '', ' pp'),
    'sgn2': Format('fixed', '*100', 2, 'blank0', '', ''),
    'pct2': Format('fixed', '*100', 2, 'js', '', '%'),
    'sgn1': Format('fixed', '*100', 1, 'plus_minus', '', ''),
    'sgn3': Format('fixed', '', 3, 'plus_minus', '', ''),
    'auc3': Format('fixed', '', 3, 'js', '', ''),
    'auc2': Format('fixed', '', 2, 'js', '', ''),
    'num3': Format('fixed', '', 3, 'minus', '', ''),
    'count': Format('locale', '', 3, 'js', '', ''),
    's1': Format('fixed', '', 1, 'minus', '', ' s'),
    'm2': Format('fixed', '/1e6', 2, 'js', '', 'M'),
    'ppr2': Format('fixed', '', 2, 'blank0', '', ' pp'),
    'sgr2': Format('fixed', '', 2, 'blank0', '', ''),
    'ms2': Format('fixed', '*1000', 2, 'js', '', ' ms'),
    'int0': Format('round_locale', '', 0, 'minus', '', ''),
    'sig3': Format('precision', '', 3, 'minus', '', ''),
    'gap2': Format('fixed', '', 2, 'js', '', ' pp'),
    # The five formats s-entities adds (areas/core.md §5.4, areas/topics.md §5.1), values already in their unit.
    'ppr1': Format('fixed', '', 1, 'blank0', '', ' pp'),
    'bnd1': Format('fixed', '', 1, 'neg_nonzero', '', ''),
    'sgr1': Format('fixed', '', 1, 'blank0', '', ''),
    'cm2': Format('fixed', '', 2, 'js', '', ' cm'),
    'num1': Format('fixed', '', 1, 'minus', '', ''),
}
NEW_FORMATS = frozenset({'ppr1', 'bnd1', 'sgr1', 'cm2', 'num1'})
_SCALE = {'': Fraction(1), '*100': Fraction(100), '*1000': Fraction(1000), '/1e6': Fraction(1, 10 ** 6)}


def _fmt(fmt: str) -> Format:
    try:
        return FORMATS[fmt]
    except KeyError:
        raise KeyError(f'unknown format {fmt!r}; formatFig has no default case') from None


def _as_fraction(x) -> Fraction:
    if isinstance(x, Fraction):
        return x
    if isinstance(x, bool):
        raise TypeError('a boolean is not a figure')
    if isinstance(x, int):
        return Fraction(x)
    if isinstance(x, str):
        return Fraction(Decimal(x))
    if isinstance(x, Decimal):
        return Fraction(x)
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ValueError(f'not a finite figure: {x!r}')
        return Fraction(x)
    raise TypeError(f'not a number: {x!r}')


def exact(raw) -> Fraction:
    """The exact value: a double snapped to 12 decimals (half even); a Fraction, int or decimal string as it is."""
    if isinstance(raw, float):
        if not math.isfinite(raw):
            raise ValueError(f'not a finite figure: {raw!r}')
        with localcontext() as ctx:
            ctx.prec = 80
            return Fraction(Decimal(raw).quantize(Decimal(1).scaleb(-SNAP_DECIMALS), rounding=ROUND_HALF_EVEN))
    return _as_fraction(raw)


def scaled(raw, factor) -> Fraction:
    """exact(raw) × factor, exactly: a proportion in percent is scaled(raw, 100)."""
    return exact(raw) * _as_fraction(factor)


# ------------------------------------------------------------------------------------------------- the rule
def _half_away(mag: Fraction, places: int) -> int:
    """round(mag × 10^places) half away from zero, for mag >= 0."""
    q = mag * 10 ** places
    n = q.numerator // q.denominator
    return n + 1 if q - n >= Fraction(1, 2) else n


def _fixed_digits(n: int, places: int) -> str:
    s = str(n).rjust(places + 1, '0')
    return f'{s[:-places]}.{s[-places:]}' if places else s


def _group(int_digits: str) -> str:
    return f'{int(int_digits):,}'


def _precision_digits(mag: Fraction, p: int, half_up_exact: bool = True) -> str:
    """mag (> 0) at p significant digits, half away from zero, printed as toPrecision prints."""
    e = math.floor(math.log10(mag.numerator) - math.log10(mag.denominator))
    while Fraction(10) ** e > mag:
        e -= 1
    while Fraction(10) ** (e + 1) <= mag:
        e += 1
    n = _half_away(mag / Fraction(10) ** (e - p + 1), 0)
    if n >= 10 ** p:
        n //= 10
        e += 1
    m = str(n)
    if e < -6 or e >= p:
        return m[0] + (('.' + m[1:]) if p > 1 else '') + 'e' + ('+' if e > 0 else '-') + str(abs(e))
    if e == p - 1:
        return m
    if e >= 0:
        return m[:e + 1] + '.' + m[e + 1:]
    return '0.' + '0' * (-(e + 1)) + m


def _magnitude_rule(mag: Fraction, F: Format) -> str:
    if F.kind == 'fixed':
        return _fixed_digits(_half_away(mag, F.places), F.places)
    if F.kind == 'round_locale':
        return _group(str(_half_away(mag, 0)))
    if F.kind == 'locale':
        n = _half_away(mag, F.places)
        whole, frac = divmod(n, 10 ** F.places)
        frac_s = str(frac).rjust(F.places, '0').rstrip('0')
        return _group(str(whole)) + ('.' + frac_s if frac_s else '')
    if F.kind == 'precision':
        if mag == 0:
            return _fixed_digits(0, F.places - 1)
        return _precision_digits(mag, F.places)
    raise ValueError(F.kind)


def _signed(F: Format, negative: bool, zero: bool, digits: str) -> str:
    zero_digits = set(digits) <= set('0.,')
    if F.sign == 'js':
        sign = '-' if negative else ''
    elif F.sign == 'minus':
        sign = MINUS if negative else ''
    elif F.sign == 'plus_minus':
        sign = MINUS if negative else '+'
    elif F.sign == 'blank0':
        sign = '' if zero else (MINUS if negative else '+')
    elif F.sign == 'neg_nonzero':
        sign = MINUS if negative and not zero_digits else ''
    else:
        raise ValueError(F.sign)
    return F.prefix + sign + digits + F.suffix


def rule(value, fmt: str) -> str:
    """The exact value rounded half away from zero at the format's precision, with its sign and unit. A double is
    first taken through exact() (snapped to 12 decimals)."""
    F = _fmt(fmt)
    v = exact(value) * _SCALE[F.scale]
    return _signed(F, v < 0, v == 0, _magnitude_rule(abs(v), F))


# --------------------------------------------------------------------------------------- the site's emulation
def _ieee(x: float, scale: str) -> float:
    if scale == '':
        return x
    if scale == '*100':
        return x * 100.0
    if scale == '*1000':
        return x * 1000.0
    if scale == '/1e6':
        return x / 1e6
    raise ValueError(scale)


def js_to_fixed(x: float, places: int) -> str:
    """Number.prototype.toFixed: the exact binary value, half up on the magnitude, '-' when x < 0 (never for -0)."""
    if not math.isfinite(x):
        raise ValueError(f'not a finite figure: {x!r}')
    if abs(x) >= 1e21:
        raise ValueError('toFixed prints exponent form from 1e21; no figure is that large')
    sign = '-' if x < 0 else ''
    with localcontext() as ctx:
        ctx.prec = 80
        d = Decimal(abs(x)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    return sign + format(d, 'f')


def js_to_precision(x: float, p: int) -> str:
    """Number.prototype.toPrecision on the exact binary value (ties to the larger magnitude)."""
    if x == 0:
        return _fixed_digits(0, p - 1)
    sign = '-' if x < 0 else ''
    return sign + _precision_digits(Fraction(abs(x)), p)


def js_to_locale(x: float) -> str:
    """Number.prototype.toLocaleString('en-US'): grouping, up to three fraction digits, half away from zero on the
    shortest decimal that reads back as x (ICU formats a double from its shortest representation)."""
    neg = x < 0 or (x == 0 and math.copysign(1.0, x) < 0)
    mag = Fraction(Decimal(repr(abs(x))))
    n = _half_away(mag, 3)
    whole, frac = divmod(n, 1000)
    frac_s = str(frac).rjust(3, '0').rstrip('0')
    return ('-' if neg else '') + _group(str(whole)) + ('.' + frac_s if frac_s else '')


def js_round(x: float) -> float:
    """Math.round: the nearest integer, a tie toward +∞; -0 for -0.5 <= x < 0."""
    if x == 0 or (x < 0 and x >= -0.5):
        return math.copysign(0.0, x)
    f = Fraction(x) + Fraction(1, 2)
    return float(f.numerator // f.denominator)


def site(stored, fmt: str) -> str:
    """What entities.ts formatFig prints for the stored double."""
    F = _fmt(fmt)
    x = float(stored)
    if not math.isfinite(x):
        raise ValueError(f'not a finite figure: {stored!r}')
    if F.kind == 'locale':
        return F.prefix + js_to_locale(x) + F.suffix
    if F.kind == 'round_locale':
        s = js_to_locale(js_round(x))
        return F.prefix + (MINUS + s[1:] if s.startswith('-') else s) + F.suffix
    y = _ieee(x, F.scale)
    if F.kind == 'precision':
        s = js_to_precision(y, F.places)
        return F.prefix + (MINUS + s[1:] if s.startswith('-') and F.sign == 'minus' else s) + F.suffix
    if F.sign == 'js':
        return F.prefix + js_to_fixed(y, F.places) + F.suffix
    if F.sign == 'minus':
        s = js_to_fixed(y, F.places)
        return F.prefix + (MINUS + s[1:] if s.startswith('-') else s) + F.suffix
    mag = js_to_fixed(abs(y), F.places)
    if F.sign == 'plus_minus':
        sign = '+' if x >= 0 else MINUS
    elif F.sign == 'blank0':
        sign = '' if x == 0 else ('+' if x > 0 else MINUS)
    elif F.sign == 'neg_nonzero':
        sign = MINUS if x < 0 and mag != _fixed_digits(0, F.places) else ''
    else:
        raise ValueError(F.sign)
    return F.prefix + sign + mag + F.suffix


# --------------------------------------------------------------------------------------------------- storing
def _printed_places(v: Fraction, F: Format) -> Optional[int]:
    """Decimals at which a printed value of magnitude |v| (in the printed unit) is rounded."""
    if F.kind == 'fixed':
        return F.places
    if F.kind == 'round_locale':
        return 0
    if F.kind == 'locale':
        return F.places
    if F.kind == 'precision':
        if v == 0:
            return None
        m = abs(v)
        e = math.floor(math.log10(m.numerator) - math.log10(m.denominator))
        while Fraction(10) ** e > m:
            e -= 1
        while Fraction(10) ** (e + 1) <= m:
            e += 1
        return F.places - 1 - e
    raise ValueError(F.kind)


def nearest_half(value, fmt: str) -> Optional[Fraction]:
    """The half of the format's printed precision nearest to `value`, in the stored unit."""
    F = _fmt(fmt)
    s = _SCALE[F.scale]
    v = _as_fraction(value) * s
    places = _printed_places(v, F)
    if places is None:
        return None
    step = Fraction(1, 10 ** places) if places >= 0 else Fraction(10 ** -places)
    k = math.floor(v / step - Fraction(1, 2))          # halves sit at (k + 1/2) * step
    lo, hi = (k + Fraction(1, 2)) * step, (k + Fraction(3, 2)) * step
    return (lo if abs(v - lo) <= abs(v - hi) else hi) / s


def is_half(value, fmt: str) -> bool:
    h = nearest_half(value, fmt)
    return h is not None and _as_fraction(value) == h


def dyadic(x: Fraction) -> bool:
    d = x.denominator
    return d & (d - 1) == 0


def store(raw, fmt: str, exact_value=None):
    """(stored double, tie or None) for one printed leaf (M1).

    raw: the leaf in the stored unit, a double from the record (or a Fraction / decimal string when the caller holds
    the exact value). exact_value: the exact value from counts, when the caller has it; by default exact(raw), and a
    double within 1e-9 of a half is taken to be that half.
    A half that is exact in binary is stored as that half; every other leaf keeps its raw double (or, when the caller
    gives the exact value, that value's nearest double). The tie record is
    {'value': stored, 'fmt': fmt, 'prints': <site string>} plus 'unsnapped': raw when the double changed.
    TieError when formatFig would not print the exact value rounded half away from zero."""
    F = _fmt(fmt)
    x = float(raw) if not isinstance(raw, (str, Decimal)) else float(Decimal(raw))
    if not math.isfinite(x):
        raise ValueError(f'not a finite figure: {raw!r}')
    given = exact_value is not None or not isinstance(raw, float)
    ex = exact(exact_value if exact_value is not None else (raw if not isinstance(raw, (str, Decimal)) else _as_fraction(raw)))
    if not given:
        h = nearest_half(Fraction(x), fmt)
        if h is not None and abs(Fraction(x) - h) <= NEAR:
            ex = h
    tie = is_half(ex, fmt)
    stored = float(ex) if given else x          # a caller's exact value is stored as its nearest double
    if tie and dyadic(ex) and Fraction(float(ex)) == ex:
        stored = float(ex)
    want, got = rule(ex, fmt), site(stored, fmt)
    if want != got:
        why = ('a half that is not exact in binary in the stored unit' if tie and not dyadic(ex)
               else f'the {F.scale} product misses the half' if tie else 'the stored double is not the exact value')
        raise TieError(f'{fmt}: formatFig prints {got!r} for {stored!r}, the rule gives {want!r} ({why}); store the '
                       f'leaf in its printed unit with a raw-unit format, or pass its exact value')
    if not tie:
        return stored, None
    rec = {'value': stored, 'fmt': fmt, 'prints': got}
    if stored != x:
        rec['unsnapped'] = x
    return stored, rec


def helper_sha256() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def rounding_block(ties: list) -> dict:
    """A payload's `rounding` object: {rule, helper_sha256, ties}."""
    return {'rule': RULE, 'helper_sha256': helper_sha256(), 'ties': list(ties)}


# ------------------------------------------------------------------------------------------------ KNOWN_TIES
class KnownTie(NamedTuple):
    source: str                  # the experiment, as plan §12.1 names it
    path: str                    # path hint: where the leaf sits in the record and on the site
    value: float                 # in the stored unit
    fmt: str
    expected: str                # what formatFig prints, equal to rule()
    unsnapped: Optional[float] = None   # the record's double, where it is not the exact value
    payload: str = ''            # the served file the leaf belongs to


_CORE, _FC, _LP = 'core-matrix-20261106.json', 'foundation-checkpoints-update.json', 'logpower-ridge-update.json'
_SJ, _ES, _AS = 'signal-jepa-eegsimpleconv-update.json', 'electrode-shift-update.json', 'clinical-aseeg-update.json'

KNOWN_TIES: tuple[KnownTie, ...] = (
    # E1: the released EEGNet beta-4ch cell is a half at two decimals only; it prints at one decimal.
    KnownTie('E1', 'beta-4ch eegnet_published mean_balanced_accuracy_pct (prints at one decimal)', 44.125, 'pct1raw', '44.1%', None, _CORE),
    KnownTie('E1', 'beta-4ch eegnet_published mean_balanced_accuracy_pct at two decimals', 44.125, 'pct2raw', '44.13%', None, _CORE),
    # E2
    KnownTie('E2', 'P/semantic-target/csp-lda-minus-eegnet delta_pp', -8.75, 'ppr1', '−8.8 pp', -8.749999999999998, _CORE),
    KnownTie('E2', 'beta-8ch deep4net mean_balanced_accuracy_pct', 52.75, 'pct1raw', '52.8%', 52.75000000000001, _CORE),
    KnownTie('E2', 'P/mi-rest/deep4net-minus-eegnet ci95_pp lower', -6.75, 'bnd1', '−6.8', None, _CORE),
    KnownTie('E2', 'S/mi-rest/shallowfbcspnet-minus-deep4net delta_pp (payload and CSV only)', 0.25, 'ppr1', '+0.3 pp', 0.25000000000000133, _CORE),
    # E4 and the Quark-G follow-up: proportions in the record, percent blocks in the payload.
    KnownTie('E4', 'Atom-L semantic-target balanced accuracy, percent (record 0.5275000000000001)', 52.75, 'pct1raw', '52.8%', None, _FC),
    KnownTie('e4g', 'Quark-G semantic-target balanced accuracy, percent (record 0.5175; IEEE ×100 gives 51.74999999999999)', 51.75, 'pct1raw', '51.8%', None, _FC),
    KnownTie('e4g', 'Quark-G mi-rest interval lower, percent (record 0.5725)', 57.25, 'pct1raw', '57.3%', None, _FC),
    # E5
    KnownTie('E5', 'P2 mean_difference_pp', 8.75, 'ppr1', '+8.8 pp', 8.750000000000004, _CORE),
    KnownTie('E5', 'P4 mean_difference_pp', 9.25, 'ppr1', '+9.3 pp', None, _CORE),
    KnownTie('E5', 'S16 interval lower', 3.25, 'bnd1', '3.3', None, _CORE),
    KnownTie('E5', 'S16 mean_difference_pp', 6.75, 'ppr1', '+6.8 pp', 6.750000000000002, _CORE),
    KnownTie('E5', 'S16 interval upper', 10.75, 'bnd1', '10.8', 10.750000000000002, _CORE),
    KnownTie('E5', 'S13 interval upper', 16.75, 'bnd1', '16.8', None, _CORE),
    KnownTie('E5', 'S14 interval lower', 3.75, 'bnd1', '3.8', None, _CORE),
    KnownTie('E5', 'S23 interval lower', 0.25, 'bnd1', '0.3', 0.24999999999999806, _CORE),
    KnownTie('E5', 'S32 interval upper', 6.25, 'bnd1', '6.3', 6.249999999999998, _CORE),
    KnownTie('E5', 'S34 interval upper', -0.75, 'bnd1', '−0.8', -0.7499999999999994, _CORE),
    KnownTie('E5', 'S12 interval upper', 7.75, 'bnd1', '7.8', 7.749999999999999, _CORE),
    KnownTie('E5', 'S39 interval lower', -1.25, 'bnd1', '−1.3', -1.2499999999999991, _CORE),
    KnownTie('E5', 'S44 interval upper', 5.25, 'bnd1', '5.3', 5.249999999999999, _CORE),
    KnownTie('E5', 'MDM mi-rest participant interval lower', 50.75, 'pct1raw', '50.8%', 50.75000000000001, _CORE),
    KnownTie('E5', 'XDAWNCov+TS+LR semantic-target (raw arm) participant interval upper', 62.75, 'pct1raw', '62.8%', 62.75000000000001, _CORE),
    KnownTie('E5', 'S3 interval upper (prints under D57)', 3.75, 'bnd1', '3.8', 3.7500000000000018, _CORE),
    # E8: the payload prints two decimals (pct2raw, ppr2, sgr2); the one-decimal strings are what any one-decimal print gives.
    KnownTie('E8', 'beta-8ch P1 interval upper, pp (record −0.40625)', -40.625, 'sgr2', '−40.63', None, _LP),
    KnownTie('E8', 'mi-rest S1 interval upper, pp, at one decimal (record −0.0975)', -9.75, 'sgr1', '−9.8', None, _LP),
    KnownTie('E8', 'beta-8ch balanced accuracy interval lower, percent, at one decimal (record 0.0475)', 4.75, 'pct1raw', '4.8%', None, _LP),
    # Signal-JEPA: two-decimal leaves print as they are; a one-decimal print rounds away.
    KnownTie('Signal-JEPA', 'mi-rest balanced_accuracy_percent', 67.25, 'pct2raw', '67.25%', 67.25000000000001, _SJ),
    KnownTie('Signal-JEPA', 'mi-rest balanced_accuracy_percent at one decimal', 67.25, 'pct1raw', '67.3%', 67.25000000000001, _SJ),
    KnownTie('Signal-JEPA', 'mi-rest paired_delta_percentage_points', -3.75, 'ppr2', '−3.75 pp', -3.749999999999998, _SJ),
    KnownTie('Signal-JEPA', 'mi-rest paired_delta_percentage_points at one decimal', -3.75, 'ppr1', '−3.8 pp', -3.749999999999998, _SJ),
    KnownTie('Signal-JEPA', 'arithmetic-rest paired interval upper', -11.25, 'sgr2', '−11.25', -11.250000000000004, _SJ),
    KnownTie('Signal-JEPA', 'arithmetic-rest paired interval upper at one decimal', -11.25, 'sgr1', '−11.3', -11.250000000000004, _SJ),
    # Electrode shift
    KnownTie('Electrode shift', 'S3-refit-loss/etrca/NB-FORWARD-1 mean_pp (eTRCA forward remaining loss)', -5.75, 'ppr1', '−5.8 pp', -5.749999999999999, _ES),
    KnownTie('Electrode shift', 'S4-spline/etrca/LEFT-1cm mean_pp', -5.75, 'ppr1', '−5.8 pp', None, _ES),
    KnownTie('Electrode shift', 'S6-1s-drop/cca/NB-RIGHT-1 mean_pp (CCA 1-s right)', -0.25, 'ppr1', '−0.3 pp', -0.24999999999999994, _ES),
    KnownTie('Electrode shift', 'arm etrca deployed NB-FORWARD-1 accuracy_pct', 55.25, 'pct1raw', '55.3%', 55.25000000000001, _ES),
    KnownTie('Electrode shift', 'arm etrca recalibrated NB-LEFT-1 accuracy_pct', 79.25, 'pct1raw', '79.3%', 79.25000000000001, _ES),
    KnownTie('Electrode shift', 'P/cca/NB-FORWARD-1 mean_pp at two decimals (prints −17.6 pp at one)', -17.625, 'sgr2', '−17.63', None, _ES),
    KnownTie('Electrode shift', 'arm cca deployed SPL-RIGHT-STEP accuracy_pct (secondary arm)', 61.75, 'pct1raw', '61.8%', 61.74999999999999, _ES),
    KnownTie('Electrode shift', 'arm fbcca deployed SPL-FORWARD-2 accuracy_pct (secondary arm)', 74.75, 'pct1raw', '74.8%', 74.74999999999999, _ES),
    KnownTie('Electrode shift', 'arm cbramod deployed NB-FORWARD-1 interval95_pct upper', 27.75, 'pct1raw', '27.8%', 27.749999999999996, _ES),
    # ASEEG: not a half; its second decimal is what the plan pins.
    KnownTie('ASEEG', 'P1 difference (proportion; ppFmt picks pp2)', -0.00047058823529422256, 'pp2', '−0.05 pp', None, _AS),
)


def known_ties(source: Optional[str] = None, payload: Optional[str] = None) -> list[KnownTie]:
    return [t for t in KNOWN_TIES if (source is None or t.source == source) and (payload is None or t.payload == payload)]
