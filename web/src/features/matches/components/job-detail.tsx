import { SearchIcon, TriangleAlertIcon } from 'lucide-react';

import { Button } from '@/shared/components/ui/button';

import { JobDescription } from './job-description';
import { JobSummary } from './job-summary';
import { KeyHint } from './key-hint';
import { SourceLinks } from './source-links';
import { researchUrl } from '../lib/research';
import { companyUrl } from '../lib/view';

import type { Match } from '../lib/types';
import type { ReactNode } from 'react';

interface Props { match: Match; today: string; children?: ReactNode }

/** All text here comes from strangers' job posts, so it is only ever rendered as plain text. */
export function JobDetail({ match, today, children }: Props) {
  const { job } = match;
  const about = companyUrl(job);
  const warnings = match.caution.split('\n').filter(Boolean);
  return (
    <article aria-labelledby="job-title" className="mx-auto grid max-w-2xl grid-cols-[minmax(0,1fr)] gap-6 px-4 py-6 sm:px-8 lg:py-8">
      <div className="min-w-0 break-words">
        <h2 id="job-title" tabIndex={-1} className="text-2xl leading-tight font-extrabold outline-none sm:text-3xl">{job.title}</h2>
        <p className="mt-2">
          <span className="font-semibold">{job.company || 'Company not named'}</span>
          {about ? (
            <a href={about} target="_blank" rel="noopener noreferrer"
              className="ml-3 text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground">
                Company info<span className="sr-only"> (opens in a new tab)</span>
            </a>
          ) : null}
        </p>
        <Button asChild variant="outline" className="mt-3 h-11 bg-card lg:h-9">
          <a href={researchUrl(job)} target="_blank" rel="noopener noreferrer" aria-keyshortcuts="i">
            <SearchIcon aria-hidden />{job.company.trim() ? 'Research company' : 'Research this job'}
            <span className="sr-only"> (opens in a new tab)</span><KeyHint>I</KeyHint>
          </a>
        </Button>
        {job.pageState === 'closed' ? <p className="mt-2 font-semibold text-destructive">This job is closed.</p> : null}
        {match.resent ? <p className="mt-2 text-sm font-semibold text-good">Now open to Georgia. You saw an earlier version for other countries.</p> : null}
      </div>
      <JobSummary match={match} today={today} />
      {warnings.length ? (
        <section className="rounded-xl bg-warn-soft p-4 sm:p-5">
          <h3 className="flex items-center gap-2 font-bold"><TriangleAlertIcon aria-hidden className="size-4 text-warn" />Check before you apply</h3>
          <ul className="mt-2 grid list-disc gap-1 pl-6 text-sm break-words">
            {warnings.map((warning) => <li key={warning}>{warning.charAt(0).toUpperCase() + warning.slice(1)}</li>)}
          </ul>
        </section>
      ) : null}
      {children}
      <section className="border-t pt-6">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4">
          <h3 className="text-lg font-bold">The job post</h3>
          <p className="text-sm text-muted-foreground">Found on <SourceLinks sources={job.sources} /></p>
        </div>
        <JobDescription id={match.id} />
      </section>
    </article>
  );
}
