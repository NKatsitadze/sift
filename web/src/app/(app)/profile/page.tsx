import { DemoProfile } from '@/features/demo/components/demo-profile';

export const metadata = { title: 'Profile' };

export default function ProfilePage() {
  return (
    <div className="mx-auto max-w-2xl px-4 py-8 sm:px-6">
      <h1 className="text-2xl font-extrabold sm:text-3xl">Your profile</h1>
      <p className="mt-2 mb-8 max-w-prose text-muted-foreground">
        In the real app, jobs are chosen from this. After a change, the next daily search looks again at the last 3 weeks and re-sorts your Matches.
        Here you can edit and save the profile of an invented developer in Georgia, but the demo’s jobs stay the same.
      </p>
      <DemoProfile />
    </div>
  );
}
