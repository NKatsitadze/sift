'use client';

import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { toast } from 'sonner';

import { blockCompany, setStatus, unblockCompany, type ActionResult } from '../actions';

import type { CompanyReason, HideReason, Match, Status } from '../lib/types';

const DONE: Record<Status, string> = { new: 'Moved back to Matches', saved: 'Saved', applied: 'Marked as applied', hidden: 'Hidden' };
const VIEW: Partial<Record<Status, { label: string; href: '/saved' | '/applied' }>> = {
  saved: { label: 'View saved', href: '/saved' }, applied: { label: 'View applied', href: '/applied' },
};
const FAILED = 'That didn’t save. Check your connection and try again.';

/** A job can leave one list and show up in another on the same page, so what's gone is "this job from that list". */
const place = (id: string, status: Status) => `${status}:${id}`;

/** A click hides the card at once, saves in the background, puts it back if saving fails, and always offers undo. */
export function useTriage(today: string, onUndo: (id: string) => void) {
  const router = useRouter();
  const [gone, setGone] = useState<ReadonlySet<string>>(new Set());

  const isGone = (match: Match) => gone.has(place(match.id, match.status));
  const remove = (ids: string[], from: Status) => setGone((old) => new Set([...old, ...ids.map((id) => place(id, from))]));
  const restore = (ids: string[], to: Status) => {
    const back = ids.map((id) => place(id, to));
    setGone((old) => new Set([...old].filter((one) => !back.includes(one))));
  };
  const bringBack = (match: Match, ids: string[]) => {
    restore(ids, match.status);
    onUndo(match.id);
  };
  const attempt = async (save: () => Promise<ActionResult>): Promise<ActionResult> => {
    try {
      return await save();
    } catch {
      return { ok: false };
    }
  };

  const move = async (match: Match, status: Status, reason: HideReason | null = null, note?: string) => {
    remove([match.id], match.status);
    restore([match.id], status);   // it may have left that list earlier
    const { ok } = await attempt(() => setStatus(match.id, { status, reason, appliedOn: status === 'applied' ? today : null, note }));
    if (!ok) {
      restore([match.id], match.status);
      toast.error(FAILED, { description: match.job.title });
      return;
    }
    const undo = async () => {
      const back = await attempt(() => setStatus(match.id, {
        status: match.status, reason: match.hiddenReason, appliedOn: match.appliedOn, note: note === undefined ? undefined : match.note,
      }));
      if (back.ok) bringBack(match, [match.id]);
      else toast.error(FAILED);
    };
    const view = VIEW[status];
    toast(DONE[status], {
      description: match.job.title,
      action: { label: 'Undo', onClick: () => void undo() },
      cancel: view && { label: view.label, onClick: () => router.push(view.href) },
    });
  };

  const block = async (match: Match, reason: CompanyReason) => {
    const { company } = match.job;
    remove([match.id], match.status);
    const { ok, ids = [] } = await attempt(() => blockCompany(company, reason));
    if (!ok) {
      restore([match.id], match.status);
      toast.error(FAILED, { description: match.job.title });
      return;
    }
    remove(ids, 'new');
    const undo = async () => {
      if ((await attempt(() => unblockCompany(company, ids))).ok) bringBack(match, [match.id, ...ids]);
      else toast.error(FAILED);
    };
    toast(`You won’t see ${company} again`, {
      description: ids.length > 1 ? `${ids.length} jobs hidden` : undefined, action: { label: 'Undo', onClick: () => void undo() },
    });
  };

  return { isGone, move, block };
}

export type Triage = ReturnType<typeof useTriage>;
