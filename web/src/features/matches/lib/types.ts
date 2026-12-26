export const SECTIONS = ['best', 'check', 'lower'] as const;
export type Section = (typeof SECTIONS)[number];

export const STATUSES = ['new', 'saved', 'applied', 'hidden'] as const;
export type Status = (typeof STATUSES)[number];

export const HIDE_REASONS = ['location', 'office', 'stack', 'level', 'salary', 'old', 'closed', 'small', 'startup', 'company', 'other'] as const;
/** These are about the company, so they also stop its other jobs. */
export const COMPANY_REASONS = ['small', 'startup', 'company'] as const;
export type CompanyReason = (typeof COMPANY_REASONS)[number];
export type HideReason = (typeof HIDE_REASONS)[number];

export interface Match {
  id: string;
  section: Section;
  fit: number;
  scored: boolean;
  role: string;
  frontendShare: number;
  yearsMin: number;
  reason: string;
  caution: string;
  resent: boolean;
  foundAt: string;
  status: Status;
  statusAt: string | null;
  appliedOn: string | null;
  note: string;
  hiddenReason: HideReason | null;
  job: {
    title: string;
    company: string;
    location: string;
    salary: string;
    url: string;
    postedOn: string;
    dateIsOriginal: boolean;
    sources: string[];
    pageState: 'open' | 'closed' | 'blocked' | 'unchecked';
  };
}
