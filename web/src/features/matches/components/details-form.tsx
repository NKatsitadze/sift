'use client';

import { NotebookPenIcon } from 'lucide-react';
import { useRef, useState } from 'react';
import { toast } from 'sonner';

import { saveDetails } from '../actions';

import type { Match } from '../lib/types';

const PAUSE = 800;

/** Saves by itself after a short pause, so a note can't be lost by moving to another job. */
export function DetailsForm({ match, today }: { match: Match; today: string }) {
  const [note, setNote] = useState(match.note);
  const [appliedOn, setAppliedOn] = useState(match.appliedOn ?? '');
  const [state, setState] = useState<'idle' | 'saving' | 'saved'>('idle');
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const change = (next: { note: string; appliedOn: string }) => {
    setNote(next.note);
    setAppliedOn(next.appliedOn);
    setState('saving');
    clearTimeout(timer.current);
    timer.current = setTimeout(() => void save(next), PAUSE);
  };
  const save = async (next: { note: string; appliedOn: string }) => {
    const { ok } = await saveDetails(match.id, { note: next.note, appliedOn: next.appliedOn || null }).catch(() => ({ ok: false }));
    setState(ok ? 'saved' : 'idle');
    if (!ok) toast.error('Your note didn’t save. Check your connection and change it again.', { description: match.job.title });
  };

  const applied = match.status === 'applied';
  return (
    <section className="grid gap-4 rounded-xl border-2 border-brand-mid bg-brand-soft p-4 sm:p-5">
      <h3 className="flex items-center gap-2 text-lg font-bold">
        <NotebookPenIcon aria-hidden className="size-5 text-brand" />{applied ? 'My application' : 'My note'}
      </h3>
      {applied ? (
        <label className="grid gap-1 text-sm font-semibold">
          Applied on
          <input type="date" value={appliedOn} max={today} onChange={(event) => change({ note, appliedOn: event.target.value })}
            className="h-11 w-44 rounded-lg border border-input bg-card px-3 text-base font-normal" />
        </label>
      ) : null}
      <label className="grid gap-1 text-sm font-semibold">
        <span className={applied ? undefined : 'sr-only'}>My note</span>
        <textarea value={note} maxLength={2000} rows={3} placeholder="Only you can see this"
          onChange={(event) => change({ note: event.target.value, appliedOn })}
          className="rounded-lg border border-input bg-card px-3 py-2 text-base font-normal" />
      </label>
      <p role="status" className="-mt-2 text-xs text-muted-foreground">
        {{ idle: 'Saves by itself', saving: 'Saving...', saved: 'Note saved' }[state]}
      </p>
    </section>
  );
}
