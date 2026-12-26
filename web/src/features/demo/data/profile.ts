import type { Profile } from '@/features/profile/lib/schema';

/** An invented person. */
export const DEMO_PROFILE: Profile = {
  role: 'developer', level: 'senior', years: 5, skills: ['TypeScript', 'React', 'Next.js', 'Node.js', 'Python', 'LLM apps'],
  languages: ['English', 'Georgian'], work_modes: ['remote'], city: 'Tbilisi', min_salary: 3000, salary_currency: 'EUR',
  blocked_companies: ['Orlindel'], wishes: 'Product work with more frontend than backend. No agencies.',
};
