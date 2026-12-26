import { useState } from 'react';

import { Button } from '@/shared/components/ui/button';

/** For a reason that isn't in the list: a short text, saved with the job so the filter can be improved. */
export function HideOther({ onHide, onCancel }: { onHide: (text: string) => void; onCancel: () => void }) {
  const [text, setText] = useState('');
  return (
    <form className="grid basis-full gap-2 py-2 lg:max-w-md" onSubmit={(event) => {
      event.preventDefault();
      onHide(text.trim());
    }}>
      <label className="grid gap-1 text-sm font-semibold">
        What’s wrong with it?
        <input autoFocus required value={text} maxLength={300} onChange={(event) => setText(event.target.value)}
          onKeyDown={(event) => { if (event.key === 'Escape') onCancel(); }}
          className="h-11 rounded-lg border border-input bg-card px-3 text-base font-normal" />
      </label>
      <div className="flex gap-1">
        <Button type="submit" className="h-11">Hide this job</Button>
        <Button type="button" variant="ghost" className="h-11" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
