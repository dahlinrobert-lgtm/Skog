-- Disposable concurrency candidate only; never a migration.
DO $$ BEGIN
 IF current_database() <> 'skogssikt_v1_fixture' OR inet_server_addr() IS NOT NULL
 OR current_setting('listen_addresses') <> ''
 OR current_setting('skogssikt.local_fixture',true) IS DISTINCT FROM 'yes'
 THEN RAISE EXCEPTION 'disposable fixture required'; END IF;
END $$;
BEGIN;
CREATE SCHEMA fixture_multi;
REVOKE ALL ON SCHEMA fixture_multi FROM PUBLIC,anon,authenticated,service_role;
CREATE TABLE fixture_multi.candidates (
 key text PRIMARY KEY, snapshot_id text NOT NULL UNIQUE REFERENCES public.snapshot_envelopes(snapshot_id),
 history_id bigint NOT NULL REFERENCES public.source_observation_history(id)
);
CREATE TABLE fixture_multi.head (id integer PRIMARY KEY CHECK(id=1), revision integer NOT NULL CHECK(revision>=0));
INSERT INTO fixture_multi.head VALUES (1,0);
CREATE TABLE fixture_multi.events (
 request_id text PRIMARY KEY, expected_revision integer NOT NULL, revision integer UNIQUE NOT NULL,
 candidate text UNIQUE NOT NULL REFERENCES fixture_multi.candidates(key),
 CHECK(revision=expected_revision+1)
);
CREATE TABLE fixture_multi.rights (
 id integer PRIMARY KEY CHECK(id=1), approved boolean NOT NULL
);
INSERT INTO fixture_multi.rights VALUES (1,true);
-- Actual worker writes and registered complete envelopes. This fixture uses
-- changed-existing history only, not the general membership/classifier.
DO $setup$
DECLARE src text:='synthetic:v1-multi'; md jsonb; s uuid; r uuid; snap text; h bigint;
 k text; payload text; rec jsonb; x text;
BEGIN
 md:=jsonb_build_object('product','fixture','layer','fixture','endpoint','https://fixture.invalid/never',
  'query_definition','fixture','coverage_key','fixture','schema_version','1','identity_version','1',
  'customer_visibility','approved','rights_evidence_ref','fixture-only:no-real-rights');
 FOR k IN SELECT unnest(ARRAY['baseline','A','B','C']) LOOP
   x:=CASE k WHEN 'baseline' THEN '20' WHEN 'A' THEN '20.01' WHEN 'B' THEN '20.02' ELSE '20.03' END;
   payload:=format('{"geometry":{"coordinates":[%s,64],"type":"Point"},"properties":{"revision":"%s"}}',x,k);
   rec:=jsonb_build_array(jsonb_build_object('source',src,'source_id','A','attributes',payload::jsonb->'properties',
    'geometry',payload::jsonb->'geometry','content_hash',encode(sha256(convert_to(payload,'UTF8')),'hex')));
   SELECT scan_id,poll_run_id INTO s,r FROM public.skogskoll_start_scan(src,1,1,
     CASE WHEN k='baseline' THEN 'baseline' ELSE 'incremental' END,md);
   PERFORM public.skogskoll_commit_page(s,0,0,1,1,rec,'["A"]'::jsonb,now());
   SELECT id INTO STRICT h FROM public.source_observation_history WHERE poll_run_id=r AND source_id='A';
   PERFORM public.skogskoll_finish_scan(s);
   snap:=public.skogskoll_register_snapshot(s,md||jsonb_build_object('snapshot_id','skogskoll-worker:'||r||':'||s,
     'run_id',r,'source',src,'captured_at',(SELECT completed_at FROM public.scan_sessions WHERE id=s),
     'status','complete','comparability_key','fixture'));
   IF k<>'baseline' THEN INSERT INTO fixture_multi.candidates VALUES(k,snap,h); END IF;
 END LOOP;
END $setup$;
INSERT INTO auth.users VALUES ('00000000-0000-4000-8000-000000000101'),('00000000-0000-4000-8000-000000000102');
INSERT INTO public.watch_areas(id,user_id,name,geom,radius_m,created_at) VALUES
 ('00000000-0000-4000-8000-000000000111','00000000-0000-4000-8000-000000000101','Alice synthetic',ST_SetSRID(ST_Point(20,64),4326),3000,now()-interval '1 day'),
 ('00000000-0000-4000-8000-000000000112','00000000-0000-4000-8000-000000000102','Bob synthetic',ST_MakeEnvelope(19.9,63.9,20.1,64.1,4326),NULL,now()-interval '1 day');
-- Serialize writers on a single head; idempotency is exact request+expected+candidate.
CREATE FUNCTION fixture_multi.publish(p_request text,p_expected integer,p_candidate text) RETURNS text
LANGUAGE plpgsql SET search_path=pg_catalog,public,fixture_multi AS $$
DECLARE v integer; e fixture_multi.events%ROWTYPE;
BEGIN
 IF current_setting('transaction_isolation')<>'read committed' OR p_request IS NULL
 OR p_expected IS NULL OR p_expected<0 OR p_candidate IS NULL THEN RAISE EXCEPTION 'invalid fixture request'; END IF;
 SELECT revision INTO STRICT v FROM fixture_multi.head WHERE id=1 FOR UPDATE;
 SELECT * INTO e FROM fixture_multi.events WHERE request_id=p_request;
 IF FOUND THEN
   IF e.expected_revision=p_expected AND e.candidate=p_candidate THEN RETURN 'REPLAY'; END IF;
   RETURN 'CONFLICT';
 END IF;
 IF v<>p_expected THEN RETURN 'STALE'; END IF;
 IF EXISTS(SELECT 1 FROM fixture_multi.events WHERE candidate=p_candidate) THEN RETURN 'CONFLICT'; END IF;
 IF NOT EXISTS(SELECT 1 FROM fixture_multi.candidates c JOIN public.snapshot_envelopes s ON s.snapshot_id=c.snapshot_id
  JOIN public.scan_sessions sc ON sc.id=s.scan_session_id
  JOIN public.source_observation_history h ON h.id=c.history_id AND h.poll_run_id=s.run_id AND h.source=s.source
  JOIN public.scan_seen_ids seen ON seen.scan_id=sc.id AND seen.source_id=h.source_id
  WHERE c.key=p_candidate AND s.source='synthetic:v1-multi' AND s.status='complete'
    AND sc.status='complete' AND sc.source_count=1 AND h.geom IS NOT NULL AND ST_SRID(h.geom)=4326)
 THEN RETURN 'INVALID'; END IF;
 INSERT INTO fixture_multi.events VALUES(p_request,p_expected,v+1,p_candidate);
 UPDATE fixture_multi.head SET revision=v+1 WHERE id=1;
 RETURN 'APPLIED';
END $$;
-- Read-time policy locks: rights then area. At READ COMMITTED, a reader
-- waiting for a committed revoke rechecks the row. This is not a network
-- response linearization guarantee and never serves a saved authorization.
CREATE FUNCTION fixture_multi.read_latest(p_area uuid) RETURNS text
LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,public,fixture_multi AS $$
DECLARE allowed boolean; a public.watch_areas%ROWTYPE; event text;
BEGIN
 IF auth.uid() IS NULL OR current_setting('transaction_isolation')<>'read committed' THEN RETURN NULL; END IF;
 SELECT approved INTO STRICT allowed FROM fixture_multi.rights WHERE id=1 FOR SHARE;
 IF NOT allowed THEN RETURN NULL; END IF;
 SELECT * INTO a FROM public.watch_areas WHERE id=p_area AND user_id=auth.uid() FOR SHARE;
 IF NOT FOUND OR NOT a.enabled THEN RETURN NULL; END IF;
 SELECT e.request_id INTO event FROM fixture_multi.head hd JOIN fixture_multi.events e ON e.revision=hd.revision
 JOIN fixture_multi.candidates c ON c.key=e.candidate
 JOIN public.snapshot_envelopes s ON s.snapshot_id=c.snapshot_id
 JOIN public.source_observation_history h ON h.id=c.history_id AND h.poll_run_id=s.run_id
 WHERE hd.id=1 AND s.status='complete' AND s.customer_visibility='approved'
 AND ((a.radius_m IS NOT NULL AND ST_DWithin(h.geom::geography,a.geom::geography,a.radius_m))
 OR (a.radius_m IS NULL AND ST_Intersects(h.geom,a.geom)));
 RETURN event;
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA fixture_multi FROM PUBLIC,anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA fixture_multi FROM PUBLIC,anon,authenticated,service_role;
GRANT USAGE ON SCHEMA fixture_multi TO authenticated;
GRANT EXECUTE ON FUNCTION fixture_multi.read_latest(uuid) TO authenticated;
COMMIT;
