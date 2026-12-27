# LST-P1c.0b — bounded local synthetic pipe and parser process

2026-12-27. [#2555](https://github.com/dahlinrobert-lgtm/Skog/pull/2555) verified merged at `6631e640b5f9459897637ea0640a94c8c542ceb6`; [D1.4](LANSSTYRELSEN_DIARY_DELTA_D1_4_2026-12-27.md) remains a separate storage experiment. **Local Linux synthetic process rehearsal PASS; real retrieval, custody, content QA and production HOLD.** No source requests, actual historical object bytes, private account/storage, contact, cloud resource, workflows or production changes.

## Purpose and rights (unchanged)

Re-read [exact P1c.0a purpose and draft](LANSSTYRELSEN_NATURE_P1C0A_RIGHTS_AND_SYNTHETIC_DECODE_2026-12-27.md), [layer rights review](source-rights-reviews/2026-11-29-life2taiga.md) blob `51df4d8d178deb63724a91b2ff779f6a57c45fc7`, [diary clarification](LANSSTYRELSEN_DIARY_REUSE_CLARIFICATION_2026-12-07.md) blob `32ef65e4e25b9502a4a2edd07b119829caba5260`, [fixed P1c plan](LANSSTYRELSEN_NATURE_P1C_SAMPLE_PREFLIGHT_V1.json) blob `ec62f2d2601b28f4b29ee7cdef9cd83ab346a630`. No new documented permission. Life2Taiga exact external layer 13 WP_2_Restoration_measures: coordination/contact is not proven rights ownership or permission; specific historical preservation, separate content QA, sensitive nature/person data, retention and downstream rights unresolved. Diary historical response is different scope, not transferable.

Owner decision still requested for just the [unsent written clarification](LANSSTYRELSEN_NATURE_P1C0A_RIGHTS_AND_SYNTHETIC_DECODE_2026-12-27.md#2-narrow-rights-clarification-draft-only--not-sent), to the historically documented project contact `life2taiga@lansstyrelsen.se` (current contact not independently reverified here). No message sent; prior preservation consent for 27 reports does not cover this object or contact. No original, IDs, geometries, attachments or private data in proposed message. If approved, verify recipient/current contact and send only approved scope; wait for written evidence, no broadened request on ambiguity. Not a new legal assessment.

Candidate A remains metadata only: run 46498673318, historical commit 21eee9bcdf66349c93efbe74cced819d019959ae, current.json.gz, advertised 360207 bytes, Git blob 722061b63e5605a897a0d9507b4ef45e4b6f4ac8. Artificial fixture of same length has intentionally different hashes; candidate B diary remains separate 7990770 bytes, no authorization.

## Local process design

[Module](../scripts/lansstyrelsen_p1c0b_process_rehearsal.py), [tests](../tests/test_lansstyrelsen_p1c0b_process_rehearsal.py). Unchanged P1c.0a exact synthetic gzip and canonical base64 pins/strict parser. Fixed scenario selector only, no caller content/URL/path/command/credentials. A separate local Python process with a minimal environment, fixed module, process group, stdin/stdout pipes, stderr discarded; child applies limits before input reads (interpreter/import startup is outside child limits). Parent controls nonblocking writes/reads with one child attempt, no fallback. Parent sender max 480277 bytes (480276 exact expected base64 plus one intentional oversized sentinel); child reads at most that bound and rejects nonexact shape/identity, including altered bytes of same length. This is measured **local pipe bytes**, not wire/network/HTTP/base64 JSON overhead or remote cancellation. No real data parser or file serialization.

Child verifies compressed SHA256/Git SHA1, exact decoded SHA256 and length, strict synthetic frame (3 invented features, 1 null geometry); gzip output limit remains 16 MiB. Parent compares full exact canonical aggregate receipt (not just JSON or prefix), requires zero exit and entire input written; output cap 2048 bytes plus one sentinel then kill/reap; no raw output returned. Even valid report always HOLD and all authority flags false. Failure codes below are rehearsal observations, not evidence of source completeness. No ambient account credentials passed; no OS sandbox/network denial or hostile child isolation demonstrated.

| Control | Implemented local probe |
|---|---|
| Address space | hard RLIMIT_AS 256 MiB; 512 MiB allocation rejected |
| CPU | hard RLIMIT_CPU normal 4 s; artificial busy loop uses 1 s and SIGKILL |
| Individual file | hard RLIMIT_FSIZE normal 1 MiB; artificial anonymous file probe uses 1 KiB, 2048-byte write stops at 1024, next write EFBIG |
| Parent deadline | monotonic deadline 8 s, artificial stall 0.75 s, process group SIGKILL |
| Response | 2048 retained bytes + one sentinel; oversized reply HOLD |
| Request | one fixed child, no retries; 480276 valid input, one-byte oversized challenge |

These are limits for the trusted local child/pipe path, not a hard aggregate memory/disk quota, hard end-to-end startup/kill/join time, external transfer quota, remote process termination, Windows equivalence, or storage custody. Parent fixture generation is outside child resource limits. No network calls in code, not an OS-enforced network deny policy. Anonymous synthetic file only for file limit probe; no source payload saved.

## Measured local process results

Python 3.12.16 Linux, one executable fixed-scenario run followed by regression tests. All attempts one child each. Response count includes newline. Exit for overflow may be zero or signal depending on scheduling; observed -9. No real data.

| Scenario | Result | Input bytes | Reply bytes | Exit |
|---|---|---:|---:|---:|
| Exact synthetic | SYNTHETIC_PASS | 480276 | 427 | 0 |
| Truncated | ENVELOPE_HOLD | 480272 | 54 | 0 |
| Overlong | ENVELOPE_HOLD | 480277 | 54 | 0 |
| Same-size mutation | ENVELOPE_HOLD | 480276 | 54 | 0 |
| Artificial high expansion | DECODE_CAP_HOLD | 480276 | 56 | 0 |
| Duplicate JSON key | JSON_HOLD | 480276 | 50 | 0 |
| Memory probe | MEMORY_LIMIT | 480276 | 58 | 0 |
| CPU probe | EXIT_HOLD | 480276 | 0 | -9 |
| File limit | FILE_LIMIT | 480276 | 51 | 0 |
| Stall | DEADLINE_HOLD | 480276 | 0 | -9 |
| Overresponse | RESPONSE_CAP_HOLD | 480276 | 2049 | -9 |
| Partial receipt | RECEIPT_HOLD | 480276 | 26 | 0 |
| Wrong authority receipt | RECEIPT_HOLD | 480276 | 426 | 0 |
| Exact receipt then failure | EXIT_HOLD | 480276 | 427 | 17 |

14 new tests (14 scenarios and invalid interface tests, two receipt cases in one test) +215 unchanged regressions =229/229 local PASS; compileall PASS. 34 existing code/test blobs checked exact against starting main. No hosted CI or real route result.

## Route remaining gates

| Gate | Local synthetic | Real A |
|---|---|---|
| Exact bytes/pins, reject mutation | PASS for invented data | HOLD, historical metadata only |
| Application gzip/JSON and child limits | PASS for Linux test | HOLD, real schema/private environment unknown |
| Bounded request/response/no retry | PASS for local pipe only | HOLD, provider contract has no hard wire/time/retry guarantee |
| Exact attached immutable version | Not a provider operation | HOLD |
| Private create-only destination + independent readback | Not tested | HOLD |
| Rights, privacy, retention, owner authority | Not a technical result | HOLD |

Next **P1c.0c** after merge, only documentary route/receipt budget and owner decision or separately authorized synthetic provider/owner-local qualification, no real payload; require hard provider/time/bytes controls and destination/privacy/retention evidence before proposing a distinct identity-only A grant. A subsequent actual content QA needs separate approval even after identity. D2.5b remains unscored pending independent reviewer; D1.4b conditional for authenticated anchor and retention/concurrency. C1c/P1c/P1d/DERIVATIVE-C/RELEASE-D HOLD, source/data overview unchanged. No source authorization claimed.
