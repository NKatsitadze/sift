import { cn } from '@/shared/lib/utils';

interface Props { name: string; type: 'radio' | 'checkbox'; options: Record<string, string>; selected: readonly string[] }

export function Choices({ name, type, options, selected }: Props) {
  return (
    <div className="flex flex-wrap gap-2">
      {Object.entries(options).map(([value, label]) => (
        <label
          key={value}
          className={cn(
            'flex min-h-11 items-center gap-2 rounded-lg border border-input px-3 text-sm font-medium',
            'has-checked:border-foreground has-checked:bg-muted has-checked:font-semibold',
            'has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring',
          )}
        >
          <input type={type} name={name} value={value} defaultChecked={selected.includes(value)} className="size-4 accent-foreground outline-none" />
          {label}
        </label>
      ))}
    </div>
  );
}
