import type { DemoJob } from '../lib/types';

/** Kept, not thrown away: each one says why it is lower. */
export const LOWER_JOBS: DemoJob[] = [
  {
    id: 'ulverine-eu', title: 'Senior Full Stack Engineer', company: 'Ulverine', location: 'Austria, Germany, Netherlands, Switzerland',
    salary: '€75,000 / year',
    sources: ['company:Ulverine'], age: 1, section: 'lower', fit: 93, role: 'fullstack', frontendShare: 60, yearsMin: 5,
    reason: 'An excellent match on skills.', caution: 'EU or specific European countries',
    post: `Ulverine plans train crews for regional railways.
What you will do:
- Build planning screens in React
- Work on the Node.js scheduling service
Requirements:
- 5+ years of experience
- You live in Austria, Germany, the Netherlands or Switzerland, and are allowed to work there
Remote inside these four countries.`,
  },
  {
    id: 'pondrelle-staff', title: 'Staff Frontend Engineer', company: 'Pondrelle', location: 'Worldwide', salary: '$110,000 - $130,000 / year',
    sources: ['site:board_a'],
    age: 4, section: 'lower', fit: 82, role: 'frontend', yearsMin: 9,
    reason: 'The right stack, at a higher level than the profile.', caution: '9+ years\nStaff level',
    post: `Pondrelle makes video tools for teachers.
As a staff engineer you will:
- Set the frontend direction for five teams
- Lead the move to a new editor
- Mentor senior engineers
You have 9+ years of experience and have led technical work across teams before. Remote, worldwide.`,
  },
  {
    id: 'korvendale-early', title: 'Founding Engineer (AI)', company: 'Korvendale', location: 'Worldwide', sources: ['telegram:demo_remote'], age: 2,
    section: 'lower',
    fit: 85, role: 'ai_developer', yearsMin: 3,
    reason: 'The AI and frontend mix fits well.', caution: 'Looks like an early-stage startup\nVery small company (about 4 people)',
    post: `We are Korvendale, a pre-seed startup with a team of 4.
You would be our first engineer and report directly to the founder.
You will build everything: the app, the AI, the billing.
3+ years of experience, any time zone. Salary plus equity.`,
  },
  {
    id: 'tullivane-python', title: 'Python Backend Developer', company: 'Tullivane', location: 'Worldwide', salary: '€4,000 / month',
    sources: ['site:board_b'], age: 8,
    section: 'lower', fit: 45, role: 'backend', yearsMin: 4,
    reason: 'Python fits, but there is no frontend work at all.', caution: 'Only a partial fit',
    post: `Tullivane prints books on demand.
You will:
- Maintain our Django order system
- Connect new printing partners
- Speed up the nightly reports
4+ years with Python. No frontend work. Fully remote.`,
  },
  {
    id: 'tamberlo-german', title: 'Frontend Entwickler (React)', company: 'Tamberlo', location: 'Remote', sources: ['site:board_a'], age: 6, section: 'lower',
    fit: 77,
    role: 'frontend', yearsMin: 3,
    reason: 'React fits, but the language does not.', caution: 'Requires German',
    post: `Tamberlo entwickelt Software für Handwerksbetriebe.
Deine Aufgaben:
- Neue Funktionen in React und TypeScript
- Enge Zusammenarbeit mit unserem Support
Dein Profil:
- 3+ Jahre Erfahrung mit React
- Deutsch auf Muttersprachniveau
Remote möglich.`,
  },
  {
    id: 'lobrinth-lowpay', title: 'Next.js Developer', company: 'Lobrinth', location: 'Worldwide', salary: '€1,400 / month', sources: ['telegram:demo_jobs'],
    age: 3,
    section: 'lower', fit: 79, role: 'frontend', yearsMin: 2,
    reason: 'The skills fit, the pay does not.', caution: 'Pays less than your minimum',
    post: `Lobrinth builds small websites for restaurants.
You will turn designs into Next.js pages, about two a week.
2+ years of experience. Work from anywhere.
€1,400 per month.`,
  },
];
