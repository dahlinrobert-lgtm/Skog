# G2a.1a4 — AIV candidate request review and local socket/TLS custody

Date: 2026-12-28. Reviewed main: `9d1a8d4b9842ff4708430014d15b3e23c1c17ebf`.
#2577 merged. See [G2a.1a3](LANSSTYRELSEN_AIV_METADATA_G2A_1A3_2026-12-28.md) and its historical source evidence chain.
Decision: **LOCAL_READINESS_PASS / live acquisition HOLD**. Not a source availability or release decision.

## Exact proposed scope for a later separately authorized metadata session

Historical evidence (2026-11-02) identifies HTTPS host `ext-geodata-acc.lansstyrelsen.se`, path
`/arcgis/rest/services/atgarderivatten/lst_aiv_read/MapServer`. Exactly these four GET targets in order:
root, /0, /1, /2, each with only `?f=json`. No authentication, redirect, retry, fallback,
query/count/feature/geometry/attachment request, other host or dataset. Request bytes (HTTP/1.1,
Host, Accept application/json, Accept-Encoding identity, Connection close) are fixed and hashed for
review, not an authorized request. Stop at first unexpected response or other boundary failure.
Proposed session ceilings: four attempts, 4 KiB header per response, 256 KiB body per response,
1 MiB aggregate body, 60 seconds shared deadline; at most one reject sentinel per read boundary,
not a claim about TLS record/wire bytes. No extra deliberate spend, storage creation or credentials.
Historical access and attribution-based reuse evidence are conditional; current method/rights and
actual origin have not been independently established in this step. No production/customer use.

## Offline evidence

- Real POSIX AF_UNIX socketpair, disposable self-signed .invalid cert and fixture CA, hostname
  checking and ALPN HTTP/1.1; only invented responses and actual synthetic Host transmitted.
  No external listener, connect, DNS, system trust read or live dialer. TLS close_notify required.
- Actual monotonic shared deadline for TLS/read/write/join, including real header/body stalls
  and paced multi-exchange timeout; stop and bounded worker join. Abrupt TLS ending HOLD.
  Cleanup can extend beyond deadline; no OS hard preemption of initialization, fsync, JSON,
  subprocess certificate generation or worker cleanup. No malicious-peer resource upper bound.
- Strict HTTP/1.1 status/framing, exact Content-Length, no compression/chunking/redirect/cookie,
  duplicates or unknown headers rejected; Date, Server, Cache-Control, Expires, Last-Modified,
  ETag, Vary accepted once and values discarded. These are not authentication evidence.
  Prior deliberately narrow schema still rejects unknown/extra fields; normal provider responses
  may HOLD. No real field inventory, stable linkage ID or geometry quality proved.
- Trusted disposable directory only, create-only one-shot grant, staged exact invented response
  bytes and hashes, full readback before directory promotion, best-effort quarantine on
  post-rename deadline/sync failure, no receipt on HOLD. Directory name alone cannot authorize
  use. No crash recovery claim or hostile concurrent filesystem guarantee.
- 11 added test methods PASS on Python 3.12.16 / OpenSSL 3.5.10 POSIX; 223 diary + 69 nature +
  54 Länsstyrelsen = 346 local targeted methods PASS. Final rollback change: rerun 11/11 PASS.
  53 earlier script/test blobs match exact reviewed main. Not full CI or production acceptance.

## Remaining gate and next steps

G2a.1a4b: select one execution environment and one existing private destination before preparing
an exact live adapter (separate review). Current sandbox does not have approved route to source.
Do not attempt an alternate route to bypass it. Suggest owner-local private machine or a separately
approved supported isolated environment, not employer credentials/PC by assumption. Verify actual
route and system trust policy, no proxy/redirect/fallback, cancellation and aggregate limits across
DNS/TLS, actual exit/cleanup, scope/time/cost, method/terms and explicit owner decision.
Suggested original custody: a private ZIP with unchanged four response bodies and manifest
(size/SHA-256 per response, fixed URL, time, grant, complete/partial state), create-only, exact
version re-read and hash check; existing private ChatGPT Library or owner-local private directory
only if selected and verified. Do not write to GitHub or public/shared storage. Noncomplete sets
remain quarantined, no inferred deletions. Public repo may only receive sanitized receipts.
No selection or transfer has been made; no actual private storage proof. A live adapter is not
present in this PR. No new resources or costs authorized.

G2a.1b: separate explicit permission for exact one-shot source contact only when the above
conditions are satisfied. If route/rights/destination unknown, HOLD; work on independent G2c
snapshot design offline (source identity, versioned provenance, geospatial quality, uncertain
linkage, no false deletions). G3/G4 production and user-facing geocoding HOLD until independent
real evidence. Diary access D2.2e.2, title review D2.5 and Life2Taiga remain separate.
