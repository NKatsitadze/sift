import { cn } from '@/shared/lib/utils';

/** A gray bar with a light passing over it, in the place of text that is still loading. */
export function Skeleton({ className }: { className?: string }) {
  return <span aria-hidden className={cn('skeleton block h-4 rounded-md', className)} />;
}
