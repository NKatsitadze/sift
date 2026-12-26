import { expect, it } from 'vitest';

import { matchLevel } from './match-level';

it('puts the score into words', () => {
  const words = [100, 90, 89, 80, 79, 60, 59, 0].map((fit) => matchLevel({ scored: true, fit }));
  expect(words).toEqual(['top', 'top', 'strong', 'strong', 'good', 'good', 'partial', 'partial']);
  expect(matchLevel({ scored: false, fit: 95 })).toBe('unscored');
});
