/**
 * The share card every page points `og:image` at: public/og.png.
 *
 * scripts/generate-brand-assets.py draws it, with the core matrix's counts read
 * from mvp.json and core-matrix-20261106.json, and records the file's SHA-256, size, text and counts in
 * scripts/brand-assets.json. The counts here are derived the same way, so the
 * alt text says what the picture says; check-workbench.mjs compares the
 * recorded counts with these and the recorded hash with the served file.
 */
import { matrixCounts } from './core-matrix';
import { chrome, type Locale, type ShareCounts } from './i18n';

export const shareCounts: ShareCounts = {
  protocols: matrixCounts.protocols,
  datasets: matrixCounts.datasets,
  comparisons: matrixCounts.comparisons,
  methods: matrixCounts.methods,
};

export const shareCard = {
  path: '/og.png',
  width: 1200,
  height: 630,
  type: 'image/png',
  alt: (locale: Locale) => chrome[locale].shareAlt(shareCounts),
} as const;
