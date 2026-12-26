import { z } from 'zod';

import { readState, writeState } from '@/features/demo/lib/store';

import { parseProfile, type ProfileErrors } from './lib/schema';

export interface ProfileResult { ok: boolean; errors?: ProfileErrors }

/** The real app checks the form the same way, but on the server. */
export function saveProfile(form: FormData): Promise<ProfileResult> {
  const parsed = parseProfile(form);
  if (!parsed.success) return Promise.resolve({ ok: false, errors: z.flattenError(parsed.error).fieldErrors });
  writeState({ ...readState(), profile: parsed.data });
  return Promise.resolve({ ok: true });
}
