import type { HideReason, Section, Status } from '@/features/matches/lib/types';

/** One invented job. Ages are in days before today, so the demo never looks old. */
export interface DemoJob {
  id: string;
  title: string;
  company: string;
  location: string;
  salary?: string;
  sources: string[];
  age: number;
  /** The source only knows when it was last re-posted. */
  ageUnsure?: boolean;
  closed?: boolean;
  section: Section;
  fit: number;
  notScored?: boolean;
  role: string;
  frontendShare?: number;
  yearsMin?: number;
  reason: string;
  caution?: string;
  /** What the invented person already did with it. */
  done?: { status: Exclude<Status, 'new'>; daysAgo: number; reason?: HideReason; note?: string };
  post: string;
}

/** What the visitor changed about one job. */
export interface Change { status: Status; hiddenReason: HideReason | null; statusAt: string | null; appliedOn: string | null; note: string }
