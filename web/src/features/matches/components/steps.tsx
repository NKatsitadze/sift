import { ChevronDownIcon, ChevronUpIcon } from 'lucide-react';

import { Button } from '@/shared/components/ui/button';

export interface Position { at: number; total: number; previous?: () => void; next?: () => void }

export function Steps({ at, total, previous, next }: Position) {
  return (
    <div className="flex items-center text-sm text-muted-foreground">
      <span className="px-2 tabular-nums">{at + 1} of {total}</span>
      <Button variant="ghost" aria-label="Previous job" aria-keyshortcuts="k" title="Previous (K)" disabled={!previous}
        className="size-11 lg:size-9" onClick={previous}><ChevronUpIcon aria-hidden /></Button>
      <Button variant="ghost" aria-label="Next job" aria-keyshortcuts="j" title="Next (J)" disabled={!next}
        className="size-11 lg:size-9" onClick={next}><ChevronDownIcon aria-hidden /></Button>
    </div>
  );
}
