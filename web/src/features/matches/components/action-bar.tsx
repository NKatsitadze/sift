import { ArrowLeftIcon, ExternalLinkIcon } from 'lucide-react';

import { Button } from '@/shared/components/ui/button';
import { cn } from '@/shared/lib/utils';

import { BAR_BUTTON } from './action-button';
import { KeyHint } from './key-hint';
import { Steps, type Position } from './steps';
import { safeUrl } from '../lib/view';

import type { ReactNode } from 'react';

interface Props { url: string; position: Position; onBack: () => void; children: ReactNode }

/** Wide screens: one bar above the job. Phones: Back and the position on top, the actions at the thumb. */
export function ActionBar({ url, position, onBack, children }: Props) {
  const link = safeUrl(url);
  return (
    <>
      <div className="flex shrink-0 items-center justify-between border-b bg-card px-2 py-1 lg:hidden">
        <Button variant="ghost" className="h-11" onClick={onBack}><ArrowLeftIcon aria-hidden />Back to list</Button>
        <Steps {...position} />
      </div>
      <div role="group" aria-label="Actions for this job" className={cn(
        'flex shrink-0 flex-wrap items-center gap-1 bg-card px-2 py-1.5 lg:border-b lg:px-4 lg:py-2',
        'max-lg:order-last max-lg:border-t max-lg:pb-[max(0.375rem,env(safe-area-inset-bottom))]',
      )}>
        {link ? (
          <Button asChild className={cn(BAR_BUTTON, 'max-lg:flex-1')}>
            <a href={link} target="_blank" rel="noopener noreferrer" aria-keyshortcuts="o">
              <ExternalLinkIcon aria-hidden />Open job<span className="sr-only"> (opens in a new tab)</span><KeyHint>O</KeyHint>
            </a>
          </Button>
        ) : null}
        {children}
        <div className="ml-auto max-lg:hidden"><Steps {...position} /></div>
      </div>
    </>
  );
}
