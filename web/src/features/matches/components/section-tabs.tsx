import { cn } from '@/shared/lib/utils';

import { SECTIONS, type Section } from '../lib/types';
import { SECTION_LABEL, SECTION_SHORT } from '../lib/view';

interface Props { value: Section; counts: Record<Section, number>; onChange: (section: Section) => void }

export function SectionTabs({ value, counts, onChange }: Props) {
  return (
    <div role="group" aria-label="Sections" className="flex max-sm:w-full">
      {SECTIONS.map((section) => (
        <button
          key={section}
          type="button"
          aria-pressed={value === section}
          onClick={() => onChange(section)}
          className={cn(
            'flex h-14 items-center justify-center gap-2 border-b-3 border-transparent px-3 text-sm font-semibold text-muted-foreground hover:text-foreground',
            'focus-visible:-outline-offset-2 max-sm:flex-1',
            value === section && 'border-brand text-foreground',
          )}
        >
          <span className="sm:hidden">{SECTION_SHORT[section]}</span>
          <span className="max-sm:hidden">{SECTION_LABEL[section]}</span>
          <span className={cn(
            'rounded-full bg-muted px-2 py-0.5 text-xs tabular-nums',
            value === section && 'bg-brand text-brand-ink',
          )}>{counts[section]}</span>
        </button>
      ))}
    </div>
  );
}
