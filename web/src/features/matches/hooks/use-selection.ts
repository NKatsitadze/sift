'use client';

import { useSearchParams } from 'next/navigation';
import { useEffect, useRef, useState } from 'react';

/** Read from the address, because Undo runs long after the screen it was made for. */
const openId = () => new URLSearchParams(window.location.search).get('job');
const isWide = () => window.matchMedia('(min-width: 64rem)').matches;

/**
 * Which job is open, kept in the address (?job=...). Wide screens show it beside the list.
 * On phones it covers the list, so opening one adds a history entry and the phone's Back button returns to the list.
 */
export function useSelection() {
  const [id, setId] = useState(useSearchParams().get('job'));
  const pushed = useRef(false);
  const before = useRef(id);

  useEffect(() => {
    const sync = () => {
      pushed.current = false;
      setId(openId());
    };
    window.addEventListener('popstate', sync);
    return () => window.removeEventListener('popstate', sync);
  }, []);

  useEffect(() => {
    const last = before.current;
    before.current = id;
    if (last === id) return;
    if (id) document.getElementById(`row-${id}`)?.scrollIntoView({ block: 'nearest' });
    if (isWide()) return;
    if (id && !last) document.getElementById('job-title')?.focus({ preventScroll: true });
    if (!id && last) document.getElementById(`row-${last}`)?.focus({ preventScroll: true });
  }, [id]);

  const show = (next: string) => {
    if (openId() === null && !isWide()) {
      window.history.pushState(null, '', `?job=${next}`);
      pushed.current = true;
    } else window.history.replaceState(null, '', `?job=${next}`);
    setId(next);
  };
  const close = () => {
    if (pushed.current) {
      window.history.back();
      return;
    }
    window.history.replaceState(null, '', window.location.pathname);
    setId(null);
  };
  /** Back to "nothing chosen", for when the list becomes a different one. */
  const forget = () => {
    if (id === null) return;
    window.history.replaceState(null, '', window.location.pathname);
    setId(null);
  };
  /** After undo: show the job again, unless the person is looking at the list on a phone. */
  const reveal = (next: string) => {
    if (openId() !== null || isWide()) show(next);
  };
  return { id, show, close, forget, reveal };
}

export type Selection = ReturnType<typeof useSelection>;
