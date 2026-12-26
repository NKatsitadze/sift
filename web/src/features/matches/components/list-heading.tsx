import { SECTION_HELP, type Sort } from '../lib/view';

import type { Section } from '../lib/types';

interface Props { section: Section; shown: number; total: number; filtered: boolean; sort: Sort; updated: string; onSort: (sort: Sort) => void }

export function ListHeading({ section, shown, total, filtered, sort, updated, onSort }: Props) {
  const jobs = `${total} ${total === 1 ? 'job' : 'jobs'}`;
  return (
    <>
      <div className="flex items-center justify-between gap-3">
        <p role="status" className="text-sm font-semibold tabular-nums">{filtered ? `${shown} of ${jobs}` : jobs}</p>
        <select aria-label="Sort" value={sort} onChange={(event) => onSort(event.target.value === 'newest' ? 'newest' : 'fit')}
          className="h-11 rounded-lg bg-background pr-9 pl-2 text-base sm:h-9 sm:text-sm">
          <option value="fit">Best fit first</option>
          <option value="newest">Newest first</option>
        </select>
      </div>
      <p className="pb-1 text-xs text-muted-foreground">{SECTION_HELP[section]} {updated}</p>
    </>
  );
}
