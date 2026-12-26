import { describe, expect, it } from 'vitest';

import { clampWidth, parseWidth } from './list-width';

describe('the width of the list', () => {
  it('leaves room for the list and for the open job', () => {
    expect(clampWidth(500.4, 1400)).toBe(500);
    expect(clampWidth(50, 1400)).toBe(288);
    expect(clampWidth(5000, 1400)).toBe(952);
  });

  it('ignores a cookie that is not a sensible width', () => {
    expect(parseWidth('520')).toBe(520);
    for (const bad of [undefined, '', '12', '100', '99999', '520px', '1e3', '-500', '5;x:1']) expect(parseWidth(bad)).toBeUndefined();
  });
});
