import type { DemoJob } from '../lib/types';

/** What the invented person already saved, applied to or hid. */
export const TRACKED_JOBS: DemoJob[] = [
  {
    id: 'indrelle-saved', title: 'Senior Product Engineer', company: 'Indrelle', location: 'Worldwide', salary: '€5,200 / month',
    sources: ['company:Indrelle'], age: 4,
    section: 'best', fit: 91, role: 'fullstack', frontendShare: 70, yearsMin: 4,
    reason: 'Mostly frontend, in a product team with its own users.',
    done: { status: 'saved', daysAgo: 1, note: 'Update the portfolio link before applying.' },
    post: `Indrelle is a calendar for shift workers.
What you will do:
- Own the weekly schedule view in React
- Test ideas with nurses and bus drivers
What we need:
- 4+ years of experience
- React, TypeScript, and an interest in the people behind the tickets
Remote, worldwide.`,
  },
  {
    id: 'zephanta-ai', title: 'AI Engineer, Patient Messages', company: 'Zephanta', location: 'Worldwide', salary: '€5,500 / month',
    sources: ['company:Zephanta'], age: 6,
    section: 'best', fit: 86, role: 'ai_developer', yearsMin: 3,
    reason: 'LLM features with strict quality checks, in TypeScript.',
    done: { status: 'saved', daysAgo: 2 },
    post: `Zephanta makes scheduling software for independent clinics.
You will:
- Draft replies to patient messages with a language model
- Make sure a person approves every one of them
- Build the test set together with nurses
3+ years of experience, TypeScript or Python. Work from anywhere.`,
  },
  {
    id: 'ravelbeam-closed', title: 'Frontend Engineer, Charts', company: 'Ravelbeam', location: 'Worldwide', sources: ['site:board_a'], age: 15, closed: true,
    section: 'best', fit: 83, role: 'frontend', yearsMin: 3,
    reason: 'Charts and React are both on the profile.',
    done: { status: 'saved', daysAgo: 12 },
    post: `Ravelbeam builds energy dashboards for apartment buildings.
You will build charts that stay readable on a phone. React, TypeScript and SVG.
3+ years of experience.`,
  },
  {
    id: 'pinwharf-applied', title: 'Full Stack Engineer (Next.js)', company: 'Pinwharf', location: 'Europe, Georgia', salary: '€4,800 / month',
    sources: ['company:Pinwharf'], age: 10, section: 'best', fit: 92, role: 'fullstack', frontendShare: 60, yearsMin: 4,
    reason: 'The stack, the level and the location all match.',
    done: { status: 'applied', daysAgo: 6, note: 'First call went well. They answer after the holidays.' },
    post: `Pinwharf rents out co-working desks by the hour.
You will:
- Build the booking flow in Next.js
- Work with payments and calendars
You have 4+ years of experience.
We hire in Europe and Georgia.`,
  },
  {
    id: 'mizzenbay-applied', title: 'Senior Frontend Engineer, Maps', company: 'Mizzenbay', location: 'Worldwide', sources: ['site:board_a'], age: 13,
    section: 'best', fit: 85, role: 'frontend', yearsMin: 5,
    reason: 'React and performance work match the profile.',
    done: { status: 'applied', daysAgo: 9 },
    post: `Mizzenbay tracks containers at sea.
You will make a map with 50,000 moving points feel smooth.
React, TypeScript, WebGL is a plus. 5+ years of experience. Work from anywhere.`,
  },
  {
    id: 'heskeline-hidden', title: 'React Native Developer', company: 'Heskeline', location: 'Worldwide', sources: ['company:Heskeline'], age: 5,
    section: 'best', fit: 66,
    role: 'other_engineering', yearsMin: 3,
    reason: 'React experience helps, but this is a mobile role.',
    done: { status: 'hidden', daysAgo: 3, reason: 'stack' },
    post: `Heskeline makes software for language schools.
You will build our mobile app in React Native. 3+ years of experience. Remote, worldwide.`,
  },
  {
    id: 'orlindel-hidden', title: 'Web Developer', company: 'Orlindel', location: 'Worldwide', salary: '$2,000 / month', sources: ['telegram:demo_remote'],
    age: 7,
    section: 'best', fit: 61, role: 'fullstack', frontendShare: 50, yearsMin: 2,
    reason: 'A general web role at an agency.',
    done: { status: 'hidden', daysAgo: 4, reason: 'company' },
    post: `Orlindel is an agency with many short projects.
You will build websites for our clients. 2+ years of experience. Remote.`,
  },
];
