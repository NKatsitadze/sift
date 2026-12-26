import { DemoNav } from '@/features/demo/components/demo-nav';
import { DemoNote } from '@/features/demo/components/demo-note';
import { ListWidth } from '@/features/demo/components/list-width';
import { APP_NAME } from '@/shared/constants/app';

import type { ReactNode } from 'react';

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-40 focus:m-2 focus:rounded-lg focus:bg-background focus:p-3">
        Skip to content
      </a>
      <header className="z-30 border-b bg-background sm:sticky sm:top-0">
        <div className="mx-auto flex h-[calc(3.5rem-1px)] max-w-screen-2xl items-center justify-between gap-3 px-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3 sm:gap-4">
            <span className="flex items-center gap-2 text-lg font-extrabold tracking-tight">
              <span aria-hidden className="size-3 rounded-full bg-brand" />
              {APP_NAME}
            </span>
            <DemoNote />
          </div>
          <DemoNav />
        </div>
      </header>
      <main id="content" className="max-sm:pb-20" suppressHydrationWarning><ListWidth />{children}</main>
    </>
  );
}
