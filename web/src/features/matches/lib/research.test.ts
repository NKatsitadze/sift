import { expect, it } from 'vitest';

import { researchUrl } from './research';

it('explains itself instead of asking Google about an invented company', () => {
  expect(researchUrl({ company: 'Zephanta' })).toBe('/original?what=research');
  expect(researchUrl({ company: '' })).toBe('/original?what=job');
});
