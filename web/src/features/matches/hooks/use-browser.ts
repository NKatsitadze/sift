'use client';

import { useSelection } from './use-selection';
import { useTriage } from './use-triage';

import type { Match } from '../lib/types';

/** The list, the open job and the actions together: acting on a job moves on to the next one. */
export function useBrowser(today: string) {
  const selection = useSelection();
  const triage = useTriage(today, selection.reveal);

  /** `skip` marks jobs that disappear together with this one. */
  const act = (list: Match[], match: Match, run: () => Promise<void>, skip?: (other: Match) => boolean) => {
    const at = list.findIndex((one) => one.id === match.id);
    const stays = (one: Match) => one.id !== match.id && !skip?.(one);
    const next = list.slice(at + 1).find(stays) ?? list.slice(0, Math.max(at, 0)).findLast(stays);
    if (next) selection.show(next.id);
    else selection.close();
    void run();
  };
  return { selection, triage, act };
}

export type Browser = ReturnType<typeof useBrowser>;
