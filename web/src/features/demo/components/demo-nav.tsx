'use client';

import { NavLinks } from '@/shared/components/nav-links';

import { useDemo } from '../lib/use-demo';

export function DemoNav() {
  const matches = useDemo()?.matches ?? [];
  const count = (status: string) => matches.filter((match) => match.status === status).length;
  return <NavLinks counts={{ '/saved': count('saved'), '/applied': count('applied') }} />;
}
