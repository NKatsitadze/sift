import type { DemoJob } from '../lib/types';

/** Good fit, but the post doesn't clearly say whether someone in Georgia can apply. */
export const CHECK_JOBS: DemoJob[] = [
  {
    id: 'eskerlyn-react', title: 'Senior React Engineer', company: 'Eskerlyn', location: 'Remote', salary: '€5,500 / month', sources: ['site:board_b'],
    age: 0, section: 'check', fit: 91, role: 'frontend', yearsMin: 5,
    reason: 'React, TypeScript and product work all match.',
    post: `Eskerlyn is a budgeting app for families, with 300,000 users.
The job:
- Lead the frontend of our new shared budget feature
- React, TypeScript and a lot of attention to detail
- Work with a designer who also writes code
You:
- 5+ years with React
- Have shipped something you are proud of
This is a remote position.`,
  },
  {
    id: 'lumquist-ai', title: 'AI Engineer (Agents)', company: 'Lumquist', location: 'Anywhere in the world', sources: ['site:board_b'], age: 2,
    section: 'check',
    fit: 87, role: 'ai_developer', yearsMin: 3,
    reason: 'Agents, Python and evaluations are close to the profile.',
    caution: 'Only the job board says it’s open worldwide, and it is often wrong. Check the company’s own page',
    post: `Lumquist automates paperwork for freight companies.
You will:
- Build agents that read customs forms and ask when they are unsure
- Write the checks that decide when a person must look
- Work in Python and TypeScript
You have:
- 3+ years of engineering experience
- Built something with tool calling that ran without you watching
Join a remote-first team.`,
  },
  {
    id: 'yondavia-frontend', title: 'Frontend Developer', company: 'Yondavia', location: '', sources: ['telegram:demo_jobs'], age: 3, section: 'check', fit: 78,
    role: 'frontend', yearsMin: 3,
    reason: 'Good match on skills. The post is short, so ask about the team.',
    caution: 'The job page couldn’t be opened, so check its location and that it’s still open',
    post: `Yondavia is looking for a frontend developer.
React, TypeScript, Storybook. 3+ years of experience.
Remote work, flexible hours, English-speaking team.
Send a few words about yourself and a link to something you built.`,
  },
  {
    id: 'heskeline-fullstack', title: 'Full Stack Engineer', company: 'Heskeline', location: 'Remote (UTC-1 to UTC+4)', salary: '$4,800 / month',
    sources: ['company:Heskeline'], age: 5, section: 'check', fit: 80, role: 'fullstack', frontendShare: 55, yearsMin: 4,
    reason: 'The time zones include Georgia, and the stack fits.',
    caution: 'US working hours are mentioned, so ask about the overlap',
    post: `Heskeline makes software for language schools.
What you will do:
- Build the lesson planner in React
- Keep our Node.js services simple
- Join a call with our Boston office twice a week
You need:
- 4+ years of experience
- A time zone between UTC-1 and UTC+4`,
  },
  {
    id: 'garrowmint-unscored', title: 'Software Engineer, Web Platform', company: 'Garrowmint', location: 'Remote', sources: ['site:board_a'], age: 1,
    section: 'check',
    fit: 60, notScored: true, role: 'unknown', reason: '',
    post: `Garrowmint sells garden plants online and ships them alive.
Our web platform team looks after the shop, the warehouse screens and everything between them.
You will:
- Improve the build and test setup for 12 developers
- Move old pages to Next.js
- Help teams find slow queries
Tell us what you would fix first.`,
  },
];
