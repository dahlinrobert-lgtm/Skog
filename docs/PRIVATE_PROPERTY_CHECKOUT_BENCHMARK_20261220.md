# Private property synthetic transport checkout benchmark (CI-PROPERTY-001)

## Baseline and scope

Owner approved continuing PR CI optimization after [#1960](https://github.com/dahlinrobert-lgtm/Skog/pull/1960), merged `eb073fec2301a5458f0cdbf16db3a05d1c534d92`.
[UI retirement PR](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633013023)
and [main UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50633124622)
green; only ordinary UI runs returned for both SHAs, no automatic UI
benchmark, Snapshot not selected by existing path filters. Manual UI
benchmark remains configured. Current main three required docs reread.
No changes to branch protection, production data, authorization or rights.

Historical seven-day census: 112 workflow runs, median 45s. [Sample
successful job](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50618970169/job/156192032867):
job log span 29.446s, checkout start to setup-python 27.303s (92.7%);
two original Python 3.12 unittest commands reported 18 and 35 passes,
0.011s + 0.255s unittest elapsed. Tests exercise fail-closed synthetic
authorization and integration with real synthetic versioned store, including
imported VersionedIndexTests (35 occurrences, not merely 23 methods in
integration class).

## Dependency review and local verification

Recursively inspected two direct test modules, their imported test modules
and transitive source imports: synthetic transport, offline API, search
index, versioned index, reference catalog, resolve_lantmateriet_property,
inventory envelope, municipal publication and national release. Tests use
mock callbacks and temporary synthetic versioned packages; resolver has
file/archive functions but imports do not require real archives in this
suite. Reviewed file access and dynamic imports; all actual local test
dependencies reconstructed with 15 exact source/test blob SHAs (including
tests/__init__.py and shared CI helper), ordinal workflow exact Git blob
a17ad030291fb7613faa22a8fbed0e4f3f8c8bbf. The scripts directory is a
namespace package. Python 3.12.16: original methods 18 + 35 pass; all 53
ordered reported identities exactly match historical hosted job. No claim
of a complete future dependency closure from static review alone.

Conservative candidate retains every tracked file except root data/.
No production data obtained. Local disposable Git repository with
synthetic data file: two full and two non-cone sparse routes; exact 53
reported identities/outcomes in each and cross-trial comparator PASS.
Actual reversible negative control temporarily moves transport source
module, requires real original command to fail with specific
ModuleNotFoundError, then restores exact bytes. Local fixture census 20
tracked files, sparse retains 19; not full repository or measured
checkout performance. Placeholder checkout duration 1s for each local
trial; no speed claim. Four new regression tests PASS (mutation cases
count/identity/revision/runtime/control/route/hash/artifact set, failure
and success restoration, workflow drift), parsed workflow invariants
and exact command extraction PASS. Local runtime not identical to hosted
until confirmed.

## Temporary qualification workflow

Two independently scheduled full/sparse pairs at identical GITHUB_SHA,
same Python 3.12, same Ubuntu image and original commands, read-only
permissions and no dependency install. Both benchmark routes disable
persistent Git credentials (not needed by offline tests); ordinary
workflow still uses its original checkout defaults, names, timeouts,
paths, manual dispatch and commands unchanged. No HTTP transport option
added. Sparse non-cone /* and !/data/. Shared existing UI comparator
helpers validate revision, materialization, strict verbose unittest
identities/counts/OK, provenance, runtime, positive finite checkout
times, cross-trial parity. Original property YAML bound to SHA-256
c0c51b6df59842f616a5417f1d98e0f150784d4a7840d74f79c1cf8c092292fa;
exact command list plus expected 18/35 count, any drift requires review.
Four reports with exact artifact names, same mode-specific census,
ordered test identities/outcomes, negative controls; reject any missing
or unexpected cohorts. Comparison gate requires all four jobs success
before attempting download; compare only checks timing separately, no
quality override. Full/sparse measured checkout interval includes
inter-step overhead; not runner billing or guaranteed PR elapsed time.
Narrow experiment PR paths plus manual dispatch; ordinary property check
not expected on a benchmark-only PR because its existing paths are
preserved. Full reference executes both original commands. Snapshot
and ordinary UI should select new regression test and handover paths,
respectively. No automatic permanent promotion.

Next: inspect hosted four cohorts and comparator, verify all five
artifact ZIP SHA/CRC and independently reproduce summary on exact
revision; verify Snapshot and UI checks if selected. If both pair
measurements support benefit and parity, stage separate ordinary
workflow promotion with explicit full fallback and unchanged tests,
then confirm hosted PR and main/ordinary dispatch as applicable before
retiring automatic experiment. If parity or timing fails, investigate
without weakening tests. Remaining ranked candidates in PR_CI_INVENTORY.
