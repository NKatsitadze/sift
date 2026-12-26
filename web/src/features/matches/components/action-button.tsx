import { Button } from '@/shared/components/ui/button';
import { cn } from '@/shared/lib/utils';

import { KeyHint } from './key-hint';

import type { LucideIcon } from 'lucide-react';
import type { ComponentProps } from 'react';

export const BAR_BUTTON = 'h-13 flex-col gap-1 px-2 text-xs has-[>svg]:px-2 lg:h-9 lg:flex-row lg:gap-2 lg:px-3 lg:text-sm lg:has-[>svg]:px-3';

interface Props extends ComponentProps<typeof Button> { Icon: LucideIcon; label: string; hint: string }

/** An action in the job's toolbar: icon above the label on phones, beside it on wide screens. */
export function ActionButton({ Icon, label, hint, className, onClick, ...props }: Props) {
  return (
    <Button variant="ghost" aria-keyshortcuts={hint.toLowerCase()} className={cn(BAR_BUTTON, 'max-lg:flex-1', className)} {...props}
      onClick={(event) => { if (event.detail < 2) onClick?.(event); }}   /* the second half of a double click would hit the next job */
    >
      <Icon aria-hidden />{label}<KeyHint>{hint}</KeyHint>
    </Button>
  );
}
