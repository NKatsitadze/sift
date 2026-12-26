-- After a profile change the daily run scores the jobs still waiting in the list again. Saved, applied and hidden jobs are never touched,
-- also when the person decided on one while the run was working.
create function public.resort_matches(p_user uuid, p_items jsonb) returns integer
language plpgsql security invoker set search_path = '' as $$
declare
  v_changed integer;
begin
  update public.matches m
    set section = r.section, fit = r.fit, role = r.role, frontend_share = r.frontend_share, years_min = r.years_min, reason = r.reason, caution = r.caution
    from jsonb_populate_recordset(null::public.matches, p_items) r
    where m.id = r.id and m.user_id = p_user and m.status = 'new' and m.scored;
  get diagnostics v_changed = row_count;
  return v_changed;
end;
$$;
revoke all on function public.resort_matches(uuid, jsonb) from public, anon, authenticated;
grant execute on function public.resort_matches(uuid, jsonb) to service_role;
