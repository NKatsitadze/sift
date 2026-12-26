'use client';

import { useSyncExternalStore } from 'react';

import type { Level } from '../lib/match-level';

export type GroupId = Level | 'hidden';

const KEY = 'sift:groups';
const listeners = new Set<() => void>();
let memory = '{}';   // used when the browser doesn't allow storage

const read = () => {
  try {
    return localStorage.getItem(KEY) ?? memory;
  } catch {
    return memory;
  }
};
const parse = (raw: string): Partial<Record<GroupId, boolean>> => {
  try {
    const value: unknown = JSON.parse(raw);
    return typeof value === 'object' && value !== null ? value : {};
  } catch {
    return {};
  }
};
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  window.addEventListener('storage', listener);
  return () => {
    listeners.delete(listener);
    window.removeEventListener('storage', listener);
  };
};

/** Which groups are open, remembered on this device. Matches start open so none are missed; hidden jobs start closed. */
export function useOpenGroups() {
  const saved = parse(useSyncExternalStore(subscribe, read, () => '{}'));
  const isOpen = (id: GroupId) => saved[id] ?? id !== 'hidden';
  const toggle = (id: GroupId) => {
    memory = JSON.stringify({ ...saved, [id]: !isOpen(id) });
    try {
      localStorage.setItem(KEY, memory);
    } catch {
      // the choice then lasts until the page is closed
    }
    listeners.forEach((listener) => listener());
  };
  return { isOpen, toggle };
}

export type OpenGroups = ReturnType<typeof useOpenGroups>;
