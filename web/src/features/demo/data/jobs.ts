import { BEST_JOBS } from './best';
import { CHECK_JOBS } from './check';
import { LOWER_JOBS } from './lower';
import { MORE_JOBS } from './more';
import { TRACKED_JOBS } from './tracked';

import type { DemoJob } from '../lib/types';

/** All companies and jobs in this demo are invented. */
export const DEMO_JOBS: DemoJob[] = [...BEST_JOBS, ...MORE_JOBS, ...CHECK_JOBS, ...LOWER_JOBS, ...TRACKED_JOBS];

/** The text of a post: headings end with a colon and list items start with a dash, like in real posts. */
export const postOf = (id: string) => DEMO_JOBS.find((job) => job.id === id)?.post ?? null;
