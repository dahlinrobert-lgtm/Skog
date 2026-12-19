-- Review-only candidate scenario; NOT a migration. Applies only to a freshly
-- provisioned local fixture DB after existing schema + migrations 002–006.
BEGIN;
DO $guard$
BEGIN
  IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
     OR current_setting('listen_addresses') <> '' OR current_setting('skogssikt.local_fixture', true) IS DISTINCT FROM 'yes'
  THEN RAISE EXCEPTION 'disposable local fixture required'; END IF;
END $guard$;

CREATE SCHEMA fixture_v1;
REVOKE ALL ON SCHEMA fixture_v1 FROM PUBLIC, anon, authenticated, service_role;
CREATE TABLE fixture_v1.members (
  scan_id uuid NOT NULL, source_id text NOT NULL,
  history_id bigint NOT NULL REFERENCES public.source_observation_history(id) ON DELETE RESTRICT,
  content_hash text NOT NULL CHECK (content_hash ~ '^[0-9a-f]{64}$'),
  canonical_payload text NOT NULL,
  PRIMARY KEY(scan_id,source_id),
  FOREIGN KEY(scan_id,source_id) REFERENCES public.scan_seen_ids(scan_id,source_id) ON DELETE RESTRICT
);
CREATE TABLE fixture_v1.sealed (
  snapshot_id text PRIMARY KEY REFERENCES public.snapshot_envelopes(snapshot_id) ON DELETE RESTRICT,
  scan_id uuid NOT NULL UNIQUE REFERENCES public.scan_sessions(id) ON DELETE RESTRICT,
  record_count integer NOT NULL CHECK(record_count>0),
  membership_sha256 text NOT NULL
);
-- A named historical event binds to exact scan membership. This fixture only
-- exercises changed-existing records, not an implementation of the full classifier.
CREATE TABLE fixture_v1.events (
  event_id text PRIMARY KEY, snapshot_id text NOT NULL REFERENCES fixture_v1.sealed(snapshot_id),
  scan_id uuid NOT NULL, source_id text NOT NULL, detected_at timestamptz NOT NULL,
  FOREIGN KEY(scan_id,source_id) REFERENCES fixture_v1.members(scan_id,source_id),
  UNIQUE(snapshot_id,source_id)
);
CREATE TABLE fixture_v1.rights (
  source text NOT NULL, product text NOT NULL, layer text NOT NULL, evidence text NOT NULL,
  approved boolean NOT NULL, valid_from timestamptz NOT NULL, valid_until timestamptz NOT NULL,
  PRIMARY KEY(source,product,layer), CHECK(valid_from<valid_until)
);
CREATE FUNCTION fixture_v1.immutable() RETURNS trigger LANGUAGE plpgsql
AS $$ BEGIN RAISE EXCEPTION 'fixture immutable'; END $$;
CREATE TRIGGER member_immutable BEFORE UPDATE OR DELETE ON fixture_v1.members
FOR EACH ROW EXECUTE FUNCTION fixture_v1.immutable();
CREATE TRIGGER sealed_immutable BEFORE UPDATE OR DELETE ON fixture_v1.sealed
FOR EACH ROW EXECUTE FUNCTION fixture_v1.immutable();
CREATE TRIGGER event_immutable BEFORE UPDATE OR DELETE ON fixture_v1.events
FOR EACH ROW EXECUTE FUNCTION fixture_v1.immutable();
-- Prototype caller is the test owner, not browser/service_role. In production
-- capture must occur inside the actual page transaction and finalization must lock.
CREATE FUNCTION fixture_v1.capture_member(p_scan uuid,p_id text,p_history bigint,p_payload text)
RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog,public,fixture_v1 AS $$
DECLARE s public.scan_sessions%ROWTYPE; h public.source_observation_history%ROWTYPE;
  o public.source_observations%ROWTYPE; p jsonb; digest text;
BEGIN
  SELECT * INTO STRICT s FROM public.scan_sessions WHERE id=p_scan FOR UPDATE;
  IF s.status <> 'running' OR s.source NOT LIKE 'synthetic:%' THEN RAISE EXCEPTION 'capture scope'; END IF;
  SELECT * INTO STRICT h FROM public.source_observation_history WHERE id=p_history;
  SELECT * INTO STRICT o FROM public.source_observations WHERE source=s.source AND source_id=p_id;
  p:=p_payload::jsonb; digest:=encode(sha256(convert_to(p_payload,'UTF8')),'hex');
  IF h.source IS DISTINCT FROM s.source OR h.source_id IS DISTINCT FROM p_id
    OR h.content_hash IS DISTINCT FROM digest OR o.content_hash IS DISTINCT FROM digest
    OR o.last_run_id IS DISTINCT FROM s.poll_run_id
    OR h.attributes IS DISTINCT FROM p->'properties' OR o.attributes IS DISTINCT FROM p->'properties'
    OR o.geom IS NULL OR ST_AsGeoJSON(o.geom,15,0)::jsonb IS DISTINCT FROM p->'geometry'
    OR h.geom IS NULL OR ST_SRID(h.geom)<>4326 OR ST_NDims(h.geom)<>2
    OR ST_AsGeoJSON(h.geom,15,0)::jsonb IS DISTINCT FROM p->'geometry'
  THEN RAISE EXCEPTION 'content binding'; END IF;
  INSERT INTO fixture_v1.members VALUES(p_scan,p_id,p_history,digest,p_payload);
END $$;
CREATE FUNCTION fixture_v1.seal(p_snapshot text) RETURNS void
LANGUAGE plpgsql SET search_path=pg_catalog,public,fixture_v1 AS $$
DECLARE e public.snapshot_envelopes%ROWTYPE; s public.scan_sessions%ROWTYPE;
  n integer; d text;
BEGIN
  SELECT * INTO STRICT e FROM public.snapshot_envelopes WHERE snapshot_id=p_snapshot;
  SELECT * INTO STRICT s FROM public.scan_sessions WHERE id=e.scan_session_id FOR UPDATE;
  IF e.status<>'complete' OR s.status<>'complete' OR e.run_id IS DISTINCT FROM s.poll_run_id
     OR e.source NOT LIKE 'synthetic:%' OR s.source_count<=0
     OR NOT EXISTS(SELECT 1 FROM public.poll_runs r WHERE r.id=e.run_id AND r.status='success' AND r.fetched_count=s.source_count)
  THEN RAISE EXCEPTION 'not complete'; END IF;
  SELECT count(*),encode(sha256(convert_to(coalesce(string_agg(jsonb_build_array(m.source_id,m.history_id,m.content_hash)::text,
    E'\\n' ORDER BY m.source_id),''),'UTF8')),'hex') INTO n,d
  FROM fixture_v1.members m WHERE m.scan_id=s.id;
  IF n<>s.source_count OR n<>(SELECT count(*) FROM public.scan_seen_ids WHERE scan_id=s.id)
  THEN RAISE EXCEPTION 'membership coverage'; END IF;
  INSERT INTO fixture_v1.sealed VALUES(e.snapshot_id,s.id,n,d);
END $$;
-- Release reads only the pinned *historical* geom and current owner/rights.
-- In this fixture, roles are simulated; no direct customer table access is given.
CREATE FUNCTION fixture_v1.read_events(p_area uuid)
RETURNS TABLE(event_id text,detected_at timestamptz,geometry jsonb)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,public,fixture_v1 AS $$
 SELECT ev.event_id,ev.detected_at,ST_AsGeoJSON(h.geom,15,0)::jsonb
 FROM fixture_v1.events ev
 JOIN fixture_v1.sealed se ON se.snapshot_id=ev.snapshot_id AND se.scan_id=ev.scan_id
 JOIN public.snapshot_envelopes e ON e.snapshot_id=se.snapshot_id AND e.scan_session_id=se.scan_id
 JOIN fixture_v1.members m ON m.scan_id=se.scan_id AND m.source_id=ev.source_id
 JOIN public.source_observation_history h ON h.id=m.history_id AND h.source=e.source
   AND h.source_id=m.source_id AND h.content_hash=m.content_hash
 JOIN fixture_v1.rights r ON (r.source,r.product,r.layer)=(e.source,e.product,e.layer)
 JOIN public.watch_areas a ON a.id=p_area
 WHERE auth.uid() IS NOT NULL AND a.user_id=auth.uid() AND a.enabled
 AND e.status='complete' AND e.customer_visibility='approved' AND e.rights_evidence_ref=r.evidence AND r.approved
 AND ev.detected_at=e.captured_at AND a.created_at<=ev.detected_at AND r.valid_from<=ev.detected_at
 AND now()>=r.valid_from AND now()<r.valid_until
 AND h.geom IS NOT NULL AND ST_SRID(h.geom)=4326
 AND encode(sha256(convert_to(m.canonical_payload,'UTF8')),'hex')=m.content_hash
 AND ST_AsGeoJSON(h.geom,15,0)::jsonb=m.canonical_payload::jsonb->'geometry'
 AND ((a.radius_m IS NOT NULL AND GeometryType(a.geom)='POINT'
       AND ST_DWithin(h.geom::geography,a.geom::geography,a.radius_m))
      OR (a.radius_m IS NULL AND GeometryType(a.geom) IN ('POLYGON','MULTIPOLYGON') AND ST_Intersects(h.geom,a.geom)))
 ORDER BY ev.detected_at DESC,ev.event_id;
$$;
REVOKE ALL ON ALL TABLES IN SCHEMA fixture_v1 FROM PUBLIC,anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fixture_v1 FROM PUBLIC,anon,authenticated,service_role;
GRANT USAGE ON SCHEMA fixture_v1 TO authenticated;
GRANT EXECUTE ON FUNCTION fixture_v1.read_events(uuid) TO authenticated;

-- Scenario data uses actual worker RPCs. The exact strings are the JS canonical
-- contentHash convention (sorted object keys, no spaces) for these simple points.
DO $scenario$
DECLARE src text:='synthetic:v1-db-fixture'; md jsonb; s uuid; r uuid; first_s uuid; first_r uuid;
  partial_s uuid; partial_r uuid; later_s uuid; later_r uuid; first_h bigint; moved_h bigint;
  payload text:='{"geometry":{"coordinates":[20,64],"type":"Point"},"properties":{"revision":"baseline"}}';
  moved text:='{"geometry":{"coordinates":[20.01,64],"type":"Point"},"properties":{"revision":"moved"}}';
  newest text:='{"geometry":{"coordinates":[21,64],"type":"Point"},"properties":{"revision":"newest"}}';
  observed timestamptz:=now(); snap text; first_snap text; partial_snap text; env jsonb; rec jsonb; n integer;
BEGIN
  md:=jsonb_build_object('product','fixture','layer','fixture','endpoint','https://fixture.invalid/never',
    'query_definition','fixture','coverage_key','fixture','schema_version','1','identity_version','1',
    'customer_visibility','approved','rights_evidence_ref','fixture-only:no-real-rights');
  SELECT scan_id,poll_run_id INTO s,r FROM public.skogskoll_start_scan(src,1,1,'baseline',md);
  first_s:=s; first_r:=r;
  rec:=jsonb_build_array(jsonb_build_object('source',src,'source_id','A','attributes',payload::jsonb->'properties',
    'geometry',payload::jsonb->'geometry','content_hash',encode(sha256(convert_to(payload,'UTF8')),'hex')));
  -- Fail after page commit but inside a subtransaction: both worker + capture effects roll back.
  BEGIN
    PERFORM public.skogskoll_commit_page(s,0,0,1,1,rec,'["A"]'::jsonb,observed);
    PERFORM fixture_v1.capture_member(s,'A',-1,payload);
    RAISE EXCEPTION 'expected capture failure';
  EXCEPTION WHEN no_data_found THEN NULL; END;
  IF EXISTS(SELECT 1 FROM public.scan_seen_ids WHERE scan_id=s)
     OR EXISTS(SELECT 1 FROM public.source_observations WHERE source=src)
     OR EXISTS(SELECT 1 FROM fixture_v1.members WHERE scan_id=s)
  THEN RAISE EXCEPTION 'atomic page rollback failed'; END IF;
  PERFORM public.skogskoll_commit_page(s,0,0,1,1,rec,'["A"]'::jsonb,observed);
  SELECT id INTO STRICT first_h FROM public.source_observation_history WHERE poll_run_id=r AND source_id='A';
  PERFORM fixture_v1.capture_member(s,'A',first_h,payload);
  PERFORM public.skogskoll_finish_scan(s);
  env:=md||jsonb_build_object('snapshot_id','skogskoll-worker:'||r||':'||s,'run_id',r,'source',src,
    'captured_at',(SELECT completed_at FROM public.scan_sessions WHERE id=s),'status','complete','comparability_key','fixture');
  first_snap:=public.skogskoll_register_snapshot(s,env);
  PERFORM fixture_v1.seal(first_snap);
  IF EXISTS(SELECT 1 FROM fixture_v1.events) THEN RAISE EXCEPTION 'baseline not silent'; END IF;

  -- Earlier partial committed content, no release; later successful unchanged scan binds it.
  SELECT scan_id,poll_run_id INTO partial_s,partial_r FROM public.skogskoll_start_scan(src,2,1,'incremental',md);
  rec:=jsonb_build_array(jsonb_build_object('source',src,'source_id','A','attributes',moved::jsonb->'properties',
    'geometry',moved::jsonb->'geometry','content_hash',encode(sha256(convert_to(moved,'UTF8')),'hex')));
  PERFORM public.skogskoll_commit_page(partial_s,0,0,1,1,rec,'["A"]'::jsonb,observed);
  SELECT id INTO STRICT moved_h FROM public.source_observation_history WHERE poll_run_id=partial_r AND source_id='A';
  PERFORM fixture_v1.capture_member(partial_s,'A',moved_h,moved);
  PERFORM public.skogskoll_fail_scan(partial_s,'fixture partial');
  env:=md||jsonb_build_object('snapshot_id','skogskoll-worker:'||partial_r||':'||partial_s,'run_id',partial_r,'source',src,
    'captured_at',(SELECT finished_at FROM public.poll_runs WHERE id=partial_r),'status','failed','comparability_key','fixture');
  partial_snap:=public.skogskoll_register_snapshot(partial_s,env);
  BEGIN
    PERFORM fixture_v1.seal(partial_snap);
    RAISE EXCEPTION 'partial seal unexpectedly accepted';
  EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'not complete' THEN RAISE; END IF; END;

  SELECT scan_id,poll_run_id INTO s,r FROM public.skogskoll_start_scan(src,1,1,'incremental',md);
  PERFORM public.skogskoll_commit_page(s,0,0,1,1,rec,'["A"]'::jsonb,observed);
  IF EXISTS(SELECT 1 FROM public.source_observation_history WHERE poll_run_id=r)
  THEN RAISE EXCEPTION 'unchanged unexpectedly wrote history'; END IF;
  PERFORM fixture_v1.capture_member(s,'A',moved_h,moved);
  PERFORM public.skogskoll_finish_scan(s);
  env:=md||jsonb_build_object('snapshot_id','skogskoll-worker:'||r||':'||s,'run_id',r,'source',src,
    'captured_at',(SELECT completed_at FROM public.scan_sessions WHERE id=s),'status','complete','comparability_key','fixture');
  snap:=public.skogskoll_register_snapshot(s,env);
  PERFORM fixture_v1.seal(snap);
  -- Deliberately only one fixture changed-existing candidate, not full production CAS.
  INSERT INTO fixture_v1.events
    SELECT 'fixture-changed-A',snap,s,m.source_id,e.captured_at FROM fixture_v1.members m
      JOIN fixture_v1.members b ON b.scan_id=first_s AND b.source_id=m.source_id
      JOIN public.snapshot_envelopes e ON e.snapshot_id=snap
    WHERE m.scan_id=s AND m.content_hash<>b.content_hash;
  GET DIAGNOSTICS n=ROW_COUNT;
  IF n<>1 THEN RAISE EXCEPTION 'expected exactly one changed candidate'; END IF;

  -- A later current version outside Alice's radius must not substitute for event geometry.
  SELECT scan_id,poll_run_id INTO later_s,later_r FROM public.skogskoll_start_scan(src,1,1,'incremental',md);
  rec:=jsonb_build_array(jsonb_build_object('source',src,'source_id','A','attributes',newest::jsonb->'properties',
    'geometry',newest::jsonb->'geometry','content_hash',encode(sha256(convert_to(newest,'UTF8')),'hex')));
  PERFORM public.skogskoll_commit_page(later_s,0,0,1,1,rec,'["A"]'::jsonb,observed);
  PERFORM public.skogskoll_finish_scan(later_s);
  env:=md||jsonb_build_object('snapshot_id','skogskoll-worker:'||later_r||':'||later_s,'run_id',later_r,'source',src,
    'captured_at',(SELECT completed_at FROM public.scan_sessions WHERE id=later_s),'status','complete','comparability_key','fixture');
  snap:=public.skogskoll_register_snapshot(later_s,env);
  BEGIN
    PERFORM fixture_v1.seal(snap);
    RAISE EXCEPTION 'missing membership seal unexpectedly accepted';
  EXCEPTION WHEN raise_exception THEN IF SQLERRM<>'membership coverage' THEN RAISE; END IF; END;
END $scenario$;

INSERT INTO auth.users VALUES ('00000000-0000-4000-8000-000000000001'),('00000000-0000-4000-8000-000000000002');
INSERT INTO public.watch_areas(id,user_id,name,geom,radius_m,created_at) VALUES
 ('00000000-0000-4000-8000-000000000011','00000000-0000-4000-8000-000000000001','Alice radius',ST_SetSRID(ST_Point(20,64),4326),2000,now()-interval '1 day'),
 ('00000000-0000-4000-8000-000000000012','00000000-0000-4000-8000-000000000002','Bob polygon',ST_MakeEnvelope(19.9,63.9,20.1,64.1,4326),NULL,now()-interval '1 day');
INSERT INTO fixture_v1.rights VALUES ('synthetic:v1-db-fixture','fixture','fixture','fixture-only:no-real-rights',true,now()-interval '1 day',now()+interval '1 day');

SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000000001',true);
DO $alice$
BEGIN
 IF (SELECT count(*) FROM public.watch_areas)<>1 THEN RAISE EXCEPTION 'owner RLS'; END IF;
 UPDATE public.watch_areas SET name='unauthorized' WHERE id='00000000-0000-4000-8000-000000000012';
 IF FOUND THEN RAISE EXCEPTION 'cross-owner update allowed'; END IF;
 IF (SELECT count(*) FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011'))<>1
 OR (SELECT geometry FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011')) IS DISTINCT FROM '{"type":"Point","coordinates":[20.01,64]}'::jsonb
 OR EXISTS(SELECT 1 FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000012'))
 THEN RAISE EXCEPTION 'Alice historical owner/radius'; END IF;
 IF has_table_privilege(current_user,'public.source_observation_history','SELECT')
 OR has_table_privilege(current_user,'public.snapshot_envelopes','SELECT')
 OR has_table_privilege(current_user,'public.source_observations','SELECT')
 OR has_function_privilege(current_user,'public.skogskoll_match_observations(uuid,timestamptz)','EXECUTE')
 THEN RAISE EXCEPTION 'raw or worker grant leak'; END IF;
 BEGIN
   PERFORM * FROM public.source_observation_history;
   RAISE EXCEPTION 'raw history unexpectedly readable';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $alice$;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000000002',true);
DO $bob$
BEGIN
 IF (SELECT count(*) FROM public.watch_areas)<>1 OR EXISTS(SELECT 1 FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011'))
 OR (SELECT event_id FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000012')) IS DISTINCT FROM 'fixture-changed-A'
 THEN RAISE EXCEPTION 'Bob owner/polygon parity'; END IF;
END $bob$;
SELECT set_config('request.jwt.claim.sub','',true);
DO $$ BEGIN IF EXISTS(SELECT 1 FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011'))
 THEN RAISE EXCEPTION 'missing principal released'; END IF; END $$;
RESET ROLE;
SET LOCAL ROLE anon;
DO $$ BEGIN
 IF has_table_privilege(current_user,'public.watch_areas','SELECT') THEN RAISE EXCEPTION 'anon area grant'; END IF;
 BEGIN
   PERFORM * FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011');
   RAISE EXCEPTION 'anon RPC unexpectedly executable';
 EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;
UPDATE public.watch_areas SET enabled=false WHERE id='00000000-0000-4000-8000-000000000011';
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000000001',true);
DO $$ BEGIN IF EXISTS(SELECT 1 FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011'))
 THEN RAISE EXCEPTION 'disabled area released'; END IF; END $$;
RESET ROLE;
UPDATE public.watch_areas SET enabled=true WHERE id='00000000-0000-4000-8000-000000000011';
UPDATE fixture_v1.rights SET approved=false;
SET LOCAL ROLE authenticated;
SELECT set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000000001',true);
DO $$ BEGIN IF EXISTS(SELECT 1 FROM fixture_v1.read_events('00000000-0000-4000-8000-000000000011'))
 THEN RAISE EXCEPTION 'revoked rights released'; END IF; END $$;
RESET ROLE;
DO $$ BEGIN
 IF (SELECT count(*) FROM fixture_v1.events)<>1 THEN RAISE EXCEPTION 'history lost on revoke'; END IF;
END $$;
ROLLBACK;
