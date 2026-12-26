import { expect, it } from 'vitest';

import { parseProfile } from './schema';

function form(over: Record<string, string | string[]> = {}) {
  const data = new FormData();
  const base = { role: 'designer', level: 'senior', years: '5', skills: 'Figma, figma\nPrototyping,', languages: ['English', 'Georgian'], work_modes: ['remote'], min_salary: '2,500' };
  for (const [key, value] of Object.entries({ ...base, ...over })) for (const one of [value].flat()) data.append(key, one);
  return data;
}

it('reads a full form', () => {
  expect(parseProfile(form()).data).toMatchObject({ years: 5, skills: ['figma', 'Prototyping'], languages: ['English', 'Georgian'], min_salary: 2500, city: '', blocked_companies: [] });
});
it('needs a city for hybrid work', () => {
  expect(parseProfile(form({ work_modes: ['remote', 'hybrid'] })).error?.issues[0]?.path).toEqual(['city']);
  expect(parseProfile(form({ work_modes: ['remote', 'hybrid'], city: 'Tbilisi' })).success).toBe(true);
});
it('refuses bad values', () => {
  const wrong: Array<Record<string, string | string[]>> = [{ role: 'admin' }, { years: '-1' }, { years: '' }, { years: 'five' }, { skills: ' , ' }, { languages: [] }, { min_salary: 'lots' }, { wishes: 'x'.repeat(601) }];
  for (const bad of wrong) {
    expect(parseProfile(form(bad)).success, JSON.stringify(bad).slice(0, 40)).toBe(false);
  }
});
