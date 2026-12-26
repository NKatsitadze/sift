'use client';

import { Button } from '@/shared/components/ui/button';

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="mx-auto max-w-md px-4 py-24 text-center">
      <h1 className="text-2xl font-extrabold">Something went wrong</h1>
      <p className="mt-2 text-muted-foreground">Try again, or press Reset at the top.</p>
      <Button className="mt-6 h-11" onClick={reset}>Try again</Button>
    </main>
  );
}
