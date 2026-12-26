import { Skeleton } from '@/shared/components/skeleton';

/** Lines of a job post that is still loading. */
export function PostSkeleton() {
  return (
    <div className="mt-4 grid gap-3">
      {['w-1/3 h-5', 'w-full', 'w-11/12', 'w-4/5', 'w-2/5 h-5 mt-3', 'w-full', 'w-10/12', 'w-2/3'].map((line) => <Skeleton key={line} className={line} />)}
    </div>
  );
}
