'use client';

import { useSyncExternalStore } from 'react';

import { today as currentDay } from '@/shared/lib/today';

import { parseState, toMatches } from './state';
import { readRaw, searchDay, subscribe } from './store';

/** The jobs and the profile as this visitor left them. Null while the page is still waking up, when there is no browser storage to read. */
export function useDemo() {
  const raw = useSyncExternalStore(subscribe, readRaw, () => null);
  if (raw === null) return null;
  const today = currentDay();
  const state = parseState(raw);
  return { today, profile: state.profile, matches: toMatches(state, searchDay(), window.location.origin) };
}
