import { describe, expect, it } from 'vitest';

import { briefLocation, locationLine } from './location';

describe('locationLine', () => {
  it.each([
    ['Georgia', 'Open to Georgia'],
    ['Bulgaria, Georgia', 'Open to Georgia, Bulgaria'],
    ['GE, PL, RS, UA', 'Open to Georgia, PL, RS, UA'],
    ['Albania, Austria, Belgium, France, Georgia, Spain, Poland', 'Open to Georgia and 6 other places'],
    ['WORLDWIDE', 'Open worldwide'],
    ['Anywhere in the world', 'Open worldwide'],
    ['Work anywhere', 'Open worldwide'],
    ['', 'The post doesn’t say which countries'],
    ['Remote.', 'The post doesn’t say which countries'],
    ['Ireland, Portugal, United Kingdom', 'Open to Ireland, Portugal, United Kingdom. Georgia isn’t named.'],
    ['Chad, Chile, France, Italy, Peru, South Georgia and the South Sandwich Islands', 'Open to 6 places. Georgia isn’t named.'],
    ['Georgia (US)', 'The post says: “Georgia (US)”'],
    ['Atlanta, Georgia, US', 'The post says: “Atlanta, Georgia, US”'],
    ['CET ±2 hours', 'The post says: “CET ±2 hours”'],
    ['Удалённо, Сербия. Контракт, полная занятость', 'The post says: “Удалённо, Сербия. Контракт, полная занятость”'],
    ['Poland.', 'The post says: “Poland”'],
  ])('%s', (location, text) => expect(locationLine(location).text).toBe(text));

  it('offers the full list or text when it was shortened', () => {
    expect(locationLine('A, B, C, D, E, Georgia').all).toBe('A, B, C, D, E, Georgia');
    expect(locationLine('Georgia').all).toBeUndefined();
    const long = `Удалённо ${'из любой страны '.repeat(20)}`.trim();
    expect(locationLine(long).text.length).toBeLessThan(140);
    expect(locationLine(long).all).toBe(long);
  });
});

it('fits a location on one line, home country first', () => {
  expect(briefLocation('Albania, Austria, Georgia, Spain')).toBe('Georgia + 3 more');
  expect(briefLocation('Chad, Chile, South Georgia and the South Sandwich Islands')).toBe('Chad + 2 more');
  expect(briefLocation('Bulgaria, Georgia')).toBe('Bulgaria, Georgia');
  expect(briefLocation('')).toBe('Location not stated');
});
