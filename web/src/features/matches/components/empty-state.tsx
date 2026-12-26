import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';

/** Fills the space the list would take and sits in the middle of it. */
export function EmptyState({ Icon, title, children }: { Icon: LucideIcon; title: string; children: ReactNode }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center px-6 py-12 text-center">
      <span className="grid size-16 place-items-center rounded-full bg-brand-soft text-brand"><Icon aria-hidden className="size-7" /></span>
      <h2 className="mt-5 text-xl font-bold">{title}</h2>
      <div className="mt-2 max-w-md text-balance text-muted-foreground">{children}</div>
    </div>
  );
}
