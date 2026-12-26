'use client';

import { RotateCcwIcon } from 'lucide-react';

import { Button } from '@/shared/components/ui/button';

import { resetDemo } from '../lib/store';

/** Says on every page that nothing here is real, inside the header so the lists keep their full height. */
export function DemoNote() {
  return (
    <div className="flex min-w-0 items-center gap-1 rounded-lg bg-brand-soft pl-3 text-sm">
      <p className="min-w-0 truncate">
        <strong>Demo</strong>: invented jobs
        <span className="max-lg:hidden">. Your changes stay in this browser.</span>
      </p>
      <Button variant="ghost" className="h-9 px-3 hover:bg-transparent hover:underline" onClick={resetDemo}><RotateCcwIcon aria-hidden />Reset</Button>
    </div>
  );
}
