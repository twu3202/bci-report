/**
 * Counts of the further foundation encoders, computed from the payloads and never typed: the topic page, the topics
 * card and the description all read them here, so REVE Small dropping out of the checkpoints payload (M26) changes the
 * counts and nothing else. JSON imports only, so i18n.ts and the pages can import it without a cycle.
 *
 * - furtherModels: the v9 models the directory marks evaluated (eleven) plus LaBraM at Scale, the one new family.
 * - furtherCheckpoints: the v9 encoder checkpoints (the matrix's thirteen and the masking ablation's three) plus the
 *   checkpoints payload's models (six with REVE Small, five without) plus Quark-G (23 or 22).
 * - riEncoders, riTasks, riCheckpoints: the random-initialization controls' encoders, protocols and checkpoints.
 */
import fm from './foundation-models-update.json';
import fc from './foundation-checkpoints-update.json';
import ri from './random-init-controls-update.json';

const V9 = (fm as unknown as { results: { 'foundation-models-v9': { models: unknown[]; directory_status: { suggested_status: string }[] } } })
  .results['foundation-models-v9'];
const FC = fc as unknown as { models: unknown[]; quark_giant?: unknown };
const RI = ri as unknown as { encoders: unknown[]; protocols: unknown[] };

const v9Evaluated = V9.directory_status.filter(d => /^Evaluated/.test(d.suggested_status)).length;
const v9Checkpoints = V9.models.length;

/** Evaluated v9 models, and LaBraM at Scale. */
export const furtherModels: number = v9Evaluated + 1;
/** Further encoder checkpoints: v9's, the checkpoints payload's models, and Quark-G. */
export const furtherCheckpoints: number = v9Checkpoints + FC.models.length + (FC.quark_giant ? 1 : 0);
export const riEncoders: number = RI.encoders.length;
export const riTasks: number = RI.protocols.length;
/** One checkpoint per control encoder. */
export const riCheckpoints: number = riEncoders;

if (!(riCheckpoints < furtherCheckpoints)) throw new Error('fm-counts.ts: the controls cover fewer checkpoints than the further encoders');
