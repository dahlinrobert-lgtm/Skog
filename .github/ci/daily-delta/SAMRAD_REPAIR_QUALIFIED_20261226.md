# PM-033 — retained Samråd repair rebuild qualification (2026-12-26)

Status: hosted rebuild PASS; production correction REVIEW/HOLD. Retire only the owner-approved one-shot dispatch workflow. Preserve the inert candidate, scripts, ordinary checks, original archives and run history.

## Evidence

- Run [51869386779](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51869386779), attempt 1, job 160362650938: 13/13 steps success; 2026-12-26 00:14:43–00:15:17 UTC. Run head b3b12feecad9af3933107e60257107d96eb80b98. Pinned main dd00f3d73b444cb213cbd94b851ac85ad3615234; protected history c317e0c953b3cc877ea6b668e19b912c1d47a4bb; retained pair PR #737 head c99d16d8805956e1b975a534235f111be5f8b2f5.
- Existing original baseline: 44 archives, 20 eligible Samråd and one planned run. Candidate: 45 exact archives, 21 eligible Samråd and one planned run (24 legacy originals retained, not promoted). Two independent executions of the candidate in the hosted job produced equal output; schema accepted. Dependencies shapely 2.2.0, pyproj 3.8.0, jsonschema 4.26.0.
- Artifact 17881181815, 43,580 bytes; independently read back exact two entries (bundle 661,668 bytes, receipt 2,461 bytes). ZIP SHA-256 `29f6910d625de83710bc148a1529aee9cf1240139d24eb7c6ea9c634941bd6f6`. Bundle SHA-256 `930a333529ac846323dca08d94dc0eb8d31e83d315190ffd7ab61a65d6f0b7fd`; Git blob `a9e0305a33a979a2335246e72318576fbd40c3ca`. Independently validated against the existing exact schema and validator, and compared to retained main bundle.
- 185 canonical events, 206 observations, 206 evidence entries, 164 chains and 8 relationships preserved. Exactly 21 Samråd events change only last_observed_at (December 2 to December 23) and geometry_ref (same feature identity, newer original); no planned event changes. Fifteen historical Samråd source-run receipts (December 3–23) now represented. No new source harvest, no source totals reconciliation, no claim of uninterrupted daily acquisition.

## Correction and hold

Draft [#2367](https://github.com/dahlinrobert-lgtm/Skog/pull/2367), head `1a351515d1114bd46d2ba9e9e70d3502214f4e4c`, preserves the verified bundle blob beyond artifact expiry. Exactly five data paths: missing December 23 gzip, latest JSON/manifest pair and both equal derived bundle copies. All 45 original objects verified in candidate tree. No data paths changed by this closeout.

Open overlapping PRs #737 (five paths), #1169 and #634 (derived copies) require a preservation audit and owner review before #2367 is ready. Do not close old PRs, delete branches, merge the draft or activate collection automatically. Recheck fresh main, pinned inputs, old archive evidence and ordinary CI before any production correction. Regional metadata readiness remains HOLD after timeout; no new source calls, private access, permissions, schedule or production archive mutation authorized by this closeout.
