-- The post's text, so a job can be judged on the site. Two more reasons for "Not for me".
alter table public.jobs add column description text not null default '' check (length(description) <= 8000);
alter table public.matches drop constraint matches_hidden_reason_check;
alter table public.matches add constraint matches_hidden_reason_check
  check (hidden_reason in ('location', 'office', 'stack', 'level', 'salary', 'company', 'small', 'startup', 'old', 'closed', 'other'));

create or replace function public.save_run(p_user uuid, p_items jsonb, p_complete boolean, p_coverage text[], p_warnings text[], p_keep_days integer)
returns integer language plpgsql security invoker set search_path = '' as $$
declare
  item jsonb;
  v_job uuid;
  v_added integer := 0;
begin
  for item in select * from jsonb_array_elements(p_items) loop
    insert into public.jobs as j (link_key, url, title, company, location, salary, posted_on, date_is_original, sources, page_state, description, checked_at)
    select r.link_key, r.url, r.title, r.company, r.location, r.salary, r.posted_on, r.date_is_original, r.sources, r.page_state, coalesce(r.description, ''), now()
      from jsonb_populate_record(null::public.jobs, item->'job') r
    on conflict (link_key) do update
      set page_state = excluded.page_state, checked_at = now(), posted_on = least(j.posted_on, excluded.posted_on),
          description = case when excluded.description = '' then j.description else excluded.description end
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
