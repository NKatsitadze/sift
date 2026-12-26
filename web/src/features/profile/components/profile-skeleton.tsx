import { Skeleton } from '@/shared/components/skeleton';

/** The profile form while it loads. */
export function ProfileSkeleton() {
  return (
    <div className="mt-8 grid gap-9 rounded-xl border bg-card p-5 sm:p-8">
      <p role="status" className="sr-only">Loading your profile</p>
      {['w-16', 'w-14', 'w-40', 'w-32', 'w-48'].map((label, at) => (
        <div key={label} className="grid gap-4">
          <Skeleton className={label} />
          {at < 2 ? (
            <div className="flex flex-wrap gap-2">
              <Skeleton className="h-11 w-28 rounded-lg" /><Skeleton className="h-11 w-32 rounded-lg" /><Skeleton className="h-11 w-24 rounded-lg" />
            </div>
          ) : <Skeleton className={at === 3 ? 'h-24 rounded-lg' : 'h-11 rounded-lg'} />}
        </div>
      ))}
    </div>
  );
}
