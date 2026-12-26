'use client';

import { useEffect } from 'react';

const TYPING = 'input, textarea, select, [contenteditable], [role="menu"]';

/** Single-key shortcuts. They stay quiet while someone types, uses a menu, or presses a browser shortcut. */
export function useShortcuts(keys: Partial<Record<string, () => void>>) {
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.repeat || event.defaultPrevented) return;
      if (event.target instanceof Element && event.target.closest(TYPING)) return;
      const run = keys[event.key.toLowerCase()];
      if (!run) return;
      event.preventDefault();
      run();
    };
    window.addEventListener('keydown', press);
    return () => window.removeEventListener('keydown', press);
  }, [keys]);
}
