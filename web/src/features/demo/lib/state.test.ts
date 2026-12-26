import { describe, expect, it } from 'vitest';

import { blockIn, changeJobs, dayBefore, lastRun, parseState, toMatches, unblockIn } from './state';
import { DEMO_JOBS } from '../data/jobs';

const TODAY = '2027-03-01', NOW = '2027-03-01T10:00:00.000Z';
const fresh = parseState('');
const status = (state: typeof fresh, id: string) => toMatches(state, TODAY, '').find((match) => match.id === id)?.status;

describe('the invented jobs', () => {
  it('have their own id and nothing missing', () => {
    expect(new Set(DEMO_JOBS.map((job) => job.id)).size).toBe(DEMO_JOBS.length);
    for (const job of DEMO_JOBS) {
      expect(job.post.length, job.id).toBeGreaterThan(80);
      expect(job.age, job.id).toBeLessThanOrEqual(21);
      expect(job.post, job.id).not.toMatch(/https?:|www\.|@/);
      if (job.section === 'lower') expect(job.caution, job.id).toBeTruthy();
      if (job.done) expect(job.done.daysAgo, job.id).toBeLessThanOrEqual(job.age);
    }
  });
  it('count their age back from today', () => {
    expect(dayBefore(TODAY, 1)).toBe('2027-02-28');
    const match = toMatches(fresh, TODAY, 'https://demo.example')[0];
    expect(match?.job).toMatchObject({ postedOn: TODAY, url: 'https://demo.example/original?what=job' });
  });
});

it('starts fresh when the stored text is broken or from another version', () => {
  for (const bad of ['', '{', 'null', '[]', '{"changes":{}}', '{"changes":{"a":{"status":"gone"}},"profile":{}}']) expect(parseState(bad)).toEqual(fresh);
  const changed = changeJobs(fresh, ['zephanta-fullstack'], TODAY, { status: 'saved', statusAt: NOW });
  expect(parseState(JSON.stringify(changed))).toEqual(changed);
});

it('changes only what was asked, and ignores unknown jobs', () => {
  const next = changeJobs(fresh, ['indrelle-saved', 'nope'], TODAY, { status: 'applied', appliedOn: TODAY });
  expect(Object.keys(next.changes)).toEqual(['indrelle-saved']);
  expect(next.changes['indrelle-saved']?.note).toContain('portfolio');
  expect(status(next, 'zephanta-ai')).toBe('saved');
});

it('blocks a company, leaves its saved jobs alone, and can be undone', () => {
  const { ids, state } = blockIn(fresh, ' zephanta', 'small', TODAY, NOW);
  expect(ids).toEqual(['zephanta-fullstack']);
  expect([status(state, 'zephanta-fullstack'), status(state, 'zephanta-ai')]).toEqual(['hidden', 'saved']);
  expect(state.profile.blocked_companies).toContain('zephanta');
  const back = unblockIn(state, 'Zephanta', ids, TODAY, NOW);
  expect(status(back, 'zephanta-fullstack')).toBe('new');
  expect(back.profile.blocked_companies).toEqual(fresh.profile.blocked_companies);
});

it('never says the last search is in the future', () => {
  expect(lastRun(TODAY, Date.parse('2027-03-01T03:00:00+04:00'))).toBe('2027-02-28T08:20:00+04:00');
  expect(lastRun(TODAY, Date.parse('2027-03-01T09:00:00+04:00'))).toBe('2027-03-01T08:20:00+04:00');
});
