# PM-033 — retained daily coverage and restart gate

After #2345 (merged at 3de89e5c2fc056a0fc6cf6b7d26fc0d51f1479d7), inspect the
actual retained public archive tree metadata, not synthetic cadence data.
Regional branch: 501b7e115bed2cefdc765f8a4518ee6a11a6114e; Samråd protected
seed: c317e0c953b3cc877ea6b668e19b912c1d47a4bb. Both recursive tree responses
were non-truncated. Count only paths dated through the last closed Swedish
calendar day, 2026-12-24, using Europe/Stockholm (including DST).
This is a regional/pilot archive census, not national coverage or proof of
source completeness, successful jobs, delta-chain replay or change absence.

| Stream | Paths | Days observed / elapsed from first path | Internal missing days | Trailing missing days | Last local date |
|---|---:|---:|---:|---:|---|
| Planned | 459 | 40 / 62 | 8 | 14 | Dec 10 |
| Completed | 458 | 40 / 62 | 8 | 14 | Dec 10 |
| Samråd | 45 | 35 / 53 | 17 | 1 | Dec 23 |

Common window Nov 2–Dec 24: all three have a retained path on 27 of 53 days.
Missing days are unknown observations, never zero-change observations.
The full date lists and path-byte totals are in daily-coverage-results.json.
Archive filenames are timestamp evidence only; not verified complete snapshots.
Samråd seed is not yet a production writer; newer evidence could exist elsewhere.
Regional workflow remains manual-only, confirmation required. Run
48995386332 on Dec 12 failed (previous source ConnectTimeout evidence);
do not infer the network remains unreachable today or blindly repeat that run.
The separate national workflow does not fill the regional gaps.
Samråd existing collect-samrad.yml has a daily 06:27 UTC schedule and a
rebuildable review branch; a schedule does not prove durable observation.

## Reproduce locally without new source requests

Supply exact nontruncated Git tree JSON for both pinned refs from the already
authorized repository. Do not fetch a forestry source. No payload data needed.
From this directory:
```sh
python daily_coverage.py --regional regional-tree.json --samrad samrad-tree.json \
  --regional-ref 501b7e115bed2cefdc765f8a4518ee6a11a6114e \
  --samrad-ref c317e0c953b3cc877ea6b668e19b912c1d47a4bb \
  --closed-day-cutoff 2026-12-24
python -m unittest discover -s . -p test_daily_coverage.py -v
```
Five local tests and compilation passed. The script validates expected refs,
nontruncated listing, dated path shape, regular blob metadata and duplicates;
it does not authenticate a locally supplied JSON tree or read blob contents.
The compact report is sufficient for review; do not duplicate source blobs
or the entire Git tree inventory in this PR.

## Next operational order

1. Recover gaps only where an independently verifiable archived original
   exists. Preserve timestamps; no invented historic observations. Rank
   continuous capture above further storage experimentation.
2. Complete existing completed-harvest reader qualification using the
   6,217,018-byte checkpoint at
   data/snapshots/completed_20261024T220425Z.geojson.gz
   (Git blob 38f425bdb7b05c20480bbe9a3db9fa1d027f7303)
   and the two already identified successor deltas. Connector readback
   was unavailable in #2345. A separately owner-approved, capped hosted
   Git-only replay of the exact archived originals is a possible route;
   no forestry calls, production writes or schedule changes. Validate
   pinned bytes, checkpoint format, strict delta sequence and independently
   computed feature-map parity. Do not treat delta-file byte restoration as
   full state reconstruction. It may run independently of network readiness.
3. Before any regional collection, obtain new bounded exact-source
   reachability evidence on the proposed production runner. Existing
   skogsstyrelsen-network-reachability.yml is active but includes two
   OS jobs, dependency installation, external egress reflectors and
   ZIP/XML HTTP probes; do not dispatch it under a narrow approval.
   Prefer a separately reviewed minimal metadata transport probe to
   the exact planned and completed services, with HTTPS verification,
   bounded timeout, no redirects, no payload persistence, no retries,
   no external reflector. Explicit approval before real network calls;
   successful transport alone is not source completeness.
4. Stage one explicit-source regional canary only after transport,
   expected scope, custody/identity, immutable independently verified
   readback and quota gates pass. Keep schedules off until canary
   evidence. Separately qualify and activate Samråd durable writer
   for both existing producer paths; no duplicate source fetch.
5. For each stream and Swedish observation date retain a compact
   immutable receipt: observed timestamp, scope/version, status
   (complete, incomplete, failed), source count and content/delta
   digest, previous trusted receipt and archive reference. A complete
   no-change day still gets a receipt (no duplicate geometry or row
   payload); a failed/missing day never advances the complete view.
   Track missed closed days with an explicit unknown status; alert
   after the expected cutoff, with no automatic retry until approved.
   A reappearance after an unknown interval is not a proven change date.
   Keep every original and checkpoint until end-to-end reconstruction,
   storage measurement, recovery and retention policy are approved.
6. Only then enable daily cadence for all three and compare daily
   complete-observation coverage, bytes per observation/year, latency
   and restoration, not number of files alone.

No production writer, workflow, archive, credential, schedule, data source,
or customer publication changed by this census. The completed checkpoint
readback and effective operational network/custody gates remain HOLD.
