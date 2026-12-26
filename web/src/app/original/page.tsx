import Link from 'next/link';

import { Button } from '@/shared/components/ui/button';

const TEXT = {
  job: ['This job is invented', 'In the real app, this opens the job on the company’s own page, so you always apply at the source.'],
  company: ['This company is invented', 'In the real app, this opens a page about the company, to check how big it is before you apply.'],
  research: ['This company is invented',
    'In the real app, this opens Google’s AI search and asks: is the company legit, does it hire in your country, and what could it pay?'],
  board: ['This job board is invented', 'In the real app, this opens the job board where the post was found. Several boards ask for that link.'],
} as const;

export const metadata = { title: 'Not a real page' };

export default async function OriginalPage({ searchParams }: PageProps<'/original'>) {
  const { what } = await searchParams;
  const [title, text] = TEXT[what === 'company' || what === 'board' || what === 'research' ? what : 'job'];
  return (
    <main className="grid min-h-dvh place-items-center p-6 text-center">
      <div className="max-w-md">
        <h1 className="text-2xl font-extrabold">{title}</h1>
        <p className="mt-3 text-balance text-muted-foreground">{text}</p>
        <Button asChild className="mt-6 h-11 px-5"><Link href="/">Back to the demo</Link></Button>
      </div>
    </main>
  );
}
