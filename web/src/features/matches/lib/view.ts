import type { HideReason, Match, Section } from './types';

export const SECTION_LABEL: Record<Section, string> = { best: 'Best matches', check: 'Check location', lower: 'Lower priority' };
export const SECTION_SHORT: Record<Section, string> = { best: 'Best', check: 'Check', lower: 'Lower' };
export const SECTION_HELP: Record<Section, string> = {
  best: 'Good fit, and the post itself shows you can apply from where you live.',
  check: 'Good fit, but the post doesn’t say clearly whether you can apply. Ask, or read it closely.',
  lower: 'Limited to other countries, too senior, a very small or new company, or only a partial fit.',
};
export const HIDE_LABEL: Record<HideReason, string> = {
  location: 'Only for people in another country', office: 'Office, hybrid or relocation', stack: 'Wrong skills or role',
  level: 'Too senior or too junior', salary: 'Pay is too low', company: 'Never show this company', old: 'Has been open for months',
  small: 'Company is too small', startup: 'Early-stage or unclear company', closed: 'Closed, or the link doesn’t work', other: 'Something else',
};
const ROLE_LABEL: Record<string, string> = {
  fullstack: 'Full stack', frontend: 'Frontend', ai_developer: 'AI developer', backend: 'Backend', other_engineering: 'Other engineering',
  product_designer: 'Product design', ui_ux_designer: 'UI/UX design', web_designer: 'Web design', design_engineer: 'Design engineering',
  research_or_content: 'Research or content design', other_design: 'Other design',
};
const SOURCE_LABEL: Record<string, string> = {
  board_a: 'Demo job board A', board_b: 'Demo job board B',
};
/** Job boards that ask for a link back when their jobs are shown. */
const SOURCE_URL: Record<string, string> = {
  'site:board_a': '/original?what=board', 'site:board_b': '/original?what=board',
};
export const sourceUrl = (source: string) => SOURCE_URL[source] ?? null;

export const roleLabel = (role: string) => ROLE_LABEL[role] ?? (role && role !== 'unknown' ? role.replaceAll('_', ' ') : 'Not scored');
/** "telegram:demo_jobs" -> "@demo_jobs", "company:Zephanta" -> "Zephanta careers page" */
export function sourceLabel(source: string) {
  const [kind, name = source] = source.split(':');
  if (kind === 'company') return `${name} careers page`;
  return kind === 'telegram' ? `@${name}` : SOURCE_LABEL[name] ?? name;
}

/** Where to see how big a company is. In the demo every company is invented, so the page explains itself instead. */
export const companyUrl = ({ company }: Match['job']) => (company ? '/original?what=company' : null);

/** Whole days between two calendar dates (YYYY-MM-DD). */
export function daysBetween(from: string, to: string) {
  return Math.max(0, Math.round((Date.parse(to) - Date.parse(from)) / 86_400_000));
}
export function ageLabel(postedOn: string, today: string) {
  const days = daysBetween(postedOn, today);
  if (days === 0) return 'Today';
  return days === 1 ? 'Yesterday' : `${days} days ago`;
}

const DAY = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short' });
const DAY_AND_YEAR = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short', year: 'numeric' });
/** When the person applied. The year is only needed once "26 Dec" could mean two different days. */
export function appliedLabel(appliedOn: string | null, today: string) {
  if (!appliedOn) return 'Applied';
  return `Applied ${(daysBetween(appliedOn, today) > 180 ? DAY_AND_YEAR : DAY).format(new Date(appliedOn))}`;
}

/** Saved and Applied: the latest first. The date the person entered counts more than when they pressed the button. */
export const latestFirst = (matches: Match[]) => [...matches].sort((first, second) =>
  (second.appliedOn ?? '').localeCompare(first.appliedOn ?? '') || (second.statusAt ?? '').localeCompare(first.statusAt ?? ''));

/** Job links come from strangers. Anything that isn't a normal web address becomes unusable. */
export function safeUrl(url: string) {
  try {
    return ['http:', 'https:'].includes(new URL(url).protocol) ? url : null;
  } catch {
    return null;
  }
}

export interface Filters { query: string; role: string; maxAge: number; source: string; salaryOnly: boolean }
export const NO_FILTERS: Filters = { query: '', role: '', maxAge: 0, source: '', salaryOnly: false };

export const countFilters = (filters: Filters) =>
  [filters.query.trim(), filters.role, filters.maxAge, filters.source, filters.salaryOnly].filter(Boolean).length;

export function applyFilters(matches: Match[], filters: Filters, today: string) {
  const words = filters.query.toLowerCase().split(/\s+/).filter(Boolean);
  return matches.filter(({ job, ...match }) => {
    const text = `${job.title} ${job.company} ${job.location} ${match.reason}`.toLowerCase();
    return words.every((word) => text.includes(word))
      && (!filters.role || match.role === filters.role)
      && (!filters.maxAge || daysBetween(job.postedOn, today) <= filters.maxAge)
      && (!filters.source || job.sources.includes(filters.source))
      && (!filters.salaryOnly || job.salary !== '');
  });
}

export type Sort = 'fit' | 'newest';

/** Best fit: in steps of 10, newest first inside a step, the same order as the daily report. */
export function sortMatches(matches: Match[], sort: Sort = 'fit') {
  return [...matches].sort((first, second) =>
    (sort === 'newest' ? second.job.postedOn.localeCompare(first.job.postedOn) : 0)
    || (sort === 'fit' ? Number(second.scored) - Number(first.scored) : 0)   // without a score there is nothing to compare
    || Math.floor(second.fit / 10) - Math.floor(first.fit / 10)
    || second.job.postedOn.localeCompare(first.job.postedOn)
    || second.fit - first.fit
    || first.id.localeCompare(second.id));
}
