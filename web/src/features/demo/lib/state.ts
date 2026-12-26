import { z } from 'zod';

import { HIDE_REASONS, STATUSES, type CompanyReason, type Match } from '@/features/matches/lib/types';
import { CURRENCIES, LANGUAGES, type Profile } from '@/features/profile/lib/schema';

import { DEMO_JOBS } from '../data/jobs';
import { DEMO_PROFILE } from '../data/profile';

import type { Change, DemoJob } from './types';

const change = z.object({
  status: z.enum(STATUSES), hiddenReason: z.enum(HIDE_REASONS).nullable(), statusAt: z.string().nullable(),
  appliedOn: z.iso.date().nullable(), note: z.string().max(2000),
});
const profile = z.object({
  role: z.enum(['developer', 'designer']), level: z.enum(['junior', 'middle', 'senior', 'lead']), years: z.number(), skills: z.array(z.string()),
  languages: z.array(z.enum(LANGUAGES)), work_modes: z.array(z.enum(['remote', 'hybrid', 'office'])), city: z.string(),
  min_salary: z.number().nullable(), salary_currency: z.enum(CURRENCIES), blocked_companies: z.array(z.string()), wishes: z.string(),
});
const saved = z.object({ changes: z.record(z.string(), change), profile });

/** Everything the demo remembers: only what differs from the invented jobs. */
export interface DemoState { changes: Record<string, Change>; profile: Profile }

const FRESH: DemoState = { changes: {}, profile: DEMO_PROFILE };
const DAY = 86_400_000;

/** Whatever is in the browser's storage, the demo opens: anything unreadable means a fresh start. */
export function parseState(raw: string): DemoState {
  if (!raw) return FRESH;
  try {
    const result = saved.safeParse(JSON.parse(raw));
    return result.success ? result.data : FRESH;
  } catch {
    return FRESH;
  }
}

/** `today` minus some days, both as YYYY-MM-DD. */
export const dayBefore = (today: string, days: number) => new Date(Date.parse(today) - days * DAY).toISOString().slice(0, 10);

/** The daily search runs at 08:20. Before that, the latest one was yesterday's. */
export function lastRun(today: string, now = Date.now()) {
  const at = (day: string) => `${day}T08:20:00+04:00`;
  return Date.parse(at(today)) <= now ? at(today) : at(dayBefore(today, 1));
}

function original(job: DemoJob, today: string): Change {
  const { done } = job;
  if (!done) return { status: 'new', hiddenReason: null, statusAt: null, appliedOn: null, note: '' };
  const day = dayBefore(today, done.daysAgo);
  return {
    status: done.status, hiddenReason: done.reason ?? null, statusAt: `${day}T09:00:00.000Z`, appliedOn: done.status === 'applied' ? day : null,
    note: done.note ?? '',
  };
}

export function toMatches(state: DemoState, today: string, origin: string): Match[] {
  return DEMO_JOBS.map((job) => ({
    id: job.id, section: job.section, fit: job.fit, scored: !job.notScored, role: job.role, frontendShare: job.frontendShare ?? -1,
    yearsMin: job.yearsMin ?? -1, reason: job.reason, caution: job.caution ?? '', resent: false, foundAt: dayBefore(today, job.age),
    ...(state.changes[job.id] ?? original(job, today)),
    job: {
      title: job.title, company: job.company, location: job.location, salary: job.salary ?? '', url: `${origin}/original?what=job`,
      postedOn: dayBefore(today, job.age), dateIsOriginal: !job.ageUnsure, sources: job.sources, pageState: job.closed ? 'closed' : 'open',
    },
  }));
}

export function changeJobs(state: DemoState, ids: string[], today: string, part: Partial<Change>): DemoState {
  const jobs = DEMO_JOBS.filter((job) => ids.includes(job.id));
  const changes = jobs.map((job) => [job.id, { ...(state.changes[job.id] ?? original(job, today)), ...part }] as const);
  return { ...state, changes: { ...state.changes, ...Object.fromEntries(changes) } };
}

const same = (first: string, second: string) => first.trim().toLowerCase() === second.trim().toLowerCase();

/** Blocks a company and hides its waiting jobs. The ids come back so it can be undone. */
export function blockIn(state: DemoState, company: string, reason: CompanyReason, today: string, now: string) {
  const ids = toMatches(state, today, '').filter((match) => match.status === 'new' && same(match.job.company, company)).map((match) => match.id);
  const blocked = state.profile.blocked_companies;
  const next = changeJobs(state, ids, today, { status: 'hidden', hiddenReason: reason, statusAt: now });
  const names = blocked.some((one) => same(one, company)) ? blocked : [...blocked, company.trim()];
  return { ids, state: { ...next, profile: { ...state.profile, blocked_companies: names } } };
}

export function unblockIn(state: DemoState, company: string, ids: string[], today: string, now: string): DemoState {
  const next = changeJobs(state, ids, today, { status: 'new', hiddenReason: null, statusAt: now });
  return { ...next, profile: { ...state.profile, blocked_companies: state.profile.blocked_companies.filter((one) => !same(one, company)) } };
}
