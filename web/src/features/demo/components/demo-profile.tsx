'use client';

import { ProfileForm } from '@/features/profile/components/profile-form';
import { ProfileSkeleton } from '@/features/profile/components/profile-skeleton';

import { useDemo } from '../lib/use-demo';

export function DemoProfile() {
  const demo = useDemo();
  return demo ? <ProfileForm profile={demo.profile} /> : <ProfileSkeleton />;
}
