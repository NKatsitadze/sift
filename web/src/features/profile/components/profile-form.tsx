'use client';

import { useRouter } from 'next/navigation';
import { useState, useTransition, type FormEvent } from 'react';
import { toast } from 'sonner';

import { Button } from '@/shared/components/ui/button';

import { saveProfile } from '../actions';
import { Choices } from './choices';
import { Field } from './field';
import { HELP } from '../lib/help';
import { CURRENCIES, LANGUAGES, LEVELS, ROLES, WORK_MODES, type Profile, type ProfileErrors } from '../lib/schema';

const INPUT = 'h-11 w-full rounded-lg border border-input bg-card px-3 text-base';
const AREA = 'w-full rounded-lg border border-input bg-card px-3 py-2 text-base';
const languages = Object.fromEntries(LANGUAGES.map((name) => [name, name]));

export function ProfileForm({ profile }: { profile: Profile | null }) {
  const [errors, setErrors] = useState<ProfileErrors>({});
  const [pending, startTransition] = useTransition();
  const router = useRouter();

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();   // a plain form action would clear what was typed when something is wrong
    const form = event.currentTarget;
    const data = new FormData(form);
    startTransition(async () => {
      const result = await saveProfile(data).catch(() => ({ ok: false, errors: undefined }));
      setErrors(result.errors ?? {});
      if (result.ok) {
        toast('Saved in this browser. In the real app, the next daily search re-sorts your list.');
        if (!profile) router.push('/');
      } else if (result.errors) {
        const first = Object.keys(result.errors)[0];
        form.querySelector<HTMLElement>(`[name="${first ?? ''}"]`)?.focus();
      } else {
        toast.error('That didn’t save. Check your connection and try again.');
      }
    });
  };
  const describe = (name: keyof Profile, help = false) => ({
    'id': name, name, 'aria-invalid': errors[name] ? true : undefined,
    'aria-describedby': [help && `${name}-help`, errors[name] && `${name}-error`].filter(Boolean).join(' ') || undefined,
  });

  return (
    <form onSubmit={submit} noValidate className="grid gap-8 rounded-xl border bg-card p-5 sm:p-8">
      <Field group name="role" label="I am a" help={HELP.role} error={errors.role?.[0]}>
        <Choices name="role" type="radio" options={ROLES} selected={profile ? [profile.role] : []} />
      </Field>
      <Field group name="level" label="Level" help={HELP.level} error={errors.level?.[0]}>
        <Choices name="level" type="radio" options={LEVELS} selected={profile ? [profile.level] : []} />
      </Field>
      <Field name="years" label="Years of experience" help={HELP.years} error={errors.years?.[0]}>
        <input {...describe('years', true)} type="number" inputMode="numeric" min={0} max={50} defaultValue={profile?.years} className={`${INPUT} max-w-28`} />
      </Field>
      <Field name="skills" label="Skills and tools" help={HELP.skills} error={errors.skills?.[0]}>
        <textarea {...describe('skills', true)} rows={3} defaultValue={profile?.skills.join(', ')} className={AREA} />
      </Field>
      <Field group name="languages" label="Languages I can work in" help={HELP.languages} error={errors.languages?.[0]}>
        <Choices name="languages" type="checkbox" options={languages} selected={profile?.languages ?? []} />
      </Field>
      <Field group name="work_modes" label="How I want to work" help={HELP.work_modes} error={errors.work_modes?.[0]}>
        <Choices name="work_modes" type="checkbox" options={WORK_MODES} selected={profile?.work_modes ?? ['remote']} />
      </Field>
      <Field name="city" label="My city" help={HELP.city} error={errors.city?.[0]}>
        <input {...describe('city', true)} defaultValue={profile?.city ?? 'Tbilisi'} maxLength={80} className={`${INPUT} max-w-xs`} />
      </Field>
      <Field name="min_salary" label="Lowest monthly salary (optional)" help={HELP.min_salary} error={errors.min_salary?.[0]}>
        <div className="flex max-w-xs gap-2">
          <input {...describe('min_salary', true)} inputMode="numeric" defaultValue={profile?.min_salary ?? ''} className={INPUT} />
          <select name="salary_currency" aria-label="Currency" defaultValue={profile?.salary_currency ?? 'EUR'} className={`${INPUT} w-24`}>
            {CURRENCIES.map((currency) => <option key={currency}>{currency}</option>)}
          </select>
        </div>
      </Field>
      <Field name="blocked_companies" label="Companies to never show" help={HELP.blocked_companies} error={errors.blocked_companies?.[0]}>
        <textarea {...describe('blocked_companies', true)} rows={2} defaultValue={profile?.blocked_companies.join(', ')} className={AREA} />
      </Field>
      <Field name="wishes" label="Anything else that matters" help={HELP.wishes} error={errors.wishes?.[0]}>
        <textarea {...describe('wishes', true)} rows={3} maxLength={600} defaultValue={profile?.wishes} className={AREA} />
      </Field>
      <p className="rounded-lg bg-muted p-4 text-sm">
        In the real app, this profile is sent to Google’s Gemini to score jobs, without a name or contacts.
        <strong> Nothing is sent from this demo.</strong>
      </p>
      <Button type="submit" disabled={pending} className="h-12 justify-self-start px-8 text-base">{pending ? 'Saving...' : 'Save profile'}</Button>
    </form>
  );
}
