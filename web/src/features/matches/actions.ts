import { blockIn, changeJobs, unblockIn } from '@/features/demo/lib/state';
import { readState, searchDay, writeState } from '@/features/demo/lib/store';

import type { CompanyReason, HideReason, Status } from './lib/types';

/**
 * In the real app these are server actions that check who is asking and write to Postgres.
 * The demo has the same functions with the same results, and keeps everything in the visitor's browser.
 */
export interface ActionResult { ok: boolean; ids?: string[] }

const done = (ids?: string[]): Promise<ActionResult> => Promise.resolve({ ok: true, ids });
const now = () => new Date().toISOString();

interface StatusChange { status: Status; reason?: HideReason | null; appliedOn?: string | null; note?: string }

export function setStatus(id: string, { status, reason = null, appliedOn = null, note }: StatusChange) {
  writeState(changeJobs(readState(), [id], searchDay(), {
    status, hiddenReason: status === 'hidden' ? reason : null, appliedOn: status === 'applied' ? appliedOn : null, statusAt: now(),
    ...(note === undefined ? {} : { note }),   // left out: the note stays as it is
  }));
  return done();
}

export function saveDetails(id: string, { note, appliedOn }: { note: string; appliedOn: string | null }) {
  writeState(changeJobs(readState(), [id], searchDay(), { note: note.trim(), appliedOn }));
  return done();
}

export function blockCompany(company: string, reason: CompanyReason) {
  const { ids, state } = blockIn(readState(), company, reason, searchDay(), now());
  writeState(state);
  return done(ids);
}

export function unblockCompany(company: string, ids: string[]) {
  writeState(unblockIn(readState(), company, ids, searchDay(), now()));
  return done();
}
