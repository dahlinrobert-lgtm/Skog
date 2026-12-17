# Norrbotten GEOS local runtime security decision — 2026-12-17

## Decision: HOLD owner installation, preserve verified synthetic evidence

Owner approved preparation of the two PyPI packages only after green CI and security review. CI succeeded; dependency security review did not clear the bundled GEOS runtime. Do not execute real mark topology using the previously pinned 3.13.1 runtime. This is a documented operational hold, not a new software enforcement mechanism; prior tool and historical synthetic evidence remain intact.

- [VulnCheck CVE-2026-137070](https://www.vulncheck.com/advisories/geos-3.13.0-before-3.15.1-uncontrolled-recursion-in-rectanglecontains-iscontainedinboundary) (2026-11-25) and [Red Hat](https://access.redhat.com/security/cve/cve-2026-137070) report denial of service affecting upstream GEOS 3.13.0 before 3.15.1. The current pipeline checks exact pinned ZIP, linear 2D MultiPolygon structure, then calls from_wkb/is_valid/area, not the reported rectangle predicate/curve path. Lower scoped exposure is not blanket approval or permission to process arbitrary data.
- Direct official PyPI JSON checks `https://pypi.org/pypi/numpy/2.2.6/json` and `https://pypi.org/pypi/shapely/2.1.2/json`: exact Windows cp312 x64 SHA256 match prior lock, not yanked, vulnerability arrays empty. NumPy file 12,614,190 bytes; Shapely 1,722,861 bytes. Exact OSV POST query for PyPI ecosystem, both versions HTTP 200 with no returned IDs. No independent publisher signature, full transitive/native SBOM or proof of absence. [TuxCare advisory CLSA-2026-1793694087](https://osv.dev/vulnerability/CLSA-2026-1793694087) separate ecosystem reports fixes for its NumPy 2.2.6 product; applicability to public wheel unresolved. PyPI Shapely 2.2.0 wheels include GEOS 3.14.1 ([release notes](https://shapely.readthedocs.io/en/2.2.0/release/2.x.html)), also within reported range; do not assume upgrade alone fixes it.

## Patched-runtime feasibility candidate, not an install lock

Official [Conda-forge GEOS file list](https://anaconda.org/conda-forge/geos/files) and [Shapely exact file metadata](https://anaconda.org/conda-forge/shapely/files/modal/info/6b1848a0fb3cc7d9ce4c0607). Direct registry API `https://api.anaconda.org/package/conda-forge/{geos,shapely,numpy}` metadata was read, not artifact bytes. Exact Windows x64 candidates:

| Package file | Registry-declared SHA256 |
| --- | --- |
| win-64/geos-3.15.1-he7359fe_0.conda | fc28a4209882a254a8892dce1b4ac2d51bcfa2a02a21d7cf8c3d4fe00d75122b |
| win-64/shapely-2.2.0-np2py312h957dffc_5.conda | 47ee562671600851b6566875a18d437b4c616f44d43c719e141cee0ad6bb5624 |
| win-64/numpy-2.5.5-py312ha3f287d_1.conda | 677c8cfe1d4ffe7e8d2d397175f62dfdeabda8950ae6fa19596173315570b6e2 |

Shapely specifies Python ABI 3.12, NumPy >=1.25,<3 and >=1.26, GEOS >=3.15.1,<3.15.2.0a0; GEOS needs VC/UCRT runtime; NumPy needs BLAS/LAPACK/CBLAS plus VC/UCRT. Exact PyPI OSV queries of Shapely 2.2.0 and NumPy 2.5.5 returned HTTP 200/no IDs, not Conda-native/transitive clearance. No solver run, no dependency graph, no verified download, runtime or full security clearance. No installation authorized under earlier two-wheel approval. Do not mix Conda DLLs into pip wheels or F03.

Next bounded step: check if a previously trusted Conda/mamba/micromamba executable exists (owner may report names only; no install or invocation). If authorized, plan separate offline-capable environment, establish manager provenance, strict single-channel bounded dry-run resolution (metadata/cache writes explicitly scoped), review exact transitive packages, hashes, signatures where available and applicable advisories. Then propose explicit installation approval and actual Windows synthetic GEOS 3.15.1 parity before real scan. Alternative wait for a patched official wheel. No geodata download/transfer, source edits, new runtime or real geometry processing now.

## Read-only local inventory, optional

```powershell
Get-Command conda,mamba,micromamba -ErrorAction SilentlyContinue |
    Select-Object Name, CommandType
```

This checks command discovery only; a found command does not establish trusted provenance. No environment changes and no real data touched. No output means no matching command discovered in this session (not proof no installation elsewhere).

Update: owner approved read-only feasibility; see [hosted metadata-only plan](SATMOSAIK_NORRBOTTEN_CONDA_METADATA_FEASIBILITY_20261217.md). Original hold remains.


### 2026-12-17 – hosted Conda metadata #2 verified; one bounded BLAS comparison

[#1624](https://github.com/dahlinrobert-lgtm/Skog/pull/1624) merged at `88eb90379f880cc94b75c1d888809fa6e4f5809f`. [Main workflow #2](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50119504757), exact same SHA, workflow_dispatch, success: fixture job 154537600497 log 8/8 passed; hosted Windows job 154538070965 success and actual sanitized `metadata_plan_candidate` JSON: 37 packages, 184,055,507 planned archive bytes, four exact root versions/build/SHA pins matched (Python 3.12.16, GEOS 3.15.1, Shapely 2.2.0, NumPy 2.5.5). No target install, runtime verification, security clearance or reference acceptance; these fields false in log. Preserve complete candidate package records (URLs, builds, dependencies, sizes, declared SHA256) as [observed manifest](evidence/topografi50-conda-win64-metadata-run-50119504757.json), file SHA256 `0ac4a65244760675a5d9ce6e62a8c7d3e8ae7390f68bee8cbc437f2d06526a92`. This is metadata evidence, not verified package bytes, signed attestation or install lock. Existing solver gates prove hosted feasibility, not owner-machine DLL compatibility or bootstrap safety.

Actual default solve selected MKL 2026.2.1 (117,880,285 archive bytes, ~64% of total), LLVM OpenMP, TBB, TCM, hwloc and XML/ICU dependencies. [Conda-forge BLAS documentation](https://conda-forge.org/docs/maintainer/knowledge_base/#switching-blas-implementation) supports selecting `libblas=*=*_openblas`; [Intel SA-01366](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01366.html) and [SA-01155](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01155.html) concern earlier MKL versions, not proof of clearance for 2026.2.1. New optional comparison on same main-only workflow, explicit confirm_metadata_only=true and compare_openblas=true; preserves original default path, four root pins, all budgets, official single channel and no installation gates. Alternative requires exact OpenBLAS wrapper suffixes for BLAS/CBLAS/LAPACK, libopenblas presence and MKL absence. No automatic selection, no repeated solve loop. Eleven local standard-library fixture tests pass including replay of exact observed manifest and alternative negative tests; PR CI/live alternative pending. Compare package count/bytes/dependency and license/security review surface; choose one candidate with evidence, not assumption that fewer packages or newer versions are secure. Review selected exact transitive packages and native runtime/solver bootstrap provenance, known advisories, version applicability, license and unresolved coverage before a separate install decision; original PyPI runtime remains HOLD. No real-data scan, owner installation, F03, Azure, provider download or publication authorized.

**Roadmap scope:** Topografi 50 is an approximate independent land/water QA reference, not a precondition to query Sentinel metadata and not a precise shore mask. Finish bounded Norrbotten topology/area and county scope/partition/gap/overlap/unknown-class and custody review; authorize national reference expansion only after county acceptance, then private geographic QA of 3,747 Satmosaik metadata records retaining incompatible/ambiguous hypotheses and 434 missing WKIDs. Return to existing Sentinel-2/Copernicus metadata cohorts, product/date/coverage and Skogsstyrelsen planned/executed harvesting linkage without reopening already verified metadata work unnecessarily. A separately authorized limited pixel/raster pilot would test cloud/snow/season/false positives and harvest-change timing; no automatic asset access or customer release. Independent Sentinel metadata-only work need not wait for a national Satmosaik reference if explicitly scoped; no claim that Satmosaik is required for CDSE. No source or production flag changed.
