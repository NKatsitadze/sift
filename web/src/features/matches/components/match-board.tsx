'use client';

import { BookmarkIcon, CheckIcon, SearchXIcon, SendIcon, Undo2Icon } from 'lucide-react';
import { useState } from 'react';

import { Button } from '@/shared/components/ui/button';

import { ActionButton } from './action-button';
import { EmptyState } from './empty-state';
import { FilterBar } from './filter-bar';
import { HideMenu } from './hide-menu';
import { JobBrowser } from './job-browser';
import { ListHeading } from './list-heading';
import { SectionTabs } from './section-tabs';
import { useBrowser } from '../hooks/use-browser';
import { useOpenGroups } from '../hooks/use-open-groups';
import { matchLevel } from '../lib/match-level';
import { applyFilters, countFilters, NO_FILTERS, sortMatches, type Filters, type Sort } from '../lib/view';

import type { CompanyReason, HideReason, Match, Section } from '../lib/types';
import type { ReactNode } from 'react';

interface Props { matches: Match[]; hidden: Match[]; today: string; updated: string; footer: ReactNode }

export function MatchBoard({ matches, hidden, today, updated, footer }: Props) {
  const { selection, triage, act } = useBrowser(today);
  const left = matches.filter((match) => !triage.isGone(match));
  const groups = useOpenGroups();
  const [section, setSection] = useState<Section>(() => matches.find((match) => match.id === selection.id)?.section ?? 'best');
  const [filters, setFilters] = useState<Filters>(NO_FILTERS);
  const [sort, setSort] = useState<Sort>('fit');
  const [hiding, setHiding] = useState(false);

  const inSection = left.filter((match) => match.section === section);
  const found = sortMatches(applyFilters(inSection, filters, today), sort);
  const foundHidden = applyFilters(hidden.filter((match) => !triage.isGone(match)), filters, today);
  const count = (name: Section) => left.filter((match) => match.section === name).length;

  const changeSection = (next: Section) => {
    setSection(next);
    selection.forget();
  };
  /** After an action the next job opens, but not one from a group that was closed on purpose. */
  const nextFrom = (match: Match) => found.filter((one) => one.id === match.id || sort !== 'fit' || groups.isOpen(matchLevel(one)));
  const putBack = (match: Match) => act(foundHidden, match, () => triage.move(match, 'new'));
  const save = (match: Match) => act(nextFrom(match), match, () => triage.move(match, 'saved'));
  const apply = (match: Match) => act(nextFrom(match), match, () => triage.move(match, 'applied'));
  const hide = (match: Match, reason: HideReason | null, text?: string) =>
    act(nextFrom(match), match, () => triage.move(match, 'hidden', reason, text));
  const block = (match: Match, reason: CompanyReason) =>
    act(nextFrom(match), match, () => triage.block(match, reason), (other) => other.job.company.toLowerCase() === match.job.company.toLowerCase());

  return (
    <>
      <h1 className="sr-only">Matches</h1>
      <JobBrowser
        matches={found}
        hidden={foundHidden}
        groups={groups}
        today={today}
        selection={selection}
        grouped={sort === 'fit'}
        view={JSON.stringify([section, sort, filters])}
        toolbar={(
          <FilterBar
            filters={filters}
            roles={[...new Set(matches.map((match) => match.role))].sort()}
            sources={[...new Set(matches.flatMap((match) => match.job.sources))].sort()}
            onChange={setFilters}
          >
            <SectionTabs value={section} counts={{ best: count('best'), check: count('check'), lower: count('lower') }} onChange={changeSection} />
          </FilterBar>
        )}
        heading={(
          <ListHeading section={section} shown={found.length} total={inSection.length}
            filtered={countFilters(filters) > 0} sort={sort} updated={updated} onSort={setSort} />
        )}
        footer={footer}
        empty={inSection.length ? (
          <EmptyState Icon={SearchXIcon} title="Nothing matches these filters">
            <Button variant="outline" className="mt-3 h-11 bg-card" onClick={() => setFilters(NO_FILTERS)}>Show all {inSection.length}</Button>
          </EmptyState>
        ) : <EmptyState Icon={CheckIcon} title="You’re all caught up">New jobs appear here after the next daily run.</EmptyState>}
        keys={(match): Partial<Record<string, () => void>> => (match.status === 'hidden'
          ? { r: () => putBack(match) }
          : { s: () => save(match), a: () => apply(match), x: () => setHiding(true) })}
        actions={(match) => (match.status === 'hidden' ? (
          <ActionButton Icon={Undo2Icon} label="Put back in Matches" hint="R" onClick={() => putBack(match)} />
        ) : (
          <>
            <ActionButton Icon={BookmarkIcon} label="Save" hint="S" onClick={() => save(match)} />
            <ActionButton Icon={SendIcon} label="Applied" hint="A" onClick={() => apply(match)} />
            <HideMenu key={match.id} company={match.job.company} open={hiding} onOpenChange={setHiding}
              onHide={(reason, text) => hide(match, reason, text)} onBlock={(reason) => block(match, reason)} />
          </>
        ))}
      />
    </>
  );
}
