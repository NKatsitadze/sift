import type { ReactNode } from 'react';

interface Props { name: string; label: string; help?: string; error?: string; children: ReactNode; group?: boolean }

/** A label, its control, help text and error, tied together for screen readers by id. */
export function Field({ name, label, help, error, children, group }: Props) {
  const notes = (
    <>
      {help ? <p id={`${name}-help`} className="text-sm text-muted-foreground">{help}</p> : null}
      {error ? <p id={`${name}-error`} role="alert" className="text-sm font-semibold text-destructive">{error}</p> : null}
    </>
  );
  if (group) {
    return (
      <fieldset aria-describedby={[help && `${name}-help`, error && `${name}-error`].filter(Boolean).join(' ') || undefined} className="grid gap-2">
        <legend className="mb-2 font-bold">{label}</legend>
        {children}
        {notes}
      </fieldset>
    );
  }
  return (
    <div className="grid gap-2">
      <label htmlFor={name} className="font-bold">{label}</label>
      {children}
      {notes}
    </div>
  );
}
