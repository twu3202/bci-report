// One rounding rule for every printed figure (Release Layout Plan M1, §12.1, round summary G1): a printed figure is
// its exact value rounded half away from zero at the printed precision. Twin of pipeline/publication/site_rounding.py
// for the check modules; it lives outside scripts/checks/, so check-workbench.mjs never runs it as a module.
//
//   ruleString(rawOrDecimalString, fmt)  the rule, in exact decimal arithmetic: a number is taken at its exact binary
//                                        value snapped to 12 decimals (site_rounding.exact); a decimal string is taken
//                                        as it is (the exact value from counts)
//   siteString(raw, fmt)                 what entities.ts formatFig prints for the stored double
//   isHalf(rawOrDecimalString, fmt)      whether the exact value sits on a half of the format's printed precision
//
// FORMATS mirrors formatFig case by case, as site_rounding.FORMATS does (its test parses formatFig).

export const FORMATS = {
  pct1: { kind: 'fixed', scale: '*100', places: 1, sign: 'js', prefix: '', suffix: '%' },
  pct1raw: { kind: 'fixed', scale: '', places: 1, sign: 'js', prefix: '', suffix: '%' },
  pct2raw: { kind: 'fixed', scale: '', places: 2, sign: 'js', prefix: '', suffix: '%' },
  pp1: { kind: 'fixed', scale: '*100', places: 1, sign: 'plus_minus', prefix: '', suffix: ' pp' },
  pp2: { kind: 'fixed', scale: '*100', places: 2, sign: 'blank0', prefix: '', suffix: ' pp' },
  sgn2: { kind: 'fixed', scale: '*100', places: 2, sign: 'blank0', prefix: '', suffix: '' },
  pct2: { kind: 'fixed', scale: '*100', places: 2, sign: 'js', prefix: '', suffix: '%' },
  sgn1: { kind: 'fixed', scale: '*100', places: 1, sign: 'plus_minus', prefix: '', suffix: '' },
  sgn3: { kind: 'fixed', scale: '', places: 3, sign: 'plus_minus', prefix: '', suffix: '' },
  auc3: { kind: 'fixed', scale: '', places: 3, sign: 'js', prefix: '', suffix: '' },
  auc2: { kind: 'fixed', scale: '', places: 2, sign: 'js', prefix: '', suffix: '' },
  num3: { kind: 'fixed', scale: '', places: 3, sign: 'minus', prefix: '', suffix: '' },
  count: { kind: 'locale', scale: '', places: 3, sign: 'js', prefix: '', suffix: '' },
  s1: { kind: 'fixed', scale: '', places: 1, sign: 'minus', prefix: '', suffix: ' s' },
  m2: { kind: 'fixed', scale: '/1e6', places: 2, sign: 'js', prefix: '', suffix: 'M' },
  ppr2: { kind: 'fixed', scale: '', places: 2, sign: 'blank0', prefix: '', suffix: ' pp' },
  sgr2: { kind: 'fixed', scale: '', places: 2, sign: 'blank0', prefix: '', suffix: '' },
  ms2: { kind: 'fixed', scale: '*1000', places: 2, sign: 'js', prefix: '', suffix: ' ms' },
  int0: { kind: 'round_locale', scale: '', places: 0, sign: 'minus', prefix: '', suffix: '' },
  sig3: { kind: 'precision', scale: '', places: 3, sign: 'minus', prefix: '', suffix: '' },
  gap2: { kind: 'fixed', scale: '', places: 2, sign: 'js', prefix: '', suffix: ' pp' },
  ppr1: { kind: 'fixed', scale: '', places: 1, sign: 'blank0', prefix: '', suffix: ' pp' },
  bnd1: { kind: 'fixed', scale: '', places: 1, sign: 'neg_nonzero', prefix: '', suffix: '' },
  sgr1: { kind: 'fixed', scale: '', places: 1, sign: 'blank0', prefix: '', suffix: '' },
  cm2: { kind: 'fixed', scale: '', places: 2, sign: 'js', prefix: '', suffix: ' cm' },
  num1: { kind: 'fixed', scale: '', places: 1, sign: 'minus', prefix: '', suffix: '' },
};
const MINUS = '−';
const SNAP = 12;
const fmtOf = fmt => { const F = FORMATS[fmt]; if (!F) throw new Error(`unknown format ${fmt}; formatFig has no default case`); return F; };
const pow10 = k => 10n ** BigInt(k);
const abs = n => (n < 0n ? -n : n);

// ------------------------------------------------------------------------------- exact decimals {n, s}: n / 10^s
/** The exact decimal value of a double (every finite double is a finite decimal). */
function binaryDecimal(x) {
  if (!Number.isFinite(x)) throw new Error(`not a finite figure: ${x}`);
  if (x === 0) return { n: 0n, s: 0 };
  const dv = new DataView(new ArrayBuffer(8));
  dv.setFloat64(0, x);
  const bits = dv.getBigUint64(0);
  const neg = bits >> 63n === 1n;
  const e = Number((bits >> 52n) & 0x7ffn);
  let m = bits & 0xfffffffffffffn;
  let exp;
  if (e === 0) exp = -1074; else { m |= 1n << 52n; exp = e - 1075; }
  let n, s;
  if (exp >= 0) { n = m << BigInt(exp); s = 0; } else { n = m * 5n ** BigInt(-exp); s = -exp; }
  return { n: neg ? -n : n, s };
}
/** Half-even to `places` decimals (the snap of site_rounding.exact). */
function roundHalfEven({ n, s }, places) {
  if (s <= places) return { n, s };
  const d = pow10(s - places);
  const neg = n < 0n, a = abs(n);
  let q = a / d; const r = a % d;
  if (2n * r > d || (2n * r === d && q % 2n === 1n)) q += 1n;
  return { n: neg ? -q : q, s: places };
}
function parseDecimal(str) {
  const m = String(str).trim().match(/^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/);
  if (!m || (!m[2] && !m[3])) throw new Error(`not a decimal string: ${str}`);
  const frac = m[3] ?? '';
  let n = BigInt((m[2] || '0') + frac), s = frac.length - Number(m[4] ?? 0);
  if (s < 0) { n *= pow10(-s); s = 0; }
  return { n: m[1] === '-' ? -n : n, s };
}
/** The exact value: a number at its binary value snapped to 12 decimals; a decimal string as written. */
export function exactDecimal(v) {
  if (typeof v === 'bigint') return { n: v, s: 0 };
  if (typeof v === 'string') return parseDecimal(v);
  if (typeof v === 'number') return roundHalfEven(binaryDecimal(v), SNAP);
  throw new Error(`not a figure: ${v}`);
}
export const decimalString = ({ n, s }) => {
  const a = abs(n).toString().padStart(s + 1, '0');
  return (n < 0n ? '-' : '') + (s ? `${a.slice(0, -s)}.${a.slice(-s)}` : a);
};
function scaleBy({ n, s }, scale) {
  const shift = scale === '*100' ? -2 : scale === '*1000' ? -3 : scale === '/1e6' ? 6 : 0;
  let t = s + shift, m = n;
  if (t < 0) { m *= pow10(-t); t = 0; }
  return { n: m, s: t };
}
/** |value| rounded half away from zero at `places` decimals (places may be negative), as an integer count of 10^-places. */
function halfAway({ n, s }, places) {
  const a = abs(n);
  if (s <= places) return a * pow10(places - s);
  const d = pow10(s - places);
  const q = a / d, r = a % d;
  return 2n * r >= d ? q + 1n : q;
}
const fixedDigits = (q, places) => {
  const t = q.toString().padStart(places + 1, '0');
  return places > 0 ? `${t.slice(0, -places)}.${t.slice(-places)}` : t;
};
const group = intDigits => intDigits.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
/** The decimal exponent of a non-zero value: floor(log10 |value|). */
const exponentOf = ({ n, s }) => abs(n).toString().length - 1 - s;

function precisionDigits(v, p) {
  let e = exponentOf(v);
  let q = halfAway(v, p - 1 - e);
  if (q >= pow10(p)) { q /= 10n; e += 1; }
  const m = q.toString();
  if (e < -6 || e >= p) return m[0] + (p > 1 ? '.' + m.slice(1) : '') + 'e' + (e > 0 ? '+' : '-') + Math.abs(e);
  if (e === p - 1) return m;
  if (e >= 0) return `${m.slice(0, e + 1)}.${m.slice(e + 1)}`;
  return '0.' + '0'.repeat(-(e + 1)) + m;
}

function magnitudeRule(v, F) {
  if (F.kind === 'fixed') return fixedDigits(halfAway(v, F.places), F.places);
  if (F.kind === 'round_locale') return group(halfAway(v, 0).toString());
  if (F.kind === 'locale') {
    const q = halfAway(v, F.places), d = pow10(F.places);
    const frac = (q % d).toString().padStart(F.places, '0').replace(/0+$/, '');
    return group((q / d).toString()) + (frac ? '.' + frac : '');
  }
  if (F.kind === 'precision') return v.n === 0n ? fixedDigits(0n, F.places - 1) : precisionDigits(v, F.places);
  throw new Error(F.kind);
}

function signed(F, negative, zero, digits) {
  const zeroDigits = /^[0.,]*$/.test(digits);
  let sign;
  if (F.sign === 'js') sign = negative ? '-' : '';
  else if (F.sign === 'minus') sign = negative ? MINUS : '';
  else if (F.sign === 'plus_minus') sign = negative ? MINUS : '+';
  else if (F.sign === 'blank0') sign = zero ? '' : negative ? MINUS : '+';
  else if (F.sign === 'neg_nonzero') sign = negative && !zeroDigits ? MINUS : '';
  else throw new Error(F.sign);
  return F.prefix + sign + digits + F.suffix;
}

/** The exact value rounded half away from zero at the format's precision, with its sign and unit. */
export function ruleString(value, fmt) {
  const F = fmtOf(fmt);
  const v = scaleBy(exactDecimal(value), F.scale);
  return signed(F, v.n < 0n, v.n === 0n, magnitudeRule(v, F));
}

/** Whether the exact value sits on a half of the format's printed precision. */
export function isHalf(value, fmt) {
  const F = fmtOf(fmt);
  const v = scaleBy(exactDecimal(value), F.scale);
  if (v.n === 0n) return false;
  const places = F.kind === 'fixed' || F.kind === 'locale' ? F.places : F.kind === 'round_locale' ? 0 : F.places - 1 - exponentOf(v);
  // On a half: |v| × 10^places has fractional part exactly 1/2, i.e. |v| × 10^(places+1) is an integer ending in 5.
  const k = places + 1;
  if (v.s > k) {
    const d = pow10(v.s - k);
    if (abs(v.n) % d !== 0n) return false;
    return (abs(v.n) / d) % 10n === 5n;
  }
  return (abs(v.n) * pow10(k - v.s)) % 10n === 5n;
}

// ------------------------------------------------------------------------------------- the site, as it prints
const minus = s => s.replace(/^-/, MINUS);
/** What entities.ts formatFig prints for the stored double, by the same operations. */
export function siteString(raw, fmt) {
  const F = fmtOf(fmt);
  const x = Number(raw);
  if (F.kind === 'locale') return F.prefix + x.toLocaleString('en-US') + F.suffix;
  if (F.kind === 'round_locale') return F.prefix + minus(Math.round(x).toLocaleString('en-US')) + F.suffix;
  const y = F.scale === '*100' ? x * 100 : F.scale === '*1000' ? x * 1000 : F.scale === '/1e6' ? x / 1e6 : x;
  if (F.kind === 'precision') return F.prefix + (F.sign === 'minus' ? minus(y.toPrecision(F.places)) : y.toPrecision(F.places)) + F.suffix;
  if (F.sign === 'js') return F.prefix + y.toFixed(F.places) + F.suffix;
  if (F.sign === 'minus') return F.prefix + minus(y.toFixed(F.places)) + F.suffix;
  const mag = Math.abs(y).toFixed(F.places);
  let sign;
  if (F.sign === 'plus_minus') sign = x >= 0 ? '+' : MINUS;
  else if (F.sign === 'blank0') sign = x === 0 ? '' : x > 0 ? '+' : MINUS;
  else if (F.sign === 'neg_nonzero') sign = x < 0 && mag !== (0).toFixed(F.places) ? MINUS : '';
  else throw new Error(F.sign);
  return F.prefix + sign + mag + F.suffix;
}
