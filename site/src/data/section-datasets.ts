/**
 * Datasets whose results sit in a section of a question page rather than on a page of their own (round plan S6, owner
 * decision D52 following IESSEEG): the rows of /datasets/'s second table. Each row reads its dataset's export: IESSEEG
 * (clinical-iesseeg-update.json), MIND (dataset-checks-update.json), eldBETA (eldbeta-cohort-update.json) and ASEEG
 * (clinical-aseeg-update.json), by the export's own placement and rights. Damm and NeBULA are status-only and are not
 * listed. The Chinese of each task is keyed by the export's English, so a changed export without a matching rendering
 * stops the build. No figure is printed, and none of these rows adds a dataset page or a count.
 */
import ies from './clinical-iesseeg-update.json';
import dc from './dataset-checks-update.json';
import eld from './eldbeta-cohort-update.json';
import aseeg from './clinical-aseeg-update.json';
import type { Locale } from './i18n';

export interface SectionDataset {
  id: string; name: string; source: string; task: Record<Locale, string>;
  /** The section that publishes the results, as a path with its anchor. */
  section: string; where: Record<Locale, string>; license: Record<Locale, string>;
}
const need = (ok: unknown, what: string) => { if (!ok) throw new Error(`section-datasets.ts: ${what}`); };
const ZH_TASK: Record<string, string> = {
  'Case/control discrimination from one awake minute of EEG per person': '从每人一分钟的清醒期 EEG 判别病例与对照',
  'Four-class directional motor imagery of the right upper limb with EEG and fNIRS; here the EEG of stored codes 4 versus 5 and 6 versus 7.':
    '右上肢四类方向运动想象，同时记录 EEG 与 fNIRS；这里取存储编码 4 对 5 与 6 对 7 的 EEG。',
  'Nine-target SSVEP selection by older adults, recorded in seven blocks per person.': '老年人在九个目标中做 SSVEP 选择，每人记录七个组块。',
  'Case/control discrimination from resting EEG, beside age and sex': '从静息态 EEG 判别病例与对照，并与年龄和性别并列',
};
const task = (en: string): Record<Locale, string> => { need(en in ZH_TASK, `a Chinese rendering of "${en}"`); return { en, zh: ZH_TASK[en] }; };
const shortName = (full: string) => full.split(/ · |: /)[0];
const licence = (s: string): Record<Locale, string> => { const t = s.replace(/^CC-BY-/, 'CC BY '); return { en: t, zh: t }; };

const I: any = ies, A: any = aseeg, E: any = eld, M: any = (dc as any).mind2026;
need(I.placement.dataset_page === false && A.placement.dataset_page === false && M.dataset_page === false && E.placement.dataset_page === null,
  'none of the four has a page of its own');
need(E.placement.page === '/topics/data-quality/' && E.placement.section === 'eldbeta' && I.placement.section === 'iesseeg' && A.placement.section === 'aseeg'
  && (dc as any).placement.page === '/topics/data-quality/' && M.section === 'mind2026', 'the sections that publish their results');
need(E.cohort.participants_scored === E.cohort.participants_published && I.counts.new_dataset_pages === 0 && A.counts.new_dataset_pages === 0, 'no dataset page and no count is added');

export const sectionDatasets: SectionDataset[] = [
  { id: 'iesseeg', name: shortName(I.rights.name), source: I.rights.source, task: task(I.rights.task), section: `${I.placement.page}#${I.placement.section}`,
    where: { en: 'Clinical groups: IESSEEG', zh: '临床组别：IESSEEG' }, license: licence(I.rights.license) },
  { id: 'mind2026', name: shortName(M.rights.name), source: M.rights.source, task: task(M.rights.task), section: `${(dc as any).placement.page}#${M.section}`,
    where: { en: 'Data quality: MIND', zh: '数据质量：MIND' }, license: { en: 'CC BY 4.0 · CC BY-NC 4.0, as its sources state them', zh: 'CC BY 4.0 · CC BY-NC 4.0，各来源分别如此陈述' } },
  { id: 'eldbeta', name: shortName(E.rights.name), source: E.rights.source, task: task(E.rights.task), section: `${E.placement.page}#${E.placement.section}`,
    where: { en: 'Data quality: eldBETA', zh: '数据质量：eldBETA' }, license: licence(E.rights.license) },
  { id: 'aseeg', name: shortName(A.rights.name), source: A.rights.source, task: task(A.rights.task), section: `${A.placement.page}#${A.placement.section}`,
    where: { en: 'Clinical groups: ASEEG', zh: '临床组别：ASEEG' }, license: licence(A.rights.license) },
];
need(sectionDatasets.map(d => d.name).join() === 'IESSEEG,MIND,eldBETA,ASEEG', 'the four names');
// MIND's licence cell states both licences its sources give, as the export's statements do.
need(M.rights.terms.statements.some((s: any) => s.value === 'CC BY 4.0') && M.rights.terms.statements.some((s: any) => s.value === 'CC BY-NC 4.0'), 'MIND’s sources state CC BY 4.0 and CC BY-NC 4.0');
