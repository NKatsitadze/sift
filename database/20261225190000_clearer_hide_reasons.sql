-- More exact reasons for "Not for me", so the filter can learn from them.
alter table public.matches drop constraint matches_hidden_reason_check;
alter table public.matches add constraint matches_hidden_reason_check
  check (hidden_reason in ('location', 'office', 'stack', 'level', 'salary', 'company', 'small', 'closed', 'other'));
