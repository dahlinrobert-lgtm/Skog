-- Least-privilege API grants and RLS integration test.
-- Requires schema.sql and migrations 002-006. Disposable database only.
-- All fixtures and role-based writes are rolled back.

begin;

do $fixtures$
declare
  v_user_a uuid := '10000000-0000-4000-8000-000000000001';
  v_user_b uuid := '10000000-0000-4000-8000-000000000002';
  v_watch_a uuid := '20000000-0000-4000-8000-000000000001';
  v_watch_b uuid := '20000000-0000-4000-8000-000000000002';
  v_observation bigint;
  v_run uuid := gen_random_uuid();
  v_scan uuid := gen_random_uuid();
begin
  insert into auth.users(id) values (v_user_a), (v_user_b);

  insert into public.watch_areas(id, user_id, name, geom, radius_m)
  values
    (v_watch_a, v_user_a, 'RLS fixture A', st_setsrid(st_makepoint(0,0),4326), 1000),
    (v_watch_b, v_user_b, 'RLS fixture B', st_setsrid(st_makepoint(1,1),4326), 1000);

  insert into public.source_observations(source, source_id, attributes, geom, content_hash)
  values ('rls-test', 'rls-fixture', '{}'::jsonb, st_setsrid(st_makepoint(0,0),4326), repeat('a',64))
  returning id into v_observation;

  insert into public.alert_events(user_id, watch_area_id, source_observation_id, channel)
  values
    (v_user_a, v_watch_a, v_observation, 'email'),
    (v_user_b, v_watch_b, v_observation, 'email');

  insert into public.push_subscriptions(user_id, endpoint, subscription)
  values
    (v_user_a, 'https://push.example.test/a', '{"fixture":"a"}'),
    (v_user_b, 'https://push.example.test/b', '{"fixture":"b"}');

  insert into public.poll_runs(id, source, status) values (v_run, 'rls-test', 'running');
  insert into public.scan_sessions(id, source, source_count, page_size, poll_run_id)
  values (v_scan, 'rls-test', 0, 1, v_run);
end;
$fixtures$;

do $privileges$
begin
  if has_table_privilege('anon', 'public.watch_areas', 'SELECT')
     or has_table_privilege('anon', 'public.alert_events', 'SELECT')
     or has_table_privilege('anon', 'public.push_subscriptions', 'SELECT') then
    raise exception 'anon customer-table privilege matrix is incorrect';
  end if;

  if not has_table_privilege('authenticated', 'public.watch_areas', 'SELECT')
     or not has_table_privilege('authenticated', 'public.watch_areas', 'INSERT')
     or not has_table_privilege('authenticated', 'public.watch_areas', 'UPDATE')
     or not has_table_privilege('authenticated', 'public.watch_areas', 'DELETE') then
    raise exception 'authenticated watch_areas CRUD grants are incomplete';
  end if;
  if not has_table_privilege('authenticated', 'public.alert_events', 'SELECT')
     or has_table_privilege('authenticated', 'public.alert_events', 'INSERT')
     or has_table_privilege('authenticated', 'public.alert_events', 'UPDATE')
     or has_table_privilege('authenticated', 'public.alert_events', 'DELETE') then
    raise exception 'authenticated alert_events must be read-only';
  end if;
  if not has_table_privilege('authenticated', 'public.push_subscriptions', 'SELECT')
     or not has_table_privilege('authenticated', 'public.push_subscriptions', 'INSERT')
     or not has_table_privilege('authenticated', 'public.push_subscriptions', 'UPDATE')
     or not has_table_privilege('authenticated', 'public.push_subscriptions', 'DELETE')
     or not has_sequence_privilege('authenticated', 'public.push_subscriptions_id_seq', 'USAGE') then
    raise exception 'authenticated push_subscriptions grants are incomplete';
  end if;

  if has_table_privilege('authenticated', 'public.source_observations', 'SELECT')
     or has_table_privilege('authenticated', 'public.poll_runs', 'SELECT')
     or has_table_privilege('authenticated', 'public.source_observation_history', 'SELECT')
     or has_table_privilege('authenticated', 'public.scan_sessions', 'SELECT')
     or has_table_privilege('authenticated', 'public.scan_seen_ids', 'SELECT')
     or has_table_privilege('authenticated', 'public.snapshot_envelopes', 'SELECT') then
    raise exception 'authenticated must not read internal worker tables';
  end if;

  if not has_table_privilege('service_role', 'public.poll_runs', 'SELECT')
     or not has_table_privilege('service_role', 'public.scan_sessions', 'SELECT')
     or has_table_privilege('service_role', 'public.poll_runs', 'INSERT')
     or has_table_privilege('service_role', 'public.poll_runs', 'UPDATE')
     or has_table_privilege('service_role', 'public.poll_runs', 'DELETE')
     or has_table_privilege('service_role', 'public.scan_sessions', 'INSERT')
     or has_table_privilege('service_role', 'public.scan_sessions', 'UPDATE')
     or has_table_privilege('service_role', 'public.scan_sessions', 'DELETE') then
    raise exception 'service_role worker read-only table grants are incorrect';
  end if;

  if has_table_privilege('service_role', 'public.source_observations', 'SELECT')
     or has_table_privilege('service_role', 'public.source_observation_history', 'SELECT')
     or has_table_privilege('service_role', 'public.scan_seen_ids', 'SELECT')
     or has_table_privilege('service_role', 'public.snapshot_envelopes', 'SELECT') then
    raise exception 'service_role must not directly access protected worker tables';
  end if;
end;
$privileges$;

-- Capture the exact synthetic customer rows before any authenticated mutation.
-- The snapshot is read only by the fixture owner, never by a customer role.
create temporary table sec_c_rls_expected on commit drop as
select
  (select jsonb_agg(to_jsonb(w) order by w.id) from public.watch_areas w) as watches,
  (select jsonb_agg(to_jsonb(a) order by a.id) from public.alert_events a) as alerts,
  (select jsonb_agg(to_jsonb(p) order by p.id) from public.push_subscriptions p) as subscriptions;

-- Simulate two separate authenticated principals, not verified JWTs.
set local role authenticated;

do $customers$
declare
  v_owner uuid;
  v_other uuid;
  v_watch uuid;
  v_other_watch uuid;
  v_endpoint text;
  v_other_endpoint text;
  v_scratch_watch uuid;
  v_scratch_push bigint;
  v_alert_id bigint;
  v_observation_id bigint;
  v_count integer;
begin
  for v_owner, v_other, v_watch, v_other_watch, v_endpoint, v_other_endpoint in
    select * from (values
      ('10000000-0000-4000-8000-000000000001'::uuid, '10000000-0000-4000-8000-000000000002'::uuid,
       '20000000-0000-4000-8000-000000000001'::uuid, '20000000-0000-4000-8000-000000000002'::uuid,
       'https://push.example.test/a', 'https://push.example.test/b'),
      ('10000000-0000-4000-8000-000000000002'::uuid, '10000000-0000-4000-8000-000000000001'::uuid,
       '20000000-0000-4000-8000-000000000002'::uuid, '20000000-0000-4000-8000-000000000001'::uuid,
       'https://push.example.test/b', 'https://push.example.test/a')
    ) as principals(owner_id, other_id, watch_id, other_watch_id, endpoint, other_endpoint)
  loop
    perform set_config('request.jwt.claim.sub', v_owner::text, true);
    if auth.uid() is distinct from v_owner then
      raise exception 'fixture principal was not set';
    end if;

    if (select count(*) from public.watch_areas) <> 1
       or not exists (select 1 from public.watch_areas where id = v_watch and user_id = v_owner) then
      raise exception 'watch_areas RLS leaked rows or hid owner row';
    end if;
    if (select count(*) from public.alert_events) <> 1
       or not exists (select 1 from public.alert_events where watch_area_id = v_watch and user_id = v_owner) then
      raise exception 'alert_events RLS leaked rows or hid owner row';
    end if;
    if (select count(*) from public.push_subscriptions) <> 1
       or not exists (select 1 from public.push_subscriptions where endpoint = v_endpoint and user_id = v_owner) then
      raise exception 'push_subscriptions RLS leaked rows or hid owner row';
    end if;

    -- Foreign target IDs are known and exist. RLS USING must hide them from mutation.
    update public.watch_areas set name = 'Foreign mutation' where id = v_other_watch;
    get diagnostics v_count = row_count;
    if v_count <> 0 then raise exception 'watch_areas foreign UPDATE affected a row'; end if;

    delete from public.watch_areas where id = v_other_watch;
    get diagnostics v_count = row_count;
    if v_count <> 0 then raise exception 'watch_areas foreign DELETE affected a row'; end if;

    update public.push_subscriptions set subscription = '{"fixture":"foreign-mutation"}' where endpoint = v_other_endpoint;
    get diagnostics v_count = row_count;
    if v_count <> 0 then raise exception 'push_subscriptions foreign UPDATE affected a row'; end if;

    delete from public.push_subscriptions where endpoint = v_other_endpoint;
    get diagnostics v_count = row_count;
    if v_count <> 0 then raise exception 'push_subscriptions foreign DELETE affected a row'; end if;

    -- WITH CHECK must prevent transfer of an otherwise visible own row.
    begin
      update public.watch_areas set user_id = v_other where id = v_watch;
      raise exception 'watch_areas owner transfer was not rejected';
    exception when insufficient_privilege then
      null;
    end;
    begin
      update public.push_subscriptions set user_id = v_other where endpoint = v_endpoint;
      raise exception 'push_subscriptions owner transfer was not rejected';
    exception when insufficient_privilege then
      null;
    end;

    begin
      insert into public.watch_areas(user_id, name, geom, radius_m)
      values (v_other, 'Foreign insert', st_setsrid(st_makepoint(3,3),4326), 1000);
      raise exception 'watch_areas RLS accepted another user owner_id';
    exception when insufficient_privilege then
      null;
    end;
    begin
      insert into public.push_subscriptions(user_id, endpoint, subscription)
      values (v_other, 'https://push.example.test/foreign-insert', '{"fixture":"foreign"}');
      raise exception 'push_subscriptions RLS accepted another user owner_id';
    exception when insufficient_privilege then
      null;
    end;

    -- Alerts are read-only even for their owner. Explicit ID avoids masking
    -- an unexpected INSERT grant behind missing sequence access.
    select id, source_observation_id into strict v_alert_id, v_observation_id
    from public.alert_events where watch_area_id = v_watch and user_id = v_owner;
    begin
      insert into public.alert_events(id, user_id, watch_area_id, source_observation_id, channel)
      values (-1, v_owner, v_watch, v_observation_id, 'push');
      raise exception 'alert_events own INSERT was not rejected';
    exception when insufficient_privilege then
      null;
    end;
    begin
      update public.alert_events set delivery_status = 'sent' where id = v_alert_id;
      raise exception 'alert_events own UPDATE was not rejected';
    exception when insufficient_privilege then
      null;
    end;
    begin
      delete from public.alert_events where id = v_alert_id;
      raise exception 'alert_events own DELETE was not rejected';
    exception when insufficient_privilege then
      null;
    end;

    -- Positive CRUD controls exclude false passes from a blanket deny.
    -- The temporary own rows are deleted; the original rows must not change.
    insert into public.watch_areas(user_id, name, geom, radius_m)
    values (auth.uid(), 'Own insert', st_setsrid(st_makepoint(2,2),4326), 1000)
    returning id into strict v_scratch_watch;
    update public.watch_areas set name = 'Own update' where id = v_scratch_watch;
    get diagnostics v_count = row_count;
    if v_count <> 1 or not exists (select 1 from public.watch_areas
      where id = v_scratch_watch and user_id = v_owner and name = 'Own update') then
      raise exception 'watch_areas own UPDATE failed';
    end if;
    delete from public.watch_areas where id = v_scratch_watch;
    get diagnostics v_count = row_count;
    if v_count <> 1 or exists (select 1 from public.watch_areas where id = v_scratch_watch) then
      raise exception 'watch_areas own DELETE failed';
    end if;

    insert into public.push_subscriptions(user_id, endpoint, subscription)
    values (auth.uid(), 'https://push.example.test/own-insert', '{"fixture":"own"}')
    returning id into strict v_scratch_push;
    update public.push_subscriptions set subscription = '{"fixture":"own-update"}' where id = v_scratch_push;
    get diagnostics v_count = row_count;
    if v_count <> 1 or not exists (select 1 from public.push_subscriptions where id = v_scratch_push
      and user_id = v_owner and subscription = '{"fixture":"own-update"}'::jsonb) then
      raise exception 'push_subscriptions own UPDATE failed';
    end if;
    delete from public.push_subscriptions where id = v_scratch_push;
    get diagnostics v_count = row_count;
    if v_count <> 1 or exists (select 1 from public.push_subscriptions where id = v_scratch_push) then
      raise exception 'push_subscriptions own DELETE failed';
    end if;
  end loop;
end;
$customers$;

-- A simulated authenticated role without a principal must not see or mutate data.
-- This is NOT a stale-token or session-revocation test.
select set_config('request.jwt.claim.sub', '', true);
do $no_principal$
declare
  v_count integer;
begin
  if auth.uid() is not null then raise exception 'fixture principal did not clear'; end if;
  if exists (select 1 from public.watch_areas)
     or exists (select 1 from public.alert_events)
     or exists (select 1 from public.push_subscriptions) then
    raise exception 'missing principal exposed customer rows';
  end if;
  update public.watch_areas set name = 'Missing principal';
  get diagnostics v_count = row_count;
  if v_count <> 0 then raise exception 'missing principal watch UPDATE affected a row'; end if;
  delete from public.watch_areas;
  get diagnostics v_count = row_count;
  if v_count <> 0 then raise exception 'missing principal watch DELETE affected a row'; end if;
  update public.push_subscriptions set subscription = '{"fixture":"missing"}';
  get diagnostics v_count = row_count;
  if v_count <> 0 then raise exception 'missing principal push UPDATE affected a row'; end if;
  delete from public.push_subscriptions;
  get diagnostics v_count = row_count;
  if v_count <> 0 then raise exception 'missing principal push DELETE affected a row'; end if;
  begin
    insert into public.watch_areas(user_id, name, geom, radius_m)
    values ('10000000-0000-4000-8000-000000000001', 'Missing principal insert',
            st_setsrid(st_makepoint(2,2),4326), 1000);
    raise exception 'missing principal watch INSERT was not rejected';
  exception when insufficient_privilege then
    null;
  end;
  begin
    insert into public.push_subscriptions(user_id, endpoint, subscription)
    values ('10000000-0000-4000-8000-000000000001',
            'https://push.example.test/missing-principal', '{"fixture":"missing"}');
    raise exception 'missing principal push INSERT was not rejected';
  exception when insufficient_privilege then
    null;
  end;
end;
$no_principal$;

reset role;

-- Privileged fixture-owner postcondition: exact row content and counts, including
-- alerts that could otherwise be affected by a cascading watch-area deletion.
do $unchanged$
begin
  if not exists (
    select 1 from pg_temp.sec_c_rls_expected s
    where s.watches is not distinct from
      (select jsonb_agg(to_jsonb(w) order by w.id) from public.watch_areas w)
    and s.alerts is not distinct from
      (select jsonb_agg(to_jsonb(a) order by a.id) from public.alert_events a)
    and s.subscriptions is not distinct from
      (select jsonb_agg(to_jsonb(p) order by p.id) from public.push_subscriptions p)
  ) then
    raise exception 'customer isolation postcondition failed';
  end if;
  raise notice 'PASS: two synthetic principals CRUD, foreign mutations denied, missing principal denied, exact customer rows unchanged; actual Auth not present';
end;
$unchanged$;

-- service_role can perform the two direct REST reads used by the worker adapter.
set local role service_role;
do $worker_reads$
declare
  v_count integer;
begin
  select count(*) into v_count from public.scan_sessions where source = 'rls-test';
  if v_count <> 1 then raise exception 'service_role cannot read scan_sessions'; end if;
  select count(*) into v_count from public.poll_runs where source = 'rls-test';
  if v_count <> 1 then raise exception 'service_role cannot read poll_runs'; end if;
end;
$worker_reads$;

reset role;
rollback;
