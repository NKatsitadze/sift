-- Private job list for a few invited people.
-- The browser only ever uses the signed-in user's rights; everything written by the daily run uses the secret key.

create schema if not exists private;
grant usage on schema private to authenticated, service_role;

-- ---------- who may use it ----------

create table public.allowed_emails (
  email text primary key check (email = lower(trim(email)) and email like '%_@_%'),
  added_at timestamptz not null default now()
);

-- True only for a signed-in person whose confirmed email is still on the list.
create function private.is_allowed() returns boolean
language sql stable security definer set search_path = '' as $$
  select exists (
    select 1 from auth.users u join public.allowed_emails a on a.email = lower(u.email)
    where u.id = (select auth.uid()) and u.email_confirmed_at is not null
  );
$$;
revoke all on function private.is_allowed() from public, anon;
grant execute on function private.is_allowed() to authenticated, service_role;

create function public.am_i_allowed() returns boolean
language sql stable security invoker set search_path = '' as $$ select private.is_allowed(); $$;
revoke all on function public.am_i_allowed() from public, anon;
grant execute on function public.am_i_allowed() to authenticated;

-- Supabase calls this before it creates an account ("Before User Created" hook).
create function public.only_invited(event jsonb) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
begin
  if exists (select 1 from public.allowed_emails a where a.email = lower(trim(event->'user'->>'email'))) then
    return '{}'::jsonb;
  end if;
  return jsonb_build_object('error', jsonb_build_object('http_code', 403, 'message', 'not_invited'));
end;
$$;
revoke all on function public.only_invited(jsonb) from public, anon, authenticated;
grant execute on function public.only_invited(jsonb) to supabase_auth_admin;

-- ---------- data ----------

create table public.profiles (
  user_id uuid primary key references auth.users on delete cascade,
  role text not null check (role in ('developer', 'designer')),
  level text not null check (level in ('junior', 'middle', 'senior', 'lead')),
  years smallint not null check (years between 0 and 50),
  skills text[] not null default '{}' check (cardinality(skills) <= 40),
  languages text[] not null default '{}' check (cardinality(languages) <= 15),
  work_modes text[] not null default '{remote}' check (cardinality(work_modes) > 0 and work_modes <@ array['remote', 'hybrid', 'office']),
  city text not null default '' check (length(city) <= 80),
  min_salary integer check (min_salary between 0 and 1000000),
  salary_currency text not null default 'EUR' check (salary_currency in ('EUR', 'USD', 'GEL')),
  blocked_companies text[] not null default '{}' check (cardinality(blocked_companies) <= 200),
  wishes text not null default '' check (length(wishes) <= 600),
  updated_at timestamptz not null default now()
);

create table public.jobs (
  id uuid primary key default gen_random_uuid(),
  link_key text not null unique,
  url text not null check (url ~* '^https?://'),
  title text not null,
  company text not null default '',
  location text not null default '',
  salary text not null default '',
  posted_on date not null,
  date_is_original boolean not null default false,
  sources text[] not null default '{}',
  page_state text not null default 'unchecked' check (page_state in ('open', 'closed', 'blocked', 'unchecked')),
  checked_at timestamptz,
  created_at timestamptz not null default now()
);

create table public.matches (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users on delete cascade,
  job_id uuid not null references public.jobs on delete cascade,
  section text not null check (section in ('best', 'check', 'lower')),
  fit smallint not null check (fit between 0 and 100),
  scored boolean not null,
  role text not null default '',
  frontend_share smallint not null default -1,
  years_min smallint not null default -1,
  reason text not null default '',
  caution text not null default '',
  resent boolean not null default false,
  found_at timestamptz not null default now(),
  -- the only columns a person can change
  status text not null default 'new' check (status in ('new', 'saved', 'applied', 'hidden')),
  hidden_reason text check (hidden_reason in ('location', 'stack', 'level', 'company', 'small', 'closed', 'other')),
  status_at timestamptz,
  applied_on date,
  note text not null default '' check (length(note) <= 2000),
  unique (user_id, job_id)
);
create index matches_by_status on public.matches (user_id, status);
create index matches_by_job on public.matches (job_id);

create table public.sent_keys (
  user_id uuid not null references auth.users on delete cascade,
  key text not null,
  reach text not null check (reach in ('yes', 'europe')),
  sent_at timestamptz not null default now(),
  primary key (user_id, key)
);

create table public.runs (
  id bigint generated always as identity primary key,
  user_id uuid not null references auth.users on delete cascade,
  finished_at timestamptz not null default now(),
  complete boolean not null,
  added integer not null default 0,
  coverage text[] not null default '{}',
  warnings text[] not null default '{}'
);
create index runs_latest on public.runs (user_id, finished_at desc);

-- ---------- access ----------

alter table public.allowed_emails enable row level security;
alter table public.profiles enable row level security;
alter table public.jobs enable row level security;
alter table public.matches enable row level security;
alter table public.sent_keys enable row level security;
alter table public.runs enable row level security;

revoke all on all tables in schema public from anon, authenticated;
grant select, insert, update, delete on all tables in schema public to service_role;

grant select, insert on public.profiles to authenticated;
grant update (role, level, years, skills, languages, work_modes, city, min_salary, salary_currency, blocked_companies, wishes, updated_at)
  on public.profiles to authenticated;
grant select on public.jobs, public.matches, public.runs to authenticated;
grant update (status, hidden_reason, status_at, applied_on, note) on public.matches to authenticated;

create policy "own profile: read" on public.profiles for select to authenticated
  using (user_id = (select auth.uid()) and (select private.is_allowed()));
create policy "own profile: create" on public.profiles for insert to authenticated
  with check (user_id = (select auth.uid()) and (select private.is_allowed()));
create policy "own profile: change" on public.profiles for update to authenticated
  using (user_id = (select auth.uid()) and (select private.is_allowed())) with check (user_id = (select auth.uid()));

create policy "own matches: read" on public.matches for select to authenticated
  using (user_id = (select auth.uid()) and (select private.is_allowed()));
create policy "own matches: change" on public.matches for update to authenticated
  using (user_id = (select auth.uid()) and (select private.is_allowed())) with check (user_id = (select auth.uid()));

create policy "jobs matched to me: read" on public.jobs for select to authenticated
  using ((select private.is_allowed()) and exists (select 1 from public.matches m where m.job_id = jobs.id and m.user_id = (select auth.uid())));

create policy "own runs: read" on public.runs for select to authenticated
  using (user_id = (select auth.uid()) and (select private.is_allowed()));
-- allowed_emails and sent_keys have no policies on purpose: only the secret key can touch them.

-- ---------- actions ----------

-- Adds a company to the block list and hides its new jobs. Returns the hidden matches so it can be undone.
create function public.block_company(p_company text, p_reason text default 'company') returns setof uuid
language plpgsql security invoker set search_path = '' as $$
begin
  if length(trim(p_company)) = 0 then return; end if;
  update public.profiles set blocked_companies = blocked_companies || trim(p_company), updated_at = now()
    where user_id = (select auth.uid()) and not lower(trim(p_company)) = any (select lower(c) from unnest(blocked_companies) c);
  return query
    update public.matches m set status = 'hidden', hidden_reason = p_reason, status_at = now()
    from public.jobs j
    where j.id = m.job_id and m.user_id = (select auth.uid()) and m.status = 'new' and lower(trim(j.company)) = lower(trim(p_company))
    returning m.id;
end;
$$;

create function public.unblock_company(p_company text, p_matches uuid[]) returns void
language plpgsql security invoker set search_path = '' as $$
begin
  update public.profiles
    set blocked_companies = array(select c from unnest(blocked_companies) c where lower(c) <> lower(trim(p_company))), updated_at = now()
    where user_id = (select auth.uid());
  update public.matches set status = 'new', hidden_reason = null, status_at = now()
    where id = any (p_matches) and user_id = (select auth.uid()) and status = 'hidden';
end;
$$;

-- The daily run saves one person's results in a single transaction: jobs, matches, "already sent" keys and the run itself.
create function public.save_run(p_user uuid, p_items jsonb, p_complete boolean, p_coverage text[], p_warnings text[], p_keep_days integer)
returns integer language plpgsql security invoker set search_path = '' as $$
declare
  item jsonb;
  v_job uuid;
  v_added integer := 0;
begin
  for item in select * from jsonb_array_elements(p_items) loop
    insert into public.jobs as j (link_key, url, title, company, location, salary, posted_on, date_is_original, sources, page_state, checked_at)
    select r.link_key, r.url, r.title, r.company, r.location, r.salary, r.posted_on, r.date_is_original, r.sources, r.page_state, now()
      from jsonb_populate_record(null::public.jobs, item->'job') r
    on conflict (link_key) do update
      set page_state = excluded.page_state, checked_at = now(), posted_on = least(j.posted_on, excluded.posted_on)
    returning j.id into v_job;

    insert into public.matches as m (user_id, job_id, section, fit, scored, role, frontend_share, years_min, reason, caution, resent)
    select p_user, v_job, r.section, r.fit, r.scored, r.role, r.frontend_share, r.years_min, r.reason, r.caution, r.resent
      from jsonb_populate_record(null::public.matches, item->'match') r
    on conflict (user_id, job_id) do update   -- only a job that newly opened to Georgia is ever sent again
      set section = excluded.section, fit = excluded.fit, reason = excluded.reason, caution = excluded.caution,
          resent = true, found_at = now(), status = case when m.status = 'hidden' then 'new' else m.status end;

    insert into public.sent_keys as s (user_id, key, reach)
    select p_user, k, item->>'reach' from jsonb_array_elements_text(item->'keys') k
    on conflict (user_id, key) do update set reach = excluded.reach, sent_at = now();
    v_added := v_added + 1;
  end loop;

  insert into public.runs (user_id, complete, added, coverage, warnings) values (p_user, p_complete, v_added, p_coverage, p_warnings);
  delete from public.sent_keys where user_id = p_user and sent_at < now() - make_interval(days => p_keep_days);
  return v_added;
end;
$$;

revoke all on function public.block_company(text, text), public.unblock_company(text, uuid[]) from public, anon;
grant execute on function public.block_company(text, text), public.unblock_company(text, uuid[]) to authenticated;
revoke all on function public.save_run(uuid, jsonb, boolean, text[], text[], integer) from public, anon, authenticated;
grant execute on function public.save_run(uuid, jsonb, boolean, text[], text[], integer) to service_role;
