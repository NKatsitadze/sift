/** What each answer does to the daily search. Keep in step with job_radar/profile.py. */
export const HELP = {
  role: 'Decides where we search. Developer means full stack, frontend and AI apps. Designer means UI/UX, product and web design, not graphic or motion.',
  level: 'Senior also fits middle jobs, and middle also fits senior ones. Levels too far from yours go to Lower priority.',
  years: 'Jobs asking for more than this plus 2 years go to Lower priority.',
  skills: 'Used to score each job. Separate them with commas, for example: Figma, prototyping.',
  languages: 'Jobs that require another language, or have a Russian title when you don’t speak it, go to Lower priority.',
  work_modes: 'Office and hybrid jobs appear only if you choose them here and the post names your city.',
  city: 'Used only for hybrid and office jobs.',
  min_salary: 'Jobs that clearly pay less go to Lower priority. Jobs that don’t state a salary aren’t affected.',
  blocked_companies: 'Separate them with commas.',
  wishes: 'Used to score each job. For example: I like product work, I don’t want agencies.',
} as const;
