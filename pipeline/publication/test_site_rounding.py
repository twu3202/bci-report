"""Tests for site_rounding.py (Release Layout Plan M1, §12.1, round summary G1).

    cd pipeline/publication && python3 -m unittest test_site_rounding -v
"""
from __future__ import annotations

import json
import random
import re
import shutil
import subprocess
import unittest
from fractions import Fraction
from pathlib import Path

import site_rounding as R

ROOT = Path(__file__).resolve().parents[2]
ENTITIES = ROOT / 'site/src/data/entities.ts'
HALF_AWAY = ROOT / 'site/scripts/lib/half-away.mjs'


# ------------------------------------------------------------------------------------- formatFig, parsed
def _template_pieces(expr: str) -> list[tuple[str, str]]:
    """A template literal as [('lit', text) | ('expr', code)], or one ('expr', code) for a plain expression."""
    expr = expr.strip()
    if not (expr.startswith('`') and expr.endswith('`')):
        return [('expr', expr)]
    s, out, i, lit = expr[1:-1], [], 0, ''
    while i < len(s):
        if s.startswith('${', i):
            if lit:
                out.append(('lit', lit))
                lit = ''
            depth, j = 1, i + 2
            while depth:
                depth += {'{': 1, '}': -1}.get(s[j], 0)
                j += 1
            out.append(('expr', s[i + 2:j - 1].strip()))
            i = j
        else:
            lit += s[i]
            i += 1
    if lit:
        out.append(('lit', lit))
    return out


def parse_case(expr: str) -> R.Format:
    pieces = _template_pieces(expr)
    exprs = [k for k, (kind, _) in enumerate(pieces) if kind == 'expr']
    ternaries = [k for k in exprs if '?' in pieces[k][1]]
    numbers = [k for k in exprs if '?' not in pieces[k][1] and re.search(r'\.to(?:Fixed|Precision|LocaleString)\(', pieces[k][1])]
    if len(numbers) != 1 or len(ternaries) > 1 or len(exprs) != len(numbers) + len(ternaries):
        raise ValueError(f'unrecognised formatFig case: {expr}')
    n = numbers[0]
    if ternaries and ternaries[0] != n - 1:
        raise ValueError(f'the sign does not sit just before the number: {expr}')
    first = ternaries[0] if ternaries else n
    prefix = ''.join(t for kind, t in pieces[:first] if kind == 'lit')
    suffix = ''.join(t for kind, t in pieces[n + 1:])
    num = re.sub(r'\s+', ' ', pieces[n][1])
    minus = num.startswith('minus(')
    absolute = 'Math.abs(' in num
    if m := re.search(r'\.toFixed\((\d+)\)', num):
        kind, places = 'fixed', int(m.group(1))
    elif m := re.search(r'\.toPrecision\((\d+)\)', num):
        kind, places = 'precision', int(m.group(1))
    elif "toLocaleString('en-US')" in num:
        kind, places = ('round_locale', 0) if 'Math.round(' in num else ('locale', 3)
    else:
        raise ValueError(f'unrecognised number expression: {num}')
    scale = '*100' if re.search(r'\*\s*100\b(?!0)', num) else '*1000' if re.search(r'\*\s*1000\b', num) else \
        '/1e6' if re.search(r'/\s*1e6\b', num) else ''
    if ternaries:
        t = re.sub(r'\s+', ' ', pieces[ternaries[0]][1])
        if re.search(r"=== 0 \? ''", t) and re.search(r"> 0 \? '\+' : '−'", t):
            sign = 'blank0'
        elif re.search(r">= 0 \? '\+' : '−'", t):
            sign = 'plus_minus'
        elif re.search(r"< 0 && .*\.toFixed\(\d+\) !== '0\.0*' \? '−' : ''", t):
            sign = 'neg_nonzero'
        else:
            raise ValueError(f'unrecognised sign expression: {t}')
        if not absolute or minus:
            raise ValueError(f'a signed case prints the magnitude: {expr}')
    else:
        if absolute:
            raise ValueError(f'a magnitude with no sign: {expr}')
        sign = 'minus' if minus else 'js'
    return R.Format(kind, scale, places, sign, prefix, suffix)


def parse_format_fig(source: str) -> dict[str, R.Format]:
    start = source.index('export function formatFig')
    body = source[start:source.index('\n}\n', start)]
    cases = re.findall(r"case\s+'(\w+)'\s*:\s*return\s+([\s\S]*?);\s*(?=case\s+'|default\b|\})", body)
    return {k: parse_case(v) for k, v in cases}


def fmt_union(source: str) -> set[str]:
    m = re.search(r'export type Fmt\s*=([\s\S]*?);', source)
    return set(re.findall(r"'(\w+)'", m.group(1)))


class FormatsMirrorEntities(unittest.TestCase):
    @unittest.skipUnless(ENTITIES.exists(), 'entities.ts is not present')
    def test_formats_equal_format_fig(self):
        src = ENTITIES.read_text(encoding='utf-8')
        parsed = parse_format_fig(src)
        self.assertEqual(set(parsed), fmt_union(src), 'formatFig has a case for every Fmt and no other')
        self.assertTrue(set(parsed) <= set(R.FORMATS), f'formats this helper does not know: {set(parsed) - set(R.FORMATS)}')
        missing = set(R.FORMATS) - set(parsed)
        self.assertTrue(missing <= R.NEW_FORMATS, f'FORMATS has cases formatFig lacks: {missing - R.NEW_FORMATS}')
        for k, f in parsed.items():
            self.assertEqual(f, R.FORMATS[k], k)

    def test_the_plan_wording_of_the_new_formats_parses_to_formats(self):
        # areas/core.md §5.4 and areas/topics.md §5.1, as s-entities adds them.
        plan = {
            'ppr1': "`${f.raw === 0 ? '' : f.raw > 0 ? '+' : '−'}${Math.abs(f.raw).toFixed(1)} pp`",
            'bnd1': "`${f.raw < 0 && Math.abs(f.raw).toFixed(1) !== '0.0' ? '−' : ''}${Math.abs(f.raw).toFixed(1)}`",
            'sgr1': "`${f.raw === 0 ? '' : f.raw > 0 ? '+' : '−'}${Math.abs(f.raw).toFixed(1)}`",
            'cm2': '`${f.raw.toFixed(2)} cm`',
            'num1': 'minus(f.raw.toFixed(1))',
        }
        for k, expr in plan.items():
            self.assertEqual(parse_case(expr), R.FORMATS[k], k)

    def test_parser_reads_every_shape(self):
        self.assertEqual(parse_case('`${(f.raw / 1e6).toFixed(2)}M`'), R.FORMATS['m2'])
        self.assertEqual(parse_case("minus(Math.round(f.raw).toLocaleString('en-US'))"), R.FORMATS['int0'])
        self.assertEqual(parse_case('minus(f.raw.toPrecision(3))'), R.FORMATS['sig3'])
        self.assertEqual(parse_case('`${(f.raw * 1000).toFixed(2)} ms`'), R.FORMATS['ms2'])
        with self.assertRaises(ValueError):
            parse_case('`${f.raw > 1 ? "a" : "b"}`')


# ------------------------------------------------------------------------------------------- known ties
class KnownTies(unittest.TestCase):
    def test_every_entry(self):
        self.assertEqual(len({(t.source, t.path, t.fmt) for t in R.KNOWN_TIES}), len(R.KNOWN_TIES))
        for t in R.KNOWN_TIES:
            with self.subTest(source=t.source, path=t.path, fmt=t.fmt):
                self.assertIn(t.fmt, R.FORMATS)
                self.assertEqual(R.site(t.value, t.fmt), t.expected)
                self.assertEqual(R.rule(t.value, t.fmt), t.expected)
                stored, tie = R.store(t.value, t.fmt)
                self.assertEqual(stored, t.value)
                self.assertEqual(R.site(stored, t.fmt), t.expected)
                if R.is_half(R.exact(t.value), t.fmt):
                    self.assertEqual(tie, {'value': t.value, 'fmt': t.fmt, 'prints': t.expected})
                else:
                    self.assertIsNone(tie)
                if t.unsnapped is not None:
                    self.assertNotEqual(t.unsnapped, t.value)
                    self.assertLess(abs(t.unsnapped - t.value), 1e-9)
                    stored, tie = R.store(t.unsnapped, t.fmt)
                    self.assertEqual(R.site(stored, t.fmt), t.expected)
                    if R.is_half(R.exact(t.value), t.fmt):
                        self.assertEqual(stored, t.value)
                        self.assertEqual(tie['unsnapped'], t.unsnapped)
                    else:
                        self.assertEqual(stored, t.unsnapped)

    def test_e5_s16_upper(self):
        # Listed among E5's near-ties: the record's double sits above the half and toFixed prints it either way.
        self.assertEqual(R.site(10.750000000000002, 'bnd1'), '10.8')
        self.assertEqual(R.store(10.750000000000002, 'bnd1'), (10.75, {'value': 10.75, 'fmt': 'bnd1', 'prints': '10.8',
                                                                       'unsnapped': 10.750000000000002}))

    def test_known_ties_by_payload(self):
        self.assertEqual({t.source for t in R.known_ties(payload='core-matrix-20261106.json')}, {'E1', 'E2', 'E5'})
        self.assertEqual(len(R.known_ties(source='E5')), 16)


# ------------------------------------------------------------------------------------------ the rule
class Rule(unittest.TestCase):
    def test_tofixed_trap(self):
        raw = -8.749999999999998
        self.assertEqual(R.site(raw, 'ppr1'), '−8.7 pp')
        stored, tie = R.store(raw, 'ppr1')
        self.assertEqual(stored, -8.75)
        self.assertEqual(R.site(stored, 'ppr1'), '−8.8 pp')
        self.assertEqual(tie, {'value': -8.75, 'fmt': 'ppr1', 'prints': '−8.8 pp', 'unsnapped': raw})

    def test_44_125(self):
        self.assertEqual(R.site(44.125, 'pct1raw'), '44.1%')
        self.assertEqual(R.site(44.125, 'pct2raw'), '44.13%')
        self.assertEqual(R.store(44.125, 'pct1raw'), (44.125, None))
        self.assertEqual(R.store(44.125, 'pct2raw'), (44.125, {'value': 44.125, 'fmt': 'pct2raw', 'prints': '44.13%'}))

    def test_scaled_format_misses_the_half(self):
        self.assertEqual(0.5175 * 100, 51.74999999999999)
        self.assertEqual(R.site(0.5175, 'pct1'), '51.7%')
        self.assertEqual(R.rule(0.5175, 'pct1'), '51.8%')
        with self.assertRaises(R.TieError):
            R.store(0.5175, 'pct1')
        self.assertEqual(R.store(51.75, 'pct1raw'), (51.75, {'value': 51.75, 'fmt': 'pct1raw', 'prints': '51.8%'}))
        self.assertEqual(R.site(51.75, 'pct1raw'), '51.8%')
        # The exporter's route: the exact percent from the record's proportion.
        self.assertEqual(R.scaled(0.5175, 100), Fraction(207, 4))
        self.assertEqual(R.store(R.scaled(0.5175, 100), 'pct1raw')[0], 51.75)
        self.assertEqual(R.store(0.5175 * 100, 'pct1raw')[0], 51.75)

    def test_non_dyadic_half_raises(self):
        with self.assertRaises(R.TieError):
            R.store(1.005, 'sgr2')
        with self.assertRaises(R.TieError):
            R.store(1.005, 'auc2')
        self.assertEqual(R.rule(Fraction(201, 200), 'auc2'), '1.01')
        self.assertEqual(R.site(1.005, 'auc2'), '1.00')

    def test_non_ties_keep_their_double(self):
        for raw, fmt, want in ((79.08928571428571, 'pct1raw', '79.1%'), (-2.416666666666667, 'ppr1', '−2.4 pp'),
                               (0.5440653297848919, 'num3', '0.544'), (3456852, 'count', '3,456,852'),
                               (-0.00047058823529422256, 'pp2', '−0.05 pp'), (-0.023309027777777783, 'pp2', '−2.33 pp')):
            stored, tie = R.store(raw, fmt)
            self.assertEqual((stored, tie), (float(raw), None))
            self.assertEqual(R.site(stored, fmt), want)
            self.assertEqual(R.rule(raw, fmt), want)

    def test_signs(self):
        self.assertEqual(R.site(0.0, 'ppr1'), '0.0 pp')
        self.assertEqual(R.site(-0.0, 'ppr1'), '0.0 pp')
        self.assertEqual(R.site(0.04, 'ppr1'), '+0.0 pp')
        self.assertEqual(R.site(-0.04, 'bnd1'), '0.0')
        self.assertEqual(R.site(-0.06, 'bnd1'), '−0.1')
        self.assertEqual(R.site(5.0, 'bnd1'), '5.0')
        self.assertEqual(R.site(-0.04, 'num1'), '−0.0')
        self.assertEqual(R.site(-0.04, 'cm2'), '-0.04 cm')
        self.assertEqual(R.site(0.0, 'pp1'), '+0.0 pp')
        self.assertEqual(R.rule(-0.04, 'bnd1'), '0.0')
        self.assertEqual(R.rule(0, 'sgr1'), '0.0')
        self.assertEqual(R.rule(Fraction(-1, 40), 'sgr1'), '−0.0')
        self.assertEqual(R.rule(Fraction(-1, 20), 'sgr1'), '−0.1')

    def test_exact_snaps_to_twelve_decimals(self):
        self.assertEqual(R.exact(0.24999999999999806), Fraction(1, 4))
        self.assertEqual(R.exact(-8.749999999999998), Fraction(-35, 4))
        self.assertEqual(R.exact(Fraction(1, 3)), Fraction(1, 3))
        self.assertEqual(R.exact(7), Fraction(7))
        self.assertEqual(R.exact('0.0475'), Fraction(19, 400))

    def test_exact_value_from_counts(self):
        # A difference of two shares of 34 people whose exact value is a half at one decimal.
        ex = Fraction(1, 4)
        self.assertEqual(R.store(0.2500000004, 'ppr1', exact_value=ex), (0.25, {'value': 0.25, 'fmt': 'ppr1', 'prints': '+0.3 pp', 'unsnapped': 0.2500000004}))
        # Without an exact value, a double within 1e-9 of a binary-exact half is that half (M1); 1e-8 away it is not.
        self.assertEqual(R.store(0.2499999996, 'ppr1')[0], 0.25)
        self.assertEqual(R.store(0.24999999, 'ppr1'), (0.24999999, None))
        # An exact value below the half is stored as its own double and prints the lower neighbour.
        below = Fraction(2499999996, 10 ** 10)
        self.assertEqual(R.store(0.2499999996, 'ppr1', exact_value=below), (0.2499999996, None))
        with self.assertRaises(R.TieError):
            R.store(1.005, 'auc2', exact_value=Fraction(201, 200))

    def test_rounding_block(self):
        b = R.rounding_block([{'value': 8.75, 'fmt': 'ppr1', 'prints': '+8.8 pp'}])
        self.assertEqual(set(b), {'rule', 'helper_sha256', 'ties'})
        self.assertRegex(b['helper_sha256'], r'^[0-9a-f]{64}$')

    def test_rule_equals_site_away_from_halves(self):
        rng = random.Random(11)
        for _ in range(20000):
            raw = rng.uniform(-150, 150) * rng.choice([1, 0.01, 1e-4, 1e4])
            for fmt, F in R.FORMATS.items():
                if F.kind == 'precision' and abs(raw) < 1e-6:
                    continue
                h = R.nearest_half(raw, fmt)
                if h is not None and abs(Fraction(raw) - h) < Fraction(1, 10 ** 8):
                    continue
                self.assertEqual(R.rule(raw, fmt), R.site(raw, fmt), (raw, fmt))


@unittest.skipUnless(shutil.which('node') and HALF_AWAY.exists(), 'node or half-away.mjs is not present')
class JsTwin(unittest.TestCase):
    """site/scripts/lib/half-away.mjs gives the same strings as this module."""

    def test_parity(self):
        rng = random.Random(5)
        vals = [t.value for t in R.KNOWN_TIES] + [t.unsnapped for t in R.KNOWN_TIES if t.unsnapped is not None]
        vals += [0.0, 0.5175, 1.005, 0.0004, 3456852.0, 1234567.8915, 9.995, -2.5, 2.5, 0.000123456]
        vals += [rng.uniform(-100, 100) for _ in range(300)] + [round(rng.uniform(-100, 100), 2) + 0.005 for _ in range(100)]
        cases = [(v, f) for v in vals for f in R.FORMATS]
        prog = ("import {ruleString, siteString, isHalf} from %s; let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
                "const c=JSON.parse(s);process.stdout.write(JSON.stringify(c.map(([v,f])=>[ruleString(v,f),siteString(v,f),isHalf(v,f)])));});"
                ) % json.dumps(HALF_AWAY.as_uri())
        out = json.loads(subprocess.run(['node', '--input-type=module', '-e', prog], input=json.dumps(cases), text=True,
                                        capture_output=True, check=True).stdout)
        for (v, f), (rule_js, site_js, half_js) in zip(cases, out):
            self.assertEqual(site_js, R.site(v, f), (v, f))
            self.assertEqual(rule_js, R.rule(v, f), (v, f))
            self.assertEqual(half_js, R.is_half(R.exact(v), f), (v, f))
        # Decimal strings: the exact value as given, no snapping.
        strs = [('0.5175', 'pct1'), ('-8.75', 'ppr1'), ('1.005', 'auc2'), ('-0.75', 'bnd1'), ('44.125', 'pct2raw'),
                ('0.000470588235294117647', 'pp2'), ('1234567.8915', 'count'), ('-2.5', 'int0'), ('0.0001234567', 'sig3')]
        prog2 = ("import {ruleString} from %s; let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{"
                 "process.stdout.write(JSON.stringify(JSON.parse(s).map(([v,f])=>ruleString(v,f))));});") % json.dumps(HALF_AWAY.as_uri())
        out2 = json.loads(subprocess.run(['node', '--input-type=module', '-e', prog2], input=json.dumps(strs), text=True,
                                         capture_output=True, check=True).stdout)
        self.assertEqual(out2, [R.rule(Fraction(s), f) for s, f in strs])


if __name__ == '__main__':
    unittest.main()
