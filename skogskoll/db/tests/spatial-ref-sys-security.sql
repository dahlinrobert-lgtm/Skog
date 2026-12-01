begin;

-- Verify least-privilege access to PostGIS coordinate-system metadata.
-- Requires migrations 002-007 and a PostGIS-enabled disposable database.
-- All statements are read-only; denied-write probes are caught explicitly.

do $policy$
begin
  if not (select c.relrowsecurity
          from pg_class c
          join pg_namespace n on n.oid = c.relnamespace
          where n.nspname = 'public' and c.relname = 'spatial_ref_sys') then
    raise exception 'spatial_ref_sys RLS is not enabled';
  end if;

  if not has_table_privilege('anon', 'public.spatial_ref_sys', 'SELECT')
     or not has_table_privilege('authenticated', 'public.spatial_ref_sys', 'SELECT')
     or not has_table_privilege('service_role', 'public.spatial_ref_sys', 'SELECT') then
    raise exception 'spatial_ref_sys read grants are incomplete';
  end if;

  if has_table_privilege('anon', 'public.spatial_ref_sys', 'INSERT')
     or has_table_privilege('anon', 'public.spatial_ref_sys', 'UPDATE')
     or has_table_privilege('anon', 'public.spatial_ref_sys', 'DELETE')
     or has_table_privilege('authenticated', 'public.spatial_ref_sys', 'INSERT')
     or has_table_privilege('authenticated', 'public.spatial_ref_sys', 'UPDATE')
     or has_table_privilege('authenticated', 'public.spatial_ref_sys', 'DELETE')
     or has_table_privilege('service_role', 'public.spatial_ref_sys', 'INSERT')
     or has_table_privilege('service_role', 'public.spatial_ref_sys', 'UPDATE')
     or has_table_privilege('service_role', 'public.spatial_ref_sys', 'DELETE') then
    raise exception 'spatial_ref_sys has unexpected write grants';
  end if;

  if not exists (
    select 1 from pg_policies
    where schemaname = 'public'
      and tablename = 'spatial_ref_sys'
      and policyname = 'spatial reference metadata readable by api roles'
      and cmd = 'SELECT'
      and 'anon' = any(roles)
      and 'authenticated' = any(roles)
      and 'service_role' = any(roles)
  ) then
    raise exception 'spatial_ref_sys read policy is missing or incomplete';
  end if;
end;
$policy$;

-- An anonymous PostGIS caller must retain access to SRID metadata.
set local role anon;
do $anon_transform$
declare
  v_geom geometry;
begin
  select st_transform(st_setsrid(st_makepoint(18.0686, 65.5848), 4326), 3857)
    into v_geom;
  if st_srid(v_geom) <> 3857
     or abs(st_x(v_geom) - 2011387.35134734) > 0.01 then
    raise exception 'anon ST_Transform returned an unexpected result';
  end if;

  begin
    update public.spatial_ref_sys
       set srtext = srtext
     where srid = 4326;
    raise exception 'anon unexpectedly updated spatial_ref_sys';
  exception when insufficient_privilege then
    null;
  end;
end;
$anon_transform$;
reset role;

-- Authenticated PostGIS callers retain the same read-only transform capability.
set local role authenticated;
do $authenticated_transform$
declare
  v_geom geometry;
begin
  select st_transform(st_setsrid(st_makepoint(18.0686, 65.5848), 4326), 3857)
    into v_geom;
  if st_srid(v_geom) <> 3857 then
    raise exception 'authenticated ST_Transform returned an unexpected SRID';
  end if;
end;
$authenticated_transform$;
reset role;

-- Worker role remains able to read the metadata, with no direct write grants.
set local role service_role;
do $service_transform$
declare
  v_geom geometry;
begin
  select st_transform(st_setsrid(st_makepoint(18.0686, 65.5848), 4326), 3857)
    into v_geom;
  if st_srid(v_geom) <> 3857 then
    raise exception 'service_role ST_Transform returned an unexpected SRID';
  end if;
end;
$service_transform$;
reset role;

rollback;
