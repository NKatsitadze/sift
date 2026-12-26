import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';

export function SummaryLine({ Icon, children }: { Icon: LucideIcon; children: ReactNode }) {
  return (
    <li className="flex gap-3">
      <Icon aria-hidden className="mt-1 size-4 shrink-0 text-muted-foreground" />
      <div className="min-w-0 break-words">{children}</div>
    </li>
  );
}
