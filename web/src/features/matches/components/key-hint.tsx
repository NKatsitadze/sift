export function KeyHint({ children }: { children: string }) {
  return <kbd aria-hidden className="rounded border border-current px-1 font-sans text-[0.625rem] leading-4 opacity-70 max-lg:hidden">{children}</kbd>;
}
