'use client';

import { JobsSkeleton } from '@/features/matches/components/jobs-skeleton';
import { MatchBoard } from '@/features/matches/components/match-board';
import { dateTime } from '@/shared/lib/today';

import { lastRun } from '../lib/state';
import { useDemo } from '../lib/use-demo';

export function DemoMatches() {
  const demo = useDemo();
  if (!demo) return <JobsSkeleton />;
  const { matches, today } = demo;
  const hidden = matches.filter((match) => match.status === 'hidden')
    .sort((first, second) => (second.statusAt ?? '').localeCompare(first.statusAt ?? ''));
  return (
    <MatchBoard
      matches={matches.filter((match) => match.status === 'new')}
      hidden={hidden}
      today={today}
      updated={`Updated ${dateTime(lastRun(today))}.`}
      footer={<p className="px-2 max-lg:hidden sm:px-3">Keys: J next, K previous, S save, A applied, X not for me, O open job, I research.</p>}
    />
  );
}
