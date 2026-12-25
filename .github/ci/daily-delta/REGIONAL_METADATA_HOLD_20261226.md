# PM-033 — regional exact-layer metadata readiness HOLD

## Verified hosted evidence

#2353 activation merged; approved run 51864007725, workflow 468555150,
job 160345326565, manual main attempt 1, failed, run head
ad2cddec6b194cc081dba1e3b2e1f092f4e55b8e, 2026-12-25
23:25:47–23:26:14 UTC (Dec 26 00:25:47–00:26:14 CET).
Checkout and Git HEAD verification succeeded. Probe exited 1 as intended
for HOLD; log was retrieved independently. Structured log:

```json
{"layers":[{"elapsed_ms":10406,"expected_layer_id":0,"http_status":null,"layer":"planned","metadata_bytes":0,"reason":"timeout","stage":"connect","status":"HOLD"},{"elapsed_ms":8197,"expected_layer_id":1,"http_status":null,"layer":"completed","metadata_bytes":0,"reason":"timeout","stage":"connect","status":"HOLD"}],"metadata_only":true,"source_completeness_claim":false,"source_query_or_collection":false,"status":"HOLD"}
```

Both layer attempts failed inside HTTPSConnection.connect() before an HTTP
response, not in parsing layer metadata, geometry, feature count or archive
logic. Connection stage combines name resolution/TCP/TLS; timeout subtype
is not resolved further by this report. Cannot conclude intentional
blocking, general source outage, nationwide accessibility, or invalid
layer IDs. Elapsed duration may exceed per-socket timeout due to resolver/
multiple addresses; no application retry. No metadata received or persisted;
no source queries, collection, archive writes or new production receipts.
Observed one matching run in latest 100 repository runs, not lifetime census.
Archives unchanged. Prior Dec 12 regional ConnectTimeout still consistent.
Do not rerun hosted test or raise timeouts as a blind workaround.

Remove only the manual workflow introduced by #2353; retain its inert
template, exact probe, tests, historical run and archive. Regional monitor.yml
remains manual-only and HOLD, existing code and secret/rights untouched. No
automated schedule activation or production receipt promotion.

## Next actionable decision: independent owner workstation observation

The same exact probe, already reviewed and tested, can be run once from the
owner's private workstation on an ordinary authorized network (not an employer
network, proxy, VPN, access-control workaround, credential or another
unapproved environment). This compares two ordinary environments; it cannot
justify bypassing an intentional source restriction. If source policy or
permission is uncertain, stop and clarify with the source owner. Do not fetch
the source until the owner explicitly approves this separate local observation.
No Python installation, credentials, private file reads or new resources
needed; if existing Python is unavailable, stop.

Pinned script at run revision:
https://github.com/dahlinrobert-lgtm/Skog/blob/ad2cddec6b194cc081dba1e3b2e1f092f4e55b8e/.github/ci/daily-delta/regional_metadata_probe.py

Git blob: a8f8065fd7c54f730de990cc4dfe0a909d052e72
SHA-256 of exact file bytes:
71f3da3ccda593fbc32712f8477ee5995fd99d51d092168d9d84ebdf705315c8

After explicit local consent, download only that exact public GitHub script
to a new empty personal temporary directory, verify SHA-256, then run
once using already installed Python 3.12 with isolated interpreter mode.
Bound process to 45 seconds plus at most 2 seconds shutdown; no repeat.
Two existing HTTPS layer metadata GETs at most, bounded response size,
no /query, no ZIP, XML, CDSE, DNS reflector, proxy, credential, upload,
source body persistence or other provider call. The same script prints
only a compact status report. Return that JSON, or report a timeout/stop.
Do not share network identities, credentials, local paths or raw responses.
If the script hash does not match, refuse execution.

Comparison rule:
- Both PASS locally: time-specific evidence of metadata reachability
  from that environment only. No automated integration or source collection
  until normal access is confirmed and the owner separately approves a
  minimal canary; hosted collector remains HOLD.
- Both HOLD: stop repeating; diagnose source-facing availability with
  provider documentation or authorized support, as separately approved.
- Mixed result or missing report: HOLD; inspect exact reason without
  retry or interpreting absence as no-change.
- Owner not on private computer: defer the live observation; work on
  Samråd independent durable archive admission, existing public archive
  gap census and metadata-only automation/receipt design without calling
  the blocked endpoint. Samråd daily schedule and protected-writer
  activation remain separate; no implicit grant of production rights.

The date gaps remain unknown observations. Do not fill them synthetically.
The completed checkpoint replay qualification is unaffected. Actual national
twice-monthly manifest and independently authorized ZIP collection are
distinct from daily regional snapshots and do not fill regional date gaps.
