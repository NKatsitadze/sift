import { postOf } from '@/features/demo/data/jobs';

type Loaded = { state: 'ready'; text: string } | { state: 'failed' } | { state: 'loading' };

/** The real app loads a post's text when its job is opened. The demo already has all of them. */
export function useDescription(id: string): Loaded {
  const text = postOf(id);
  return text === null ? { state: 'failed' } : { state: 'ready', text };
}
