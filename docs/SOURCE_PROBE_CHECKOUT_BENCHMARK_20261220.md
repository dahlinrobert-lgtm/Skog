# CI-SOURCE-PROBE-001 — checkout qualification candidate (local, HOLD)

Base main: ab4e7270a97fe48f244a5f18781241a46e424207.
Ordinary workflow blob 4df864d6a4fa86e311cfa3d9313889ec2ae27eb2;
SHA256 55a63d695ba05c9124a1dbbc5175445ddc2d69674a64befbdaf6251a851ee64d.
Ordinary triggers and all existing jobs untouched. No live probes in the experiment.

Three successful PR jobs (run IDs 50659451208, 50657557055, 50653931798)
had job durations 43/33/39s, checkout 28/24/26s (whole-second API timings,
not billed minutes). Root data tree contained 1105 blobs / 892154806 bytes.
58 locally materialized dependency files compared to their exact Git blob IDs;
seven ordinary offline steps succeeded on local Node 24 (160+9 reported tests).
Missing published UI file causes ENOENT, restoration requalifies.

Proposed two paired trials on the same hosted revision, full vs only root data/
excluded, four independent runners. Node 20 as ordinary workflow, strict
ordinary workflow hash and command extraction. Compare exact ordered reported
test names/outcomes, SQL guard report, normalized deterministic radius benchmark
counts (timing intentionally excluded), syntax command successes, full tracked
materialization and revision, runtime including runner image. Require all four
artifacts and successful prerequisites. Negative control removes the actual
published HTML fixture on each ephemeral worker then restores exact bytes.
Checkout timing distinct from test timing; no guarantee of queued wall time.
Both experimental checkout routes disable persist-credentials, which differs
from ordinary checkout's default. No HTTP override. No ordinary workflow,
data, rights, permission or live probe changes.

Local: 9/9 regression methods, compile and parsed YAML exact command parity.
Historical real Node20 job 156318719954 parsed 160+9 ordered outcomes; local
Node24 with explicit TAP reporter exactly matched those ordered identities.
Other five actual local command logs parsed 18 non-test outcomes; not a
same-revision Node20 hosted qualification or full/sparse hosted measurement.
Missing-file negative control executed with actual local fixture and restored.
Actual hosted candidate, timing, same-revision Node20 parity remain unverified.

Publication HOLD: PR #2025 open and overlaps central AI_HANDOVER, advisory
pilot active but no reservation taken; do not bypass stale/overlap checks.
Before publication re-read main and current open PRs; append handover only
after current preflight and pilot reservation procedure if still active.

## Local requalification after #2025

#2025 and #2026 verified merged. Source probe ordinary workflow unchanged.
58 previously collected dependency blobs matched main 16eff57dda8f1862cabc43a7816b90010d42f21f.
A separate local synthetic Git repository with those 58 files, the pinned
ordinary workflow and a tiny synthetic root data file (60 tracked entries)
ran both full and non-cone data-excluded checkout. Full 60 materialized,
sparse 59; 169 ordered TAP passes and 18 non-test outcomes identical.
Real published HTML negative/restore passed independently in both routes;
Git status clean and revision identical. Node 24 explicit TAP for local
replay only; not a full real-repository checkout, hosted Node 20 proof or
performance measurement. Do not extrapolate local bytes or time.

## Publication coordination

Owner approved early advisory pilot stop with no reservation/registry mutation, and separately approved this five-file CI-only documentation scope. Fresh complete observed open PR census at 21:29:15 UTC on main 9e80efb7667c79436b87bbc700b2adb4b1fa2970: 47 PRs, zero candidate-path overlaps, READY_FOR_REVIEW. Central AI_HANDOVER remains untouched for this PR; follow-up after coordinated publication. No merge authorization; recheck before owner merge.
