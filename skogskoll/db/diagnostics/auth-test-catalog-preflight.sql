-- Proposed owner-approved, catalog-only preflight for skogskoll-test.
-- The connection/project must be pinned OUTSIDE SQL; current_database is not a project ID.
-- No application/auth/storage row reads, no credentials, no writes, no migration.
-- Output is bounded to fixed labels, booleans and counts. Not an authorization verdict.
begin transaction read only;
set local statement_timeout = '10s';
set local lock_timeout = '2s';
set local search_path = pg_catalog;

with
wanted_roles(name) as (values ('anon'), ('authenticated'), ('service_role')),
roles as (
  select w.name, r.oid, r.rolsuper, r.rolbypassrls
  from wanted_roles w left join pg_catalog.pg_roles r on r.rolname = w.name
),
wanted_tables(name) as (values
  ('watch_areas'), ('alert_events'), ('push_subscriptions'),
  ('source_observations'), ('poll_runs'), ('source_observation_history'),
  ('scan_sessions'), ('scan_seen_ids'), ('snapshot_envelopes')
),
tables as (
  select w.name, c.oid, c.relkind, c.relrowsecurity, c.relforcerowsecurity
  from wanted_tables w left join pg_catalog.pg_namespace n on n.nspname = 'public'
  left join pg_catalog.pg_class c on c.relnamespace = n.oid and c.relname = w.name
),
wanted_rpcs(name, signature) as (values
  ('start_scan', 'public.skogskoll_start_scan(text,integer,integer,text,jsonb)'),
  ('commit_page', 'public.skogskoll_commit_page(uuid,integer,integer,integer,integer,jsonb,jsonb,timestamptz)'),
  ('finish_scan', 'public.skogskoll_finish_scan(uuid)'),
  ('fail_scan', 'public.skogskoll_fail_scan(uuid,text,jsonb)'),
  ('recover_stale_scan', 'public.skogskoll_recover_stale_scan(text,timestamptz,text)'),
  ('match_observations', 'public.skogskoll_match_observations(uuid,timestamptz)'),
  ('register_snapshot', 'public.skogskoll_register_snapshot(uuid,jsonb)'),
  ('pending_snapshot_scans', 'public.skogskoll_pending_snapshot_scans(text)')
),
rpcs as (
  select w.name, p.oid, p.prosecdef
  from wanted_rpcs w left join pg_catalog.pg_proc p on p.oid = pg_catalog.to_regprocedure(w.signature)
),
session_catalog as (
  select c.oid, c.relkind
  from pg_catalog.pg_class c join pg_catalog.pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'auth' and c.relname = 'sessions'
)
select pg_catalog.jsonb_build_object(
  'format', 'skogssikt-auth-catalog-v1',
  'read_only', current_setting('transaction_read_only') = 'on',
  'roles', (select jsonb_agg(jsonb_build_object(
    'role', r.name, 'present', r.oid is not null,
    'superuser', r.rolsuper, 'bypassrls', r.rolbypassrls,
    'member_of_service_role', case when r.oid is not null and s.oid is not null
      then pg_catalog.pg_has_role(r.oid, s.oid, 'MEMBER') else null end
  ) order by r.name) from roles r cross join (select oid from roles where name='service_role') s),
  'relations', (select jsonb_agg(jsonb_build_object(
    'relation', t.name, 'present', t.oid is not null,
    'ordinary_table', t.relkind = 'r', 'rls_enabled', t.relrowsecurity,
    'rls_forced', t.relforcerowsecurity,
    'policy_count', case when t.oid is not null then
      (select count(*) from pg_catalog.pg_policy p where p.polrelid=t.oid) else null end,
    'grants', (select jsonb_agg(jsonb_build_object(
      'role', r.name,
      'select_table', case when r.oid is not null and t.relkind='r' then pg_catalog.has_table_privilege(r.oid,t.oid,'SELECT') else null end,
      'insert_table', case when r.oid is not null and t.relkind='r' then pg_catalog.has_table_privilege(r.oid,t.oid,'INSERT') else null end,
      'update_table', case when r.oid is not null and t.relkind='r' then pg_catalog.has_table_privilege(r.oid,t.oid,'UPDATE') else null end,
      'delete_table', case when r.oid is not null and t.relkind='r' then pg_catalog.has_table_privilege(r.oid,t.oid,'DELETE') else null end,
      'other_table', case when r.oid is not null and t.relkind='r' then pg_catalog.has_table_privilege(r.oid,t.oid,'TRUNCATE,REFERENCES,TRIGGER') else null end,
      'select_any_column', case when r.oid is not null and t.relkind='r' then pg_catalog.has_any_column_privilege(r.oid,t.oid,'SELECT') else null end,
      'insert_any_column', case when r.oid is not null and t.relkind='r' then pg_catalog.has_any_column_privilege(r.oid,t.oid,'INSERT') else null end,
      'update_any_column', case when r.oid is not null and t.relkind='r' then pg_catalog.has_any_column_privilege(r.oid,t.oid,'UPDATE') else null end,
      'references_any_column', case when r.oid is not null and t.relkind='r' then pg_catalog.has_any_column_privilege(r.oid,t.oid,'REFERENCES') else null end
    ) order by r.name) from roles r)
  ) order by t.name) from tables t),
  'worker_rpcs', (select jsonb_agg(jsonb_build_object(
    'rpc', f.name, 'present', f.oid is not null, 'security_definer', f.prosecdef,
    'execute', (select jsonb_agg(jsonb_build_object('role', r.name, 'allowed',
      case when r.oid is not null and f.oid is not null
      then pg_catalog.has_function_privilege(r.oid,f.oid,'EXECUTE') else null end
    ) order by r.name) from roles r)
  ) order by f.name) from rpcs f),
  'auth_session_catalog', jsonb_build_object(
    'present', exists(select 1 from session_catalog),
    'ordinary_table', exists(select 1 from session_catalog where relkind='r'),
    'id_and_user_id_columns', (select count(*)=2 from session_catalog s
      join pg_catalog.pg_attribute a on a.attrelid=s.oid
      where a.attname in ('id','user_id') and a.attnum>0 and not a.attisdropped)
  ),
  'status', 'HOLD'
) as report;
rollback;
