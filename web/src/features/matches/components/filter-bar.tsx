'use client';

import { SearchIcon, SlidersHorizontalIcon } from 'lucide-react';
import { useState, type ReactNode } from 'react';

import { Button } from '@/shared/components/ui/button';

import { countFilters, NO_FILTERS, roleLabel, sourceLabel, type Filters } from '../lib/view';

interface Props { filters: Filters; roles: string[]; sources: string[]; onChange: (filters: Filters) => void; children: ReactNode }

const FIELD = 'h-11 min-w-0 rounded-lg border border-input bg-card px-3 text-base sm:h-10 sm:text-sm';
const SELECT = `${FIELD} pr-9 text-ellipsis`;

/** One slim row: the sections (children), search, and a button that opens the rest. */
export function FilterBar({ filters, roles, sources, onChange, children }: Props) {
  const [open, setOpen] = useState(false);
  const active = countFilters({ ...filters, query: '' });
  const set = (part: Partial<Filters>) => onChange({ ...filters, ...part });
  return (
    <div className="border-b bg-background">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center gap-x-4 px-4 sm:px-6">
        {children}
        <div className="flex min-w-0 flex-1 items-center gap-2 py-2 max-sm:basis-full sm:justify-end">
          <label className="relative min-w-0 flex-1 sm:max-w-72">
            <span className="sr-only">Search jobs</span>
            <SearchIcon aria-hidden className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
            <input type="search" value={filters.query} placeholder="Title, company, place" onChange={(event) => set({ query: event.target.value })}
              className={`${FIELD} w-full pl-9`} />
          </label>
          <Button variant="outline" aria-expanded={open} aria-controls="filters" className="h-11 bg-card sm:h-10" onClick={() => setOpen(!open)}>
            <SlidersHorizontalIcon aria-hidden />Filters{active ? ` (${active})` : ''}
          </Button>
        </div>
      </div>
      <div id="filters" hidden={!open} className="border-t">
        <div className="mx-auto grid max-w-screen-2xl grid-cols-2 items-center gap-2 px-4 py-3 sm:flex sm:px-6">
          <select aria-label="Role" value={filters.role} onChange={(event) => set({ role: event.target.value })} className={SELECT}>
            <option value="">Any role</option>
            {roles.map((role) => <option key={role} value={role}>{roleLabel(role)}</option>)}
          </select>
          <select aria-label="Age" value={filters.maxAge} onChange={(event) => set({ maxAge: Number(event.target.value) })} className={SELECT}>
            <option value={0}>Any age</option>
            <option value={3}>Last 3 days</option>
            <option value={7}>Last 7 days</option>
            <option value={14}>Last 14 days</option>
          </select>
          <select aria-label="Source" value={filters.source} onChange={(event) => set({ source: event.target.value })} className={`${SELECT} sm:max-w-48`}>
            <option value="">Any source</option>
            {sources.map((source) => <option key={source} value={source}>{sourceLabel(source)}</option>)}
          </select>
          <label className="flex h-11 items-center gap-2 px-1 text-sm font-medium sm:h-10">
            <input type="checkbox" checked={filters.salaryOnly} onChange={(event) => set({ salaryOnly: event.target.checked })}
              className="size-5 accent-foreground" />
            Salary shown
          </label>
          {active ? <Button variant="ghost" className="h-11 max-sm:col-span-2 sm:h-10" onClick={() => onChange(NO_FILTERS)}>Clear filters</Button> : null}
        </div>
      </div>
    </div>
  );
}
