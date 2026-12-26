import { Skeleton } from '@/shared/components/skeleton';
import { cn } from '@/shared/lib/utils';

import { PostSkeleton } from './post-skeleton';
import { PANES } from '../lib/list-width';

const ROWS = ['w-4/5', 'w-3/5', 'w-11/12', 'w-2/3', 'w-3/4', 'w-1/2', 'w-5/6', 'w-3/5'];

/** The shape of a page with jobs while it loads. With a title it is Saved or Applied, without one it is Matches. */
export function JobsSkeleton({ title }: { title?: string }) {
  return (
    <div className="flex h-[calc(100dvh-8.5rem)] flex-col overflow-hidden sm:h-[calc(100dvh-3.5rem)]">
      <p role="status" className="sr-only">Loading your jobs</p>
      {title ? null : <h1 className="sr-only">Matches</h1>}
      {title ? null : (
        <div className="border-b">
          <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center gap-x-4 px-4 sm:h-14 sm:px-6">
            <div className="flex h-14 items-center gap-6 max-sm:w-full max-sm:justify-around">
              {['one', 'two', 'three'].map((tab) => <Skeleton key={tab} className="h-5 w-22" />)}
            </div>
            <Skeleton className="my-2 h-11 flex-1 rounded-lg sm:ml-auto sm:h-10 sm:max-w-96" />
          </div>
        </div>
      )}
      <div className={cn('mx-auto w-full max-w-screen-2xl min-h-0 flex-1 lg:grid', PANES)}>
        <div className="min-h-0 overflow-hidden lg:border-r">
          <div className="px-4 py-2 sm:px-5">
            {title ? <h1 className="py-1 text-xl font-extrabold">{title}</h1> : (
              <>
                <div className="flex h-11 items-center justify-between sm:h-9"><Skeleton className="w-16" /><Skeleton className="w-28" /></div>
                <Skeleton className="mb-1 h-3 w-4/5" />
              </>
            )}
          </div>
          {title ? null : <div className="px-2 py-1"><Skeleton className="h-11 rounded-lg" /></div>}
          {ROWS.map((width, at) => (
            <div key={`${at}-${width}`} className="grid gap-2.5 px-4 py-3.5 sm:px-5">
              <div className="flex justify-between gap-6"><Skeleton className={width} /><Skeleton className="h-3 w-14 shrink-0" /></div>
              <Skeleton className="h-3.5 w-1/3" />
              <Skeleton className="h-3.5 w-1/2" />
            </div>
          ))}
        </div>
        <div className="min-h-0 overflow-hidden bg-card max-lg:hidden">
          <div className="flex h-13 items-center gap-3 border-b px-4">
            <Skeleton className="h-9 w-28" /><Skeleton className="h-9 w-20" /><Skeleton className="h-9 w-24" />
          </div>
          <div className="mx-auto max-w-2xl px-8 py-8">
            <Skeleton className="h-8 w-4/5" />
            <Skeleton className="mt-4 w-1/4" />
            <Skeleton className="mt-9 h-5 w-32" />
            <Skeleton className="mt-3 w-11/12" />
            <div className="mt-8 grid gap-4"><Skeleton className="w-3/5" /><Skeleton className="w-2/5" /><Skeleton className="w-1/3" /></div>
            <div className="mt-8 border-t pt-6"><PostSkeleton /></div>
          </div>
        </div>
      </div>
    </div>
  );
}
