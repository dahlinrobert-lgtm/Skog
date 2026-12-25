# PM-033 — completed checkpoint replay qualified; regional restart HOLD

Owner-approved one-shot #2351 merged at
03b3c766d2cd8b735778b1720c957bb18475a5e3. Verified public run
51863141630, workflow 468548884, job 160342581210, main, workflow_dispatch,
attempt 1, success, 2026-12-25 23:18:11–23:18:24 UTC (Dec 26 00:18 CET).
Seven job steps succeeded. Retrieved job log shows correct main checkout and
archive 501b7e115bed2cefdc765f8a4518ee6a11a6114e; structured PASS:

```json
{"archive_ref":"501b7e115bed2cefdc765f8a4518ee6a11a6114e","features_per_observation":1631,"full_feature_map_parity":true,"latest_reader_parity":true,"no_change_deltas":2,"observations":3,"reader_blob":"84598586c2ed04faeb4d75b8462f63afdb23d054","source_completeness_claim":false,"status":"PASS"}
```

All three exact compressed blobs were read via Git and checked for expected
size/identity, strict links, scope and full canonical map parity using the
pinned existing reader. No fallback from the latest. Replay step about
3 seconds per log timestamps; total run wall interval 13 seconds.
One matching run observed within latest 100 repository runs; not a claim
of lifetime run census. Retire only the active manual workflow;
retain template, tests, run history, all protected archive objects.
No new replay, no historic replacement, no actual storage reduction.
Qualification is limited to this one 1,631-feature full checkpoint and
two no-change deltas. Nonzero complete-state replay / whole history,
national coverage and source completeness are not qualified.

## Next gate: exact regional layer metadata only

Regional workflow monitor.yml is still manual-only and source network
readiness HOLD. The prior Dec 12 run failed with connection timeout; do not
assume this still applies today. Current production endpoints read from
scripts/monitor.py (blob 3ed59ffd3ab3f351ed45d682cb2a72833e005292)
and scripts/snapshot_completed.py (blob 509081de6db396ba733a7157e438517cbb38a2fa).
The two layer-only metadata paths (no /query) target the same host and
exact layer IDs as the collectors. Existing broad network diagnostic also
uses external reflectors, ZIP/XML and other network calls; do not invoke
it under a narrow approval.

New inert probe candidate: one GET per exact layer, standard library direct
HTTPS with certificate/hostname verification, no proxy/redirect/retry,
no authentication, request f=json only. At most 128 KiB + one limit byte
of metadata per response; no metadata body persisted or printed. Report
only layer label, status, expected ID, HTTP code, stage, byte count and elapsed
time. Strict metadata check expects polygon Feature Layer, exact layer ID,
query capability, no error, no duplicate JSON fields. HTTP 200 alone does
not pass. DNS/TLS/timeout/HTTP failures remain HOLD; no source queries.
Connection timeout 8s per blocking operation, workflow command timeout 45s
(+2s kill grace), hosted job max 3 min. The OS resolver can internally retry;
no application retry. The runner is not an egress sandbox.

Five local fake-transport tests PASS, compilation PASS. No live provider
request in this PR. Workflow candidate deliberately outside .github/workflows.
Proposed separate owner approval for one dispatch after separate activation
PR, main content/pin/source endpoint/preflight recheck, attempt 1, standard
ubuntu-24.04, read-only contents, no dependency install, no private data,
no new resource, no artifact, no source query, no archival or production
write. No separate reflector, CDSE, full download, or retry. If both layer
metadata pass, treat as evidence for exact-layer reachability at time of
probe only, not a complete collection. If either fails stop; diagnose using
its stage, no retry without approval. Allow full regional source canary
only after separately approved source scope, dependent CDSE access,
custody/receipt and quota gates. Samråd protected-writer qualification
remains independent; no change to its existing schedules or sources here.

Reproduce offline tests from repo root:
```sh
python -m unittest discover -s .github/ci/daily-delta -p test_regional_metadata_probe.py -v
```
