import { describe, expect, it } from 'vitest';

import { groupByLevel } from './match-level';
import { ageLabel, applyFilters, companyUrl, NO_FILTERS, safeUrl, sortMatches, sourceLabel, sourceUrl } from './view';

import type { Match } from './types';

const make = (id: string, over: Partial<Match> = {}, job: Partial<Match['job']> = {}): Match => ({
  id, section: 'best', fit: 80, scored: true, role: 'frontend', frontendShare: 90, yearsMin: 3, reason: 'React', caution: '', resent: false,
  foundAt: '', status: 'new', statusAt: null, appliedOn: null, note: '', hiddenReason: null, ...over,
  job: { title: 'Dev', company: 'Acme', location: 'Worldwide', salary: '', url: 'https://a.com', postedOn: '2026-12-20', dateIsOriginal: true, sources: ['site:board_a'], pageState: 'open', ...job },
});

describe('safeUrl', () => {
  it('keeps web links only', () => {
    expect(safeUrl('https://a.com/x')).toBe('https://a.com/x');
    for (const bad of ['javascript:alert(1)', 'data:text/html,x', 'nope', '']) expect(safeUrl(bad)).toBeNull();
  });
});

it('groups by match without splitting a group, jobs without a score last', () => {
  const list = [make('a', { fit: 40, scored: false }), make('b', { fit: 45 }), make('c', { fit: 92 }), make('d', { fit: 30 }), make('e', { fit: 71 }), make('f', { fit: 62 })];
  const groups = groupByLevel(sortMatches(list));
  expect(groups.map(({ level, matches }) => [level, matches.map((one) => one.id).join('')])).toEqual([
    ['top', 'c'], ['good', 'ef'], ['partial', 'bd'], ['unscored', 'a'],
  ]);
});

it('can sort by date instead of fit', () => {
  const old = make('old', { fit: 95 }, { postedOn: '2026-12-01' });
  const fresh = make('fresh', { fit: 60 }, { postedOn: '2026-12-20' });
  expect(sortMatches([old, fresh]).map((one) => one.id)).toEqual(['old', 'fresh']);
  expect(sortMatches([old, fresh], 'newest').map((one) => one.id)).toEqual(['fresh', 'old']);
});

it('labels age and sources', () => {
  expect([ageLabel('2026-12-25', '2026-12-25'), ageLabel('2026-12-24', '2026-12-25'), ageLabel('2026-12-04', '2026-12-25')]).toEqual(['Today', 'Yesterday', '21 days ago']);
  expect([sourceLabel('telegram:demo_jobs'), sourceLabel('site:board_a')]).toEqual(['@demo_jobs', 'Demo job board A']);
  expect(sourceLabel('company:Zephanta')).toBe('Zephanta careers page');
  expect([sourceUrl('site:board_a'), sourceUrl('telegram:demo_jobs')]).toEqual(['/original?what=board', null]);
});

it('filters combine', () => {
  const list = [make('a'), make('b', { role: 'fullstack' }, { salary: '$5k', title: 'Senior Dev' }), make('c', {}, { postedOn: '2026-12-01' })];
  const ids = (filters: object) => applyFilters(list, { ...NO_FILTERS, ...filters }, '2026-12-25').map((match) => match.id);
  expect(ids({})).toEqual(['a', 'b', 'c']);
  expect(ids({ maxAge: 7 })).toEqual(['a', 'b']);
  expect(ids({ query: 'senior acme', salaryOnly: true })).toEqual(['b']);
  expect(ids({ role: 'frontend', maxAge: 7 })).toEqual(['a']);
  expect(ids({ source: 'telegram:x' })).toEqual([]);
});

it('sorts by fit step, then newest', () => {
  const list = [make('old', { fit: 89 }, { postedOn: '2026-12-01' }), make('new', { fit: 81 }), make('top', { fit: 95 }, { postedOn: '2026-12-02' })];
  expect(sortMatches(list).map((match) => match.id)).toEqual(['top', 'new', 'old']);
});

it('explains itself instead of linking to a real company page', () => {
  const job = { company: 'Zephanta', url: 'https://x.com' } as Parameters<typeof companyUrl>[0];
  expect(companyUrl(job)).toBe('/original?what=company');
  expect(companyUrl({ ...job, company: '' })).toBeNull();
});
