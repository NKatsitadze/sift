'use client';

import { useEffect, useRef } from 'react';

import { cn } from '@/shared/lib/utils';

import { ActionBar } from './action-bar';
import { JobDetail } from './job-detail';
import { JobGroup } from './job-group';
import { JobRow } from './job-row';
import { ResizeHandle } from './resize-handle';
import { useShortcuts } from '../hooks/use-shortcuts';
import { PANES } from '../lib/list-width';
import { groupByLevel, matchLevel } from '../lib/match-level';
import { researchUrl } from '../lib/research';
import { safeUrl } from '../lib/view';

import type { OpenGroups } from '../hooks/use-open-groups';
import type { Selection } from '../hooks/use-selection';
import type { Match } from '../lib/types';
import type { ReactNode } from 'react';

interface Props {
  matches: Match[];
  /** Shown closed, after the matches. */
  hidden?: Match[];
  today: string;
  selection: Selection;
  groups: OpenGroups;
  grouped?: boolean;
  /** Names what the list shows. When it changes, the list starts at the top again. */
  view?: string;
  toolbar: ReactNode;
  heading: ReactNode;
  footer?: ReactNode;
  empty: ReactNode;
  actions: (match: Match) => ReactNode;
  keys: (match: Match) => Partial<Record<string, () => void>>;
  extra?: (match: Match) => ReactNode;
}

/** A list with the open job beside it. On phones the open job covers the list. */
export function JobBrowser(props: Props) {
  const { matches, hidden = [], today, selection, groups, grouped = false, view = '', toolbar, heading, footer, empty, actions, keys, extra } = props;
  const isChosen = (one: Match) => one.id === selection.id;
  const siblings = hidden.some(isChosen) ? hidden : matches;   // next and previous stay among the matches, or among the hidden jobs
  const chosen = siblings.findIndex(isChosen);
  const at = Math.max(chosen, 0);
  const match = siblings[at];
  const open = chosen >= 0;   // on phones nothing is open until a job is tapped; wide screens start with the first one
  /** Jobs in a closed group are skipped. */
  const isListed = (one: Match) => (siblings === hidden ? groups.isOpen('hidden') : !grouped || groups.isOpen(matchLevel(one)));
  const goTo = (target?: Match) => target && (() => selection.show(target.id));
  const previous = goTo(siblings.slice(0, at).findLast(isListed));
  const next = goTo(siblings.slice(at + 1).find(isListed));
  const link = match && safeUrl(match.job.url);
  useShortcuts(match ? {
    j: next, k: previous, o: () => { if (link) window.open(link, '_blank', 'noopener,noreferrer'); },
    i: () => { window.open(researchUrl(match.job), '_blank', 'noopener,noreferrer'); },
    ...keys(match),
  } : {});

  const list = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (selection.id === null) list.current?.scrollTo(0, 0);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only when the list itself changes, not when a job is opened
  }, [view]);
  const rows = (some: Match[], showLevel: boolean) => some.map((one) => (
    <JobRow key={one.id} match={one} today={today} current={one.id === match?.id} showLevel={showLevel} onOpen={() => selection.show(one.id)} />
  ));

  return (
    <div className={cn(
      'lg:flex lg:h-[calc(100dvh-3.5rem)] lg:flex-col',
      !match && 'flex min-h-[calc(100dvh-8.5rem)] flex-col sm:min-h-[calc(100dvh-3.5rem)]',   // the empty text sits in the middle of what is left
    )}>
      <div className={cn(open && 'max-lg:invisible')}>{toolbar}</div>
      <div className={cn(
        'mx-auto w-full max-w-screen-2xl lg:grid lg:min-h-0 lg:flex-1',
        match ? PANES : 'flex flex-1',
      )}>
        <div ref={list} className={cn(
          'lg:relative lg:min-h-0 lg:overflow-y-auto lg:overscroll-contain',
          match ? 'lg:border-r' : 'mx-auto flex w-full max-w-2xl flex-col', open && 'max-lg:invisible',
        )}>
          <div className="px-4 py-2 has-[>.sr-only]:p-0 sm:px-5">{heading}</div>
          {matches.length ? null : empty}
          <div role="group" aria-label="Jobs">
            {grouped ? groupByLevel(matches).map(({ level, matches: some }) => (
              <JobGroup key={level} id={level} count={some.length} open={groups.isOpen(level)} onToggle={() => groups.toggle(level)}>
                {rows(some, false)}
              </JobGroup>
            )) : <ul>{rows(matches, true)}</ul>}
            {hidden.length ? (
              <JobGroup id="hidden" count={hidden.length} open={groups.isOpen('hidden')} onToggle={() => groups.toggle('hidden')}>
                {rows(hidden, false)}
              </JobGroup>
            ) : null}
          </div>
          {footer ? <div className="px-2 py-4 text-sm text-muted-foreground">{footer}</div> : null}
        </div>
        {match ? (
          <div data-job-open={open ? '' : undefined}
            className={cn('flex min-h-0 flex-col bg-card max-lg:fixed max-lg:inset-0 max-lg:z-40 lg:relative', !open && 'max-lg:hidden')}>
            <ResizeHandle list={list} />
            <ActionBar url={match.job.url} position={{ at, total: siblings.length, previous, next }} onBack={selection.close}>{actions(match)}</ActionBar>
            <div key={match.id} role="region" aria-label="Job details" tabIndex={0} 
              className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain focus-visible:-outline-offset-2">
              <JobDetail match={match} today={today}>{extra?.(match)}</JobDetail>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
