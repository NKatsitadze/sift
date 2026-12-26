'use client';

import { ChevronDownIcon, EyeOffIcon } from 'lucide-react';
import { useEffect, useRef, type ReactNode } from 'react';

import { cn } from '@/shared/lib/utils';

import { LEVEL_LABEL } from '../lib/match-level';

import type { GroupId } from '../hooks/use-open-groups';

/** One color that fades as the match gets weaker, so the order is visible before reading. */
const COUNT: Record<GroupId, string> = {
  top: 'bg-brand text-brand-ink',
  strong: 'bg-brand-mid text-brand-mid-ink',
  good: 'bg-card text-foreground ring-2 ring-brand-mid ring-inset',
  partial: 'bg-card text-muted-foreground ring-1 ring-input ring-inset',
  unscored: 'bg-card text-muted-foreground ring-1 ring-input ring-inset',
  hidden: 'bg-muted text-foreground',
};

interface Props { id: GroupId; count: number; open: boolean; onToggle: () => void; children: ReactNode }

/** Opens and closes on click. The heading stays in view while its jobs scroll by: under the menu on tablets, at the top elsewhere. */
export function JobGroup({ id, count, open, onToggle, children }: Props) {
  const section = useRef<HTMLElement>(null);
  const wasOpen = useRef(open);
  useEffect(() => {
    // Closing a long group from its middle would otherwise leave the reader somewhere further down the list.
    if (wasOpen.current && !open) section.current?.scrollIntoView({ block: 'nearest' });
    wasOpen.current = open;
  }, [open]);

  return (
    <section ref={section} aria-labelledby={`group-${id}`} className={cn(id === 'hidden' && 'mt-4')}>
      <div className="sticky top-0 z-10 bg-background px-2 py-1 sm:top-14 lg:top-0">
        <h2 id={`group-${id}`} className="text-base tracking-normal">
          <button
            type="button"
            aria-expanded={open}
            aria-controls={`jobs-${id}`}
            onClick={onToggle}
            className={cn(
              'flex h-11 w-full items-center gap-2 rounded-lg px-2 text-left font-extrabold hover:brightness-95 sm:px-3 dark:hover:brightness-110',
              id === 'hidden' ? 'border border-input bg-card' : 'bg-group',
            )}
          >
            <ChevronDownIcon aria-hidden className={cn('size-4 shrink-0 transition-transform', !open && '-rotate-90')} />
            {id === 'hidden' ? <EyeOffIcon aria-hidden className="size-4 shrink-0" /> : null}
            {id === 'hidden' ? 'Hidden jobs' : LEVEL_LABEL[id]}{' '}
            <span className={cn('ml-auto grid h-7 min-w-9 place-items-center rounded-md px-2 text-sm font-bold tabular-nums', COUNT[id])}>{count}</span>
          </button>
        </h2>
      </div>
      <ul id={`jobs-${id}`} hidden={!open} className="pb-3">{children}</ul>
    </section>
  );
}
