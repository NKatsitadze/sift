import type { Match } from './types';

export type Level = 'top' | 'strong' | 'good' | 'partial' | 'unscored';
export const LEVEL_LABEL: Record<Level, string> = {
  top: 'Top match', strong: 'Strong match', good: 'Good match', partial: 'Partial match', unscored: 'Not scored',
};

/** The AI's 0-100 comparison with the profile, in words. Jobs it couldn't score carry a placeholder number, which means nothing. */
export function matchLevel({ scored, fit }: Pick<Match, 'scored' | 'fit'>): Level {
  if (!scored) return 'unscored';
  if (fit >= 90) return 'top';
  if (fit >= 80) return 'strong';
  return fit >= 60 ? 'good' : 'partial';
}

export interface LevelGroup { level: Level; matches: Match[] }

/** Splits a list already sorted by fit. Order inside and between groups stays as it is. */
export function groupByLevel(sorted: Match[]): LevelGroup[] {
  const groups = new Map<Level, Match[]>();
  sorted.forEach((match) => {
    const level = matchLevel(match);
    groups.set(level, [...groups.get(level) ?? [], match]);
  });
  return [...groups].map(([level, matches]) => ({ level, matches }));
}
