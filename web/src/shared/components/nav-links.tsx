'use client';

import { BookmarkIcon, ListIcon, SendIcon, UserIcon } from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

import { cn } from '@/shared/lib/utils';

const LINKS = [
  { href: '/', label: 'Matches', Icon: ListIcon },
  { href: '/saved', label: 'Saved', Icon: BookmarkIcon },
  { href: '/applied', label: 'Applied', Icon: SendIcon },
  { href: '/profile', label: 'Profile', Icon: UserIcon },
] as const;

/** A row in the header on wide screens, a bar at the thumb on phones. */
export function NavLinks({ counts }: { counts: Partial<Record<string, number>> }) {
  const path = usePathname();
  return (
    <nav
      aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-20 flex border-t bg-card pb-[env(safe-area-inset-bottom)] sm:static sm:gap-1 sm:border-0 sm:bg-transparent sm:pb-0"
    >
      {LINKS.map(({ href, label, Icon }) => (
        <Link
          key={href}
          href={href}
          aria-current={path === href ? 'page' : undefined}
          className={cn(
            'flex flex-1 flex-col items-center gap-1 py-2.5 text-xs font-semibold text-muted-foreground hover:text-foreground',
            'sm:flex-none sm:flex-row sm:gap-2 sm:rounded-lg sm:px-3 sm:py-2 sm:text-sm',
            path === href && 'text-foreground sm:bg-muted',
          )}
        >
          <Icon aria-hidden className="size-5 sm:size-4" strokeWidth={path === href ? 2.6 : 2} />
          <span className="tabular-nums">{counts[href] ? `${label} ${counts[href]}` : label}</span>
        </Link>
      ))}
    </nav>
  );
}
