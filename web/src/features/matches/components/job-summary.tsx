import { BanknoteIcon, BriefcaseIcon, ClockIcon, MapPinIcon } from 'lucide-react';

import { SummaryLine } from './summary-line';
import { locationLine } from '../lib/location';
import { LEVEL_LABEL, matchLevel } from '../lib/match-level';
import { ageLabel, roleLabel } from '../lib/view';

import type { Match } from '../lib/types';

/** What decides whether to read on: how well it matches, then where, pay, role and age. Only what the post says gets a line. */
export function JobSummary({ match, today }: { match: Match; today: string }) {
  const { job } = match;
  const place = locationLine(job.location);
  const known = match.role && match.role !== 'unknown' ? roleLabel(match.role) : '';
  const work = [
    match.role === 'fullstack' && match.frontendShare >= 0 ? `Full stack, about ${match.frontendShare}% frontend` : known,
    match.yearsMin > 0 && `${match.yearsMin}+ years of experience`,
  ].filter(Boolean).join(' · ');
  const missing = [!job.salary && 'pay', match.yearsMin <= 0 && 'years of experience'].filter(Boolean).join(', ');
  const level = matchLevel(match);
  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-6">
      <section>
        <h3 className="text-lg font-bold">{LEVEL_LABEL[level]}</h3>
        {match.reason ? <p className="mt-1">{match.reason}</p> : null}
        <p className="mt-1 text-sm text-muted-foreground">
          {level === 'unscored' ? 'The AI couldn’t compare this job with your profile.' : 'Compared with your profile. Location isn’t counted.'}
        </p>
      </section>
      <ul aria-label="Key facts" className="grid grid-cols-[minmax(0,1fr)] gap-2.5">
        <SummaryLine Icon={MapPinIcon}>
          {place.text}
          {place.all ? (
            <details className="text-sm">
              <summary className="cursor-pointer list-none py-1 text-muted-foreground underline underline-offset-4 hover:text-foreground">Show all</summary>
              <p className="max-h-60 overflow-y-auto text-muted-foreground" tabIndex={0} role="group" aria-label="Full location">{place.all}</p>
            </details>
          ) : null}
        </SummaryLine>
        {job.salary ? <SummaryLine Icon={BanknoteIcon}>{job.salary}</SummaryLine> : null}
        {work ? <SummaryLine Icon={BriefcaseIcon}>{work}</SummaryLine> : null}
        <SummaryLine Icon={ClockIcon}>Posted {ageLabel(job.postedOn, today).toLowerCase()}{job.dateIsOriginal ? '' : ', may be older'}</SummaryLine>
      </ul>
      {missing ? <p className="-mt-3 text-sm text-muted-foreground">Not found in the post: {missing}</p> : null}
    </div>
  );
}
