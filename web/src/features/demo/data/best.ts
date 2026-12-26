import type { DemoJob } from '../lib/types';

/** Good fit, and the post itself shows that someone in Georgia can apply. */
export const BEST_JOBS: DemoJob[] = [
  {
    id: 'zephanta-fullstack', title: 'Senior Full Stack Engineer (React, Node.js)', company: 'Zephanta', location: 'Worldwide',
    salary: '€5,000 - €6,500 / month', sources: ['company:Zephanta', 'site:board_a'], age: 0, section: 'best', fit: 95, role: 'fullstack',
    frontendShare: 65, yearsMin: 4,
    reason: 'Strong match on React, TypeScript and Node.js, with more frontend than backend and direct product work.',
    post: `Zephanta makes scheduling software for independent clinics. Around 60 people work here, from 19 countries. Nobody has to move.
What you will do:
- Build new parts of the booking calendar in React and TypeScript
- Own features from the first sketch to the numbers after release
- Extend our Node.js API and keep it boring and reliable
- Review code and help two mid-level engineers grow
What we look for:
- 4+ years of building web products
- Strong React and TypeScript, solid Node.js and SQL
- Clear written English, because most decisions happen in text
What you get:
- Work from anywhere in the world, with four shared hours a day (12:00-16:00 CET)
- €5,000 - €6,500 per month as a contractor or employee
- 30 paid days off`,
  },
  {
    id: 'tinderfold-ai', title: 'AI Product Engineer', company: 'Tinderfold', location: 'Remote (EMEA time zones)', salary: '$70,000 - $95,000 / year',
    sources: ['company:Tinderfold'], age: 1, section: 'best', fit: 92, role: 'ai_developer', yearsMin: 3,
    reason: 'Building LLM features in TypeScript and Python for a real product fits both the skills and the wish for product work.',
    post: `Tinderfold helps support teams answer customers with the right document in front of them. We are 45 people and profitable.
The role:
- Turn a language model prototype into features that customers rely on
- Write evaluations first, then prompts
- Build the interface around the model in Next.js
- Keep an eye on cost and speed
You have:
- 3+ years as a software engineer, TypeScript or Python
- Shipped at least one LLM feature to real users
- Opinions about how to measure whether an answer is good
Where:
- Remote, anywhere within three hours of Central European Time, including Georgia, Armenia and Turkey`,
  },
  {
    id: 'ravelbeam-frontend', title: 'Senior Frontend Engineer', company: 'Ravelbeam', location: 'Armenia, Georgia, Poland, Serbia, Turkey, Ukraine',
    salary: '€4,200 - €5,400 / month', sources: ['site:board_a', 'telegram:demo_jobs'], age: 2, section: 'best', fit: 90, role: 'frontend', yearsMin: 4,
    reason: 'React and Next.js are the core of the role, and Georgia is on the list of countries.',
    post: `Ravelbeam builds energy dashboards for apartment buildings.
What you will work on:
- A design system used by three product teams
- Charts that stay fast with a year of data
- Accessibility, tested with real users twice a year
Requirements:
- 4+ years with React and TypeScript
- Experience with Next.js and server rendering
- You care how things feel on a cheap phone
We hire in Armenia, Georgia, Poland, Serbia, Turkey and Ukraine through a local partner, with a normal employment contract.`,
  },
  {
    id: 'mirravane-product', title: 'Product Engineer', company: 'Mirravane', location: 'Anywhere in the world', sources: ['company:Mirravane'], age: 3,
    section: 'best', fit: 88, role: 'fullstack', frontendShare: 60, yearsMin: 3,
    reason: 'A small product team, mostly frontend, using the same tools as the profile.',
    post: `Mirravane is a tool for museums to plan exhibitions. 28 people, funded by customers.
Your work:
- Talk to a museum on Monday, ship something for them by Thursday
- React and TypeScript in front, Node.js and Postgres behind
- Decide with the designer what not to build
Good to have:
- 3+ years of experience
- An eye for typography
- Patience with very old printers
You can work from anywhere. We meet in person once a year, and joining is optional.`,
  },
  {
    id: 'juniloft-llm', title: 'LLM Engineer, Search', company: 'Juniloft', location: 'Worldwide', salary: '$6,000 / month', sources: ['telegram:demo_jobs'],
    age: 5, ageUnsure: true, section: 'best', fit: 84, role: 'ai_developer', yearsMin: 4,
    reason: 'Python and LLM experience fit well. Less frontend than the profile prefers.',
    post: `Juniloft makes a search engine for recipes and cooking videos, used by 2 million people a month.
What you will do:
- Improve how we find and rank recipes, with embeddings and plain old keywords
- Build test sets with our food editors
- Bring the cost per search down
What we expect:
- 4+ years of engineering, at least one with language models or search
- Python, and enough TypeScript to connect it to the app
- You measure before you optimise
Fully remote, no location limits. $6,000 a month, paid as a contractor.`,
  },
  {
    id: 'pebblorin-next', title: 'Frontend Developer (Next.js)', company: 'Pebblorin', location: 'Europe, Georgia, Armenia', salary: '€3,800 / month',
    sources: ['site:board_b'], age: 6, section: 'best', fit: 82, role: 'frontend', yearsMin: 3,
    reason: 'Direct match on Next.js and TypeScript, and the pay is above the minimum.',
    post: `Pebblorin runs booking websites for 400 small hotels.
You will:
- Rebuild our hotel pages in Next.js, one template at a time
- Get every page under one second on a phone
- Work closely with one designer and two backend developers
You bring:
- 3+ years of frontend work
- Next.js, TypeScript and Tailwind CSS
- Good spoken English
We hire across Europe, and in Georgia and Armenia. €3,800 per month after a three-month trial.`,
  },
];
