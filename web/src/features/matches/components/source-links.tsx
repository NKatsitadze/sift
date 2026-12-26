import { Fragment } from 'react';

import { sourceLabel, sourceUrl } from '../lib/view';

/** Where the job was found. Job boards are linked, because their rules ask for it. */
export function SourceLinks({ sources }: { sources: string[] }) {
  return sources.map((source, index) => {
    const url = sourceUrl(source);
    return (
      <Fragment key={source}>
        {index ? ', ' : ''}
        {url ? (
          <a href={url} target="_blank" rel="noopener" className="underline underline-offset-4 hover:text-foreground">
            {sourceLabel(source)}<span className="sr-only"> (opens in a new tab)</span>
          </a>
        ) : sourceLabel(source)}
      </Fragment>
    );
  });
}
