import { z } from 'zod';

/** Each one needs a [search.*] part in config.toml. */
export const ROLES = { developer: 'Developer', designer: 'Designer (UI/UX, product)' } as const;
export const LEVELS = { junior: 'Junior', middle: 'Middle', senior: 'Senior', lead: 'Lead' } as const;
export const WORK_MODES = { remote: 'Remote', hybrid: 'Hybrid in my city', office: 'Office in my city' } as const;
export const LANGUAGES = ['English', 'Georgian', 'Russian', 'Ukrainian', 'German', 'French', 'Spanish', 'Turkish'] as const;
export const CURRENCIES = ['EUR', 'USD', 'GEL'] as const;

/** "React, Next.js\nFigma" -> three clean items, without repeats. */
const list = (max: number) => z.string().default('').transform((text) => {
  const items = text.split(/[,\n]/).map((part) => part.trim()).filter(Boolean);
  return [...new Map(items.map((part) => [part.toLowerCase(), part])).values()];
}).pipe(z.array(z.string().max(80, 'One of these is too long')).max(max, `At most ${max}`));

export const profileSchema = z.object({
  role: z.enum(['developer', 'designer'], 'Choose one'),
  level: z.enum(['junior', 'middle', 'senior', 'lead'], 'Choose one'),
  years: z.string('Enter a number').trim().min(1, 'Enter a number').transform(Number)
    .pipe(z.number('Enter a number').int('Whole years only').min(0, 'Enter a number').max(50, 'That seems too many')),
  skills: list(40).refine((items) => items.length > 0, 'Add at least one skill'),
  languages: z.array(z.enum(LANGUAGES)).min(1, 'Choose at least one'),
  work_modes: z.array(z.enum(['remote', 'hybrid', 'office'])).min(1, 'Choose at least one'),
  city: z.string().trim().max(80).default(''),
  min_salary: z.string().trim().default('').transform((text) => text ? Number(text.replace(/[\s,]/g, '')) : null)
    .pipe(z.number('Enter a number').int('Whole numbers only').min(0).max(1_000_000).nullable()),
  salary_currency: z.enum(CURRENCIES).default('EUR'),
  blocked_companies: list(200),
  wishes: z.string().trim().max(600, 'Keep it under 600 characters').default(''),
}).refine(({ work_modes: modes, city }) => city !== '' || modes.every((mode) => mode === 'remote'), {
  path: ['city'], message: 'Which city?',
});

export type Profile = z.output<typeof profileSchema>;
export type ProfileErrors = Partial<Record<keyof Profile, string[]>>;

export function parseProfile(form: FormData) {
  const text = Object.fromEntries([...form].filter((entry): entry is [string, string] => typeof entry[1] === 'string'));
  return profileSchema.safeParse({ ...text, languages: form.getAll('languages'), work_modes: form.getAll('work_modes') });
}
