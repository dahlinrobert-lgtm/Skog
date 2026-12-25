# PM-033 — bounded immutable completed checkpoint replay candidate

After #2346 (merged at 6a8273fa2889fc4b4db41a0290a9f7a0921c9ef0):
regional protected history still points to
501b7e115bed2cefdc765f8a4518ee6a11a6114e.

Prior path/base64 read of the 6,217,018-byte checkpoint was unavailable.
A distinct approved public Git blob read by exact SHA returned HTTP 400:
binary cannot be decoded as UTF-8; connector recommends path/base64
(the already unavailable route). No successful checkpoint readback,
no live source request, no further connector retry.

The two successor gzip blobs were independently byte-pinned in #2345.
Both specify the same scope, 1,631 features before and after, no added,
removed or updated records, and exact immediate base links. Those claims
in delta metadata are not full state proof. Required checkpoint + two
successors total 6,217,970 compressed payload bytes (excluding Git transfer
overhead). The candidate verifies exact sizes and Git blob identities,
bounded decompression, duplicate JSON rejection, feature identity uniqueness,
exact no-op structure, scope and timestamp continuity, and compares
both existing production readers with independent canonical feature maps
including geometries/properties. It refuses fallback to an older result.
Production reader blob: 84598586c2ed04faeb4d75b8462f63afdb23d054.

Five local guard tests and compilation PASS using the exact production
reader and one-feature synthetic fixtures only. Reproduce from repository root:

```sh
PYTHONPATH=scripts python -m unittest discover -s .github/ci/daily-delta -p test_qualify_completed_replay.py -v
```

The real cohort has not
yet been reconstructed. This qualifies no-op replay only if hosted
evidence passes; not a nonzero delta, entire regional history, nationwide
data or current source reachability/completeness. No original copied to
this PR. No production code change.

## Candidate only; no active workflow

completed-replay.workflow-candidate.yml is deliberately outside
.github/workflows. Proposed activation after explicit owner approval:
one manual main dispatch, one attempt, standard ubuntu-24.04, job max
5 minutes (replay command 120 seconds), existing pinned checkout action,
contents:read, no persisted credentials, exact sparse paths at two pinned
Git commits (current approved main and immutable archive), no pip,
no forestry/provider call, no raw archive upload, no artifact, no PR
creation, no private data, no production write. Only sanitized count/
parity JSON in job log. Actual checkout transfer size is not guaranteed
by sparse paths; Git transport overhead and potential server fallback
are not covered by the payload-byte total. Ordinary checkout may contact
GitHub; it is not an egress sandbox.

Before activation and separately before dispatch, recheck current main
contains exact reader/guard/template, branch and pins still correct, no
conflicting PR or existing execution, no alteration of permissions or
scope. Owner approval covers at most one dispatch; run_attempt=1 is not
a global once-only guarantee. Retire active workflow after evidence,
no retry without new approval. No dispatch capability assumed.

After the run: independently inspect job log and commit identities;
require exact 3/3 reconstructed observations, 1,631 unique full records
each, exact no-op delta links, latest parity; otherwise HOLD and diagnose.
Then prioritize regional exact-service connectivity and Samråd durable
production custody gates; don't wait on more synthetic benchmark layers.
