'use client';

import { BookmarkIcon, SendIcon, Undo2Icon, type LucideIcon } from 'lucide-react';
import Link from 'next/link';

import { Button } from '@/shared/components/ui/button';

import { ActionButton } from './action-button';
import { DetailsForm } from './details-form';
import { EmptyState } from './empty-state';
import { JobBrowser } from './job-browser';
import { useBrowser } from '../hooks/use-browser';
import { useOpenGroups } from '../hooks/use-open-groups';

import type { Match, Status } from '../lib/types';

type Tracked = Exclude<Status, 'new' | 'hidden'>;
interface Move { to: Status; label: string; hint: string; Icon: LucideIcon }
const MOVES: Record<Tracked, Move[]> = {
  saved: [{ to: 'applied', label: 'I applied', hint: 'A', Icon: SendIcon }, { to: 'new', label: 'Remove from Saved', hint: 'R', Icon: Undo2Icon }],
  applied: [{ to: 'saved', label: 'Move to Saved', hint: 'S', Icon: BookmarkIcon }],
};
const EMPTY: Record<Tracked, [LucideIcon, string, string]> = {
  saved: [BookmarkIcon, 'Nothing saved yet', 'Press Save on a job you want to come back to.'],
  applied: [SendIcon, 'No applications yet', 'Mark a job as applied to keep its date and your notes here.'],
};

export function TrackedList({ title, status, matches, today }: { title: string; status: Tracked; matches: Match[]; today: string }) {
  const { selection, triage, act } = useBrowser(today);
  const groups = useOpenGroups();
  const left = matches.filter((match) => !triage.isGone(match));
  const run = (match: Match, to: Status) => act(left, match, () => triage.move(match, to));
  const [EmptyIcon, emptyTitle, emptyText] = EMPTY[status];
  return (
    <JobBrowser
      matches={left}
      today={today}
      selection={selection}
      groups={groups}
      toolbar={null}
      heading={left.length
        ? <h1 className="py-1 text-xl font-extrabold">{title} <span className="text-muted-foreground tabular-nums">{left.length}</span></h1>
        : <h1 className="sr-only">{title}</h1>}
      empty={(
        <EmptyState Icon={EmptyIcon} title={emptyTitle}>
          <p>{emptyText}</p>
          <Button asChild className="mt-5 h-11 px-5"><Link href="/">See your matches</Link></Button>
        </EmptyState>
      )}
      keys={(match) => Object.fromEntries(MOVES[status].map(({ to, hint }) => [hint.toLowerCase(), () => run(match, to)]))}
      actions={(match) => MOVES[status].map(({ to, label, hint, Icon }) => (
        <ActionButton key={to} Icon={Icon} label={label} hint={hint} onClick={() => run(match, to)} />
      ))}
      extra={(match) => <DetailsForm match={match} today={today} />}
    />
  );
}
