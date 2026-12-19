-- Local disposable cluster only; minimal simulated Supabase identity boundary.
DO $guard$
BEGIN
  IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
     OR current_setting('listen_addresses') <> '' OR current_setting('skogssikt.local_fixture', true) IS DISTINCT FROM 'yes'
  THEN RAISE EXCEPTION 'disposable local fixture required'; END IF;
END $guard$;
CREATE ROLE anon NOLOGIN;
CREATE ROLE authenticated NOLOGIN;
CREATE ROLE service_role NOLOGIN BYPASSRLS;
CREATE SCHEMA auth;
CREATE SCHEMA extensions;
CREATE TABLE auth.users(id uuid PRIMARY KEY);
-- A trusted local harness sets the claim. This is NOT a JWT validator; direct SQL
-- clients can set custom GUCs and must never be treated as authenticated customers.
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE
AS $$ SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
REVOKE ALL ON SCHEMA auth FROM PUBLIC;
REVOKE ALL ON FUNCTION auth.uid() FROM PUBLIC;
GRANT USAGE ON SCHEMA auth TO anon, authenticated, service_role;
GRANT EXECUTE ON FUNCTION auth.uid() TO anon, authenticated, service_role;
