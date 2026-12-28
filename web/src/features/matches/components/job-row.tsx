import { TriangleAlertIcon } from 'lucide-react';

import { cn } from '@/shared/lib/utils';

import { briefLocation } from '../lib/location';
import { LEVEL_LABEL, matchLevel } from '../lib/match-level';
import { ageLabel, appliedLabel, HIDE_LABEL } from '../lib/view';

import type { Match } from '../lib/types';

interface Props { match: Match; today: string; current: boolean; showLevel: boolean; onOpen: () => void }

export function JobRow({ match, today, current, showLevel, onOpen }: Props) {
  const { job } = match;
  const [warning] = match.caution.split('\n');
  const hiddenFor = match.hiddenReason === 'other' && match.note ? match.note : match.hiddenReason && HIDE_LABEL[match.hiddenReason];
  const why = match.section === 'lower' && warning ? warning.charAt(0).toUpperCase() + warning.slice(1) : '';
  const facts = why || [briefLocation(job.location), job.salary].filter(Boolean).join(' · ');
  const detail = match.status === 'hidden' && hiddenFor ? `You said: ${hiddenFor}` : facts;
  return (
    <li className="px-2">
      <button
        id={`row-${match.id}`}
        type="button"
        aria-current={current ? 'true' : undefined}
        onClick={onOpen}
        className={cn(
          'grid w-full scroll-mt-14 grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-0.5 rounded-lg px-2 py-3 text-left hover:bg-muted sm:px-3',
          'focus-visible:-outline-offset-2', current && 'lg:bg-brand-soft lg:hover:bg-brand-soft',
        )}
      >
        <span className="line-clamp-2 leading-snug font-semibold break-words">{job.title}</span>
        {match.status === 'applied'
          ? <span className="text-right text-xs leading-6 font-semibold text-good">{appliedLabel(match.appliedOn, today)}</span>
          : <span className="text-right text-xs leading-6 text-muted-foreground">{ageLabel(job.postedOn, today)}</span>}
        <span className="truncate text-sm">{job.company || 'Company not named'}</span>
        <span className="text-right text-xs leading-5 font-semibold">{showLevel ? LEVEL_LABEL[matchLevel(match)] : ''}</span>
        <span className="col-span-2 flex min-w-0 items-center gap-1.5 text-sm text-muted-foreground">
          {warning ? <TriangleAlertIcon role="img" aria-label="Has a warning" className="size-3.5 shrink-0 text-warn" /> : null}
          <span className="truncate">{detail}</span>
        </span>
      </button>
    </li>
  );
}
