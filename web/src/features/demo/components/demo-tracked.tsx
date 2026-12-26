'use client';

import { JobsSkeleton } from '@/features/matches/components/jobs-skeleton';
import { TrackedList } from '@/features/matches/components/tracked-list';

import { useDemo } from '../lib/use-demo';

export function DemoTracked({ title, status }: { title: string; status: 'saved' | 'applied' }) {
  const demo = useDemo();
  if (!demo) return <JobsSkeleton title={title} />;
  const recent = demo.matches.filter((match) => match.status === status)
    .sort((first, second) => (second.statusAt ?? '').localeCompare(first.statusAt ?? ''));
  return <TrackedList title={title} status={status} matches={recent} today={demo.today} />;
}
