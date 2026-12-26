# PM-033 – restore real Skogsstyrelsen acquisition (2026-12-26)

**Status: HOLD for live acquisition.** The owner asked to prioritise access and daily observations after #2398. The archive/Journaling work is not a substitute for source access. This PR stages an owner-local, read-only metadata probe, not a workflow, a production restart, or a full data download. No live source request was made while preparing it.

## Existing evidence and alternative routes

- [11 Dec network probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/48861086219): GitHub and the owner's private Windows host resolved the same address; GitHub TCP/TLS timed out, Windows TLS/REST 200 and ZIP range 206 worked. Cause not proven. The 12 Dec owner-local original ZIP backup has verified CRC/SQLite and independent owner readback: planned 72,534,184 bytes / 134,807 objects; completed 2,690,834,814 bytes / 1,385,498 objects ([source status](SKOGSKOLL_SOURCE_STATUS.md)). No claim of present access or REST parity.
- [Regional readiness one-shot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51864007725) failed; [#2356](https://github.com/dahlinrobert-lgtm/Skog/pull/2356) records timeout and retirement. [#2398](https://github.com/dahlinrobert-lgtm/Skog/pull/2398) retired the qualified Samråd identity-metadata one-shot, not source access. Do not retry these hosted runs.
- [Official geodata](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/) and [downloads](https://www.skogsstyrelsen.se/e-tjanster-och-kartor/karttjanster/geodatatjanster/ladda-ner-geodata/) document ZIP, REST, WMS and raster FTP. ATOM is delivery metadata, not objects; direct ZIP and REST share a hostname. WMS is not a complete feature-history substitute. No independent daily mirror has been verified. [Samråd product description](https://www.skogsstyrelsen.se/globalassets/sjalvservice/karttjanster/geodatatjanster/produktbeskrivningar/samrad---produktbeskrivning.pdf) describes nightly updates.
- [Official operational notice](https://www.skogsstyrelsen.se/om-webbplatsen/driftinformation/) describes country-dependent access restrictions at certain times and night maintenance 03–06. This is a plausible explanation, not proof of the GitHub failure. Request an approved machine-to-machine delivery path; do not evade restrictions or alter identity/IP to bypass a rejection.
- Planned/completed national full ZIPs together were 2.76 GB compressed on 12 Dec; daily full copies would be about 1.01 TB/year at constant size, before Samråd. Use retained originals, versioned feature changes, deduplicated geometry and an observation ledger; only consider changed-file download when validators and supplier semantics are qualified. Never fabricate missing days or infer harvesting solely from disappearance.

## Step 3 – fresh private Windows access observation (owner decision)

Run only after merge, green applicable ordinary checks, exact script readback and separate permission for one manual run. Use the private home PC/network (not employer equipment, VPN, proxy, GitHub hosted, or a private-data path). Python standard library only, no install/admin/account/credentials, no new cloud resources. From the already updated repository checkout, verify the released script digest first:

```powershell
Get-FileHash -Algorithm SHA256 .\scripts\skogsstyrelsen_local_access_probe.py
```

Expected SHA-256 (UTF-8 LF bytes): `adcbc2dce300facc415e63e87fb1d2daea5d77fbbf37c3d368aa8d2865c562b8`. If checkout line-ending conversion or any other difference changes the digest, STOP and ask for the exact reviewed script; do not edit it or skip the check. Once the owner has explicitly approved the one-shot:

```powershell
py -3.12 -B .\scripts\skogsstyrelsen_local_access_probe.py --confirm-metadata-only
```

One GET each, at most eight requests, fixed official HTTPS host. Three ATOM feed metadata requests, Samråd MapServer service metadata (expected layer IDs 0/1/2), planned exact REST layer 0, completed exact REST layer 1, known planned/completed ZIP Range 0–0 **headers only**. Never follow redirects, discover/follow other links, query features, use external IP/DNS reflectors, read a ZIP response body, persist any body, access OneDrive/Azure, or schedule a task. At most 256 KiB + one overflow-detection byte per metadata response; TLS validated; 8 s socket timeout and parent process 100 s timeout. Stop further requests after shared-host connect failure, or 401/403/429; no retries. No private IP/paths/usernames in structured output. Feed evidence may omit relative links or links to subordinate feeds by design; filenames only from exact same-host HTTPS ZIP links matching the known directory. An ATOM PASS with zero direct ZIP links is not confirmation of a ZIP URL. No header result proves a valid ZIP or complete features. A server may send bytes even when no ZIP response body is read; the client closes without reading it.

Return only final JSON in chat (or say the script stopped). PASS_METADATA_ONLY = all eight route metadata shapes/headers accepted, not collection qualification. HOLD includes failed/unattempted routes. Do not retry automatically. A new approved download or source query needs separate scope and dates. No observation is committed by this probe.

## Next gates towards daily production, not new synthetic workflow layers

1. Interpret owner-local result by route, prioritize an actual small approved Samråd delivery if access succeeds, then validate schema (point/line/polygon, scoped UUID, CRS), completeness and archive receipt. Resolve feed discovery from official metadata if no direct link is found; no guessing filenames. If access fails, hold and obtain provider guidance. Never call the planned/completed 2.69 GB ZIP download automatically.
2. Ask Skogsstyrelsen geodata support (official contact on geodata page; phone 010-172 10 00) about supported automation from Sweden, permitted egress, stable mirror/delivery, ATOM update semantics/conditional requests, and recommended national/regional query cadence. Ask Nationellt skogsdatalabb whether an authorised delivery alternative exists. No email/contact sent by this PR.
3. Evaluate approved Sweden-hosted acquisition separately (Azure region, cost, network policy and identity; no provisioning before approval). Use fixed approved endpoints and provider-approved access; no geographic restriction bypass. Compare private local observations to hosted prior evidence.
4. First actual complete observation from each dataset only with separately agreed scope; validate and preserve exact acquisition receipt, source date distinct from observed date. Use existing protected archive and journal controls and already measured delta/checkpoint architecture. No overwrite/delete/force push or backdated observations. Do not restart regional scheduled runs or enable Samråd production custody until live access and producer handoff/canary are qualified. Prior production gate protections remain.
5. Qualify recurring scheduled daily observations, freshness and gaps by source; alert on missing days, preserve original baseline, monitor bytes/time/cost, estimate monthly/annual storage from measured changes rather than invented savings. Reassess independent route if necessary.

Preparation verification only: Python CLI denies requests without confirmation; offline checks for ATOM/JSON shape, unsafe XML/duplicate keys, no ZIP-body read, stop on connect failure passed. No external service, Windows runtime, or real metadata response verified. Isolated unique files intentionally avoid central AI_HANDOVER conflicts; this document is the handoff for this gate.
