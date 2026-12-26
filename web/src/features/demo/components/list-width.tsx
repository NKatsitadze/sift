'use client';

import { useLayoutEffect } from 'react';

import { parseWidth, showWidth, WIDTH_COOKIE } from '@/features/matches/lib/list-width';

/** The real app reads the chosen list width on the server. These pages are ready-made files, so the browser reads it before the first list appears. */
export function ListWidth() {
  useLayoutEffect(() => {
    const cookie = document.cookie.split('; ').find((one) => one.startsWith(`${WIDTH_COOKIE}=`));
    showWidth(parseWidth(cookie?.split('=')[1]));
  }, []);
  return null;
}
