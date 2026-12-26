'use client';

import { PostSkeleton } from './post-skeleton';
import { useDescription } from '../hooks/use-description';
import { toBlocks } from '../lib/post-text';

/** Text from strangers: always rendered as plain text. */
export function JobDescription({ id }: { id: string }) {
  const post = useDescription(id);
  if (post.state === 'loading') {
    return (
      <div role="status">
        <span className="sr-only">Loading the job post...</span>
        <PostSkeleton />
      </div>
    );
  }
  if (post.state === 'failed') return <p className="mt-2 text-muted-foreground">The text didn’t load. Open the job to read it.</p>;
  if (!post.text) return <p className="mt-2 text-muted-foreground">We don’t have the text of this post. Open the job to read it.</p>;
  return (
    <div className="mt-2 grid grid-cols-[minmax(0,1fr)] gap-3 leading-relaxed break-words">
      {toBlocks(post.text).map((block, index) => {
        const key = `${index}-${block.type}`;
        if (block.type === 'heading') return <h4 key={key} className="mt-3 font-bold">{block.lines[0]}</h4>;
        if (block.type === 'paragraph') return <p key={key}>{block.lines[0]}</p>;
        return (
          <ul key={key} className="grid list-disc gap-1.5 pl-5 marker:text-muted-foreground">
            {block.lines.map((line, at) => <li key={`${at}-${line.slice(0, 20)}`}>{line}</li>)}
          </ul>
        );
      })}
    </div>
  );
}
