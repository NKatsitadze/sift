import type { Match } from './types';

/** The real app asks Google AI Mode about the company. Here every company is invented, so the page explains itself instead. */
export const researchUrl = ({ company }: Pick<Match['job'], 'company'>) => `/original?what=${company.trim() ? 'research' : 'job'}`;
