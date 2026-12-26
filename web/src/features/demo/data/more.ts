import type { DemoJob } from '../lib/types';

/** More jobs that clearly accept someone in Georgia, but fit the profile a little less. */
export const MORE_JOBS: DemoJob[] = [
  {
    id: 'oakfern-payments', title: 'Full Stack Developer, Payments', company: 'Oakfern Pay', location: 'Worldwide', salary: '€4,500 / month',
    sources: ['company:Oakfern Pay'], age: 1, section: 'best', fit: 81, role: 'fullstack', frontendShare: 45, yearsMin: 5,
    reason: 'The stack fits. The work is split evenly between frontend and backend.',
    post: `Oakfern Pay helps small shops accept card payments without a contract.
The work:
- Checkout pages that work on every phone
- Webhooks, refunds and everything that can go wrong with them
- On call one week in eight, with extra pay
You need:
- 5+ years of experience
- TypeScript on both sides
- Respect for money: tests before features
Remote from anywhere. The team is spread from Lisbon to Tbilisi.`,
  },
  {
    id: 'mizzenbay-react', title: 'React Developer', company: 'Mizzenbay', location: 'Remote - Worldwide', sources: ['site:board_a'], age: 4, section: 'best',
    fit: 74,
    role: 'frontend', yearsMin: 2,
    reason: 'React fits well, but the role is more junior than the profile.',
    post: `Mizzenbay tracks containers at sea so that shops know when their goods arrive.
What you will do:
- Build map and table views in React
- Fix small things that annoy our users
- Write tests for what you fix
What we ask:
- 2+ years with React
- Curiosity about ships is a plus
Work from anywhere. We overlap from 10:00 to 14:00 CET.`,
  },
  {
    id: 'parvessa-vue', title: 'Frontend Engineer (Vue)', company: 'Parvessa', location: 'Georgia', salary: '7,500 GEL / month', sources: ['company:Parvessa'],
    age: 7, section: 'best', fit: 68, role: 'frontend', yearsMin: 3,
    reason: 'A good frontend role, but it uses Vue instead of React.',
    post: `Parvessa builds an online pharmacy for the Caucasus region.
Your tasks:
- Keep our Vue shop fast during sales
- Build the new delivery tracking page
- Work with the Georgian and English texts
You have:
- 3+ years of frontend experience, Vue or a similar framework
- Georgian and English
Fully remote inside Georgia. 7,500 GEL a month, before tax.`,
  },
  {
    id: 'ruxendale-node', title: 'Backend-leaning Full Stack Engineer', company: 'Ruxendale', location: 'Worldwide', salary: '$5,500 / month',
    sources: ['telegram:demo_remote'], age: 9, section: 'best', fit: 62, role: 'fullstack', frontendShare: 25, yearsMin: 5,
    reason: 'Node.js fits, but only about a quarter of the work is frontend.',
    post: `Ruxendale sends 40 million emails a day for online shops.
What you will do:
- Mostly Node.js and queues
- Some React for the internal dashboard
- Find out why one email in a million arrives twice
Requirements:
- 5+ years of experience
- Node.js, Postgres and Redis
- Calm during incidents
Fully remote, worldwide.`,
  },
];
