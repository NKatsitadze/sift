import { today } from '@/shared/lib/today';

import { lastRun, parseState, type DemoState } from './state';

const KEY = 'sift-demo:v1';
const listeners = new Set<() => void>();
let memory: string | null = null;   // takes over when the browser doesn't allow storage; lasts until the page is closed

/** The state as text, which stays the same value until something changes. */
export function readRaw() {
  if (memory !== null) return memory;
  try {
    return localStorage.getItem(KEY) ?? '';
  } catch {
    return '';
  }
}

/** The day of the latest daily search. Ages count from it, so a job is never newer than the search that found it. */
export const searchDay = () => lastRun(today()).slice(0, 10);

export const readState = () => parseState(readRaw());

export function writeState(state: DemoState) {
  const raw = JSON.stringify(state);
  try {
    localStorage.setItem(KEY, raw);
  } catch {
    memory = raw;
  }
  listeners.forEach((listener) => listener());
}

/** Also hears changes made in another tab. */
export function subscribe(listener: () => void) {
  listeners.add(listener);
  window.addEventListener('storage', listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', listener);
  };
}

/** Back to how the demo looked at first. The page loads again, so nothing keeps an old copy. */
export function resetDemo() {
  try {
    ['sift-demo:v1', 'sift:groups'].forEach((key) => localStorage.removeItem(key));
  } catch {
    // nothing was stored
  }
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- a real reload is the point here
  window.location.assign('/');
}
