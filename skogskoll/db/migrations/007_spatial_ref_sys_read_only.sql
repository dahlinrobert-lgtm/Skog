-- Skogskoll migration 007: protect PostGIS spatial reference metadata.
-- Keep coordinate-system metadata readable for PostGIS operations, but never
-- allow API roles to modify the extension-managed reference table.
-- Apply after migrations 002-006 in the disposable/test database first.

alter table public.spatial_ref_sys enable row level security;

drop policy if exists "spatial reference metadata readable by api roles"
  on public.spatial_ref_sys;
create policy "spatial reference metadata readable by api roles"
  on public.spatial_ref_sys
  for select
  to anon, authenticated, service_role
  using (true);

-- Remove inherited PUBLIC and role-specific privileges before granting the
-- minimum read-only access. In particular, INSERT/UPDATE/DELETE are not needed
-- by PostGIS coordinate transformations.
revoke all privileges on table public.spatial_ref_sys
  from public, anon, authenticated, service_role;

grant select on table public.spatial_ref_sys
  to anon, authenticated, service_role;
