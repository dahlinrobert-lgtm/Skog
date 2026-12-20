# Sentinel Windows exclusive route rehearsal — verified evidence (CI-SENTINEL-001)

## #1970 and same-revision main proof

[#1970](https://github.com/dahlinrobert-lgtm/Skog/pull/1970) merged `b39a173e1a903ad5029b6563816ab9f54101d138`. Current required source/data/handover docs and workflow read from main. [PR rehearsal](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637001976) on PR merge revision `55ff54c4b279803de67cbbe48bc62d41c6f4c1fd`: two parallel jobs success, serial skipped, gate success, 3/3 artifact ZIP SHA-256/CRC validated, independent exact summary replay and ordered identities matched historical #1968 serial 684. PR [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637001932) and [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637001917), main [UI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637519188) and [Snapshot](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637519209) success.

Owner manual dispatches [serial](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637630810) and [parallel](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637621474) success on **identical main revision** `b39a173e1a903ad5029b6563816ab9f54101d138`, digest `df0271394ee7bbddec35b917e9ad6aaf300c6362ab8fcc375cfe530b0c9874dd`, Python 3.12.10 / AMD64 / win25-vs2026 image 20261213.340.1. Serial selected job success, parallel skipped; parallel 2 jobs successful, serial skipped; both gates pass. All 5 main ZIP SHA-256/CRC verified; independent replay of both route summaries matches hosted, exact revision/digest/runtime/37 commands/684 ordered reported test identities and successful outcomes across both routes. Original route/helper and ordinary workflow local Git blobs verified against main.

| Metric | Serial | Parallel 2 |
|---|---:|---:|
| Max command phase s | 133.500 | 64.984 |
| Sum command phase s | 133.500 | 118.827 |
| Max Windows job log span s | 148.574 | 82.878 |
| Sum Windows job log span s | 148.574 | 148.981 |
| Separate gate log span s | 4.371 | 6.945 |

Max command phase -51.3%, max Windows log span -44.2%, sum Windows log span +0.27%. Gate adds its own duration plus scheduling overhead, not included in Windows spans. The route rehearsal verifies exact *reported* identities/outcomes, not unseen assertions/subtests, billing or future latency. Earlier #1968 serial/2/4 benchmark evidence remains valid for its revision, not a paired comparison with future suite changes.

## Permanent promotion gate — intentional coordination hold

At verification #1967 remains open, head `3133480299dba1fdee25c59aedeab5039e0983d9`, and changes ordinary Sentinel workflow, benchmark helper/test, and shared docs. It adds a 38th command (24 expected tests), with benchmark requalification in progress ([run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50637743633)). Avoid modifying those same files in competing PR; evidence recorded separately from #1967's appended benchmark document. Do not treat 37-command proof as a new 38-command parity proof.

Once #1967 settles, reread latest main and verify current hosted benchmark parity and exact source mapping. Stage separate permanent promotion: retain Linux job/paths/permissions/timeout intact; retain canonical complete serial command steps as reviewed fallback, mutually exclusive route selected by explicit versioned literal, Windows 2 matrix route with exact current source plan, always-run stable ordinary status check gate requiring exactly one route success and complete shard artifacts, no silent fallback or duplicate test execution. Adapt parser to canonical serial job and explicit strict shape; preserve historical comparator evidence without requiring current ordinary YAML to match historical fixed digest in unrelated tests. Confirm old and added path dependencies, current complete counts/identities and real negative tests. Rehearse revision-bound serial and parallel paths for changed suite where necessary; after ordinary PR and appropriate main manual verification retire automatic experimental triggers separately while manual comparisons remain. No production, branch-protection or ordinary workflow changes here.

## Next GeoPackage read-only profile (not implementation)

[Latest sampled successful GeoPackage run](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50635961689/job/156245140004) log span 168.471s. Full checkout-to-setup 37.773s; geometry install 3.920s, Azure install 2.467s (step boundaries); two topology commands reported 10 + 1 tests and main explicit module command reported 909 tests in 121.196s. Main workflow includes tracked data rotation CSV in PR paths; do not assume entire root data can be excluded. Next after Sentinel: inspect exact modules, fixture and dependency closure; test conservative checkout reduction preserving required fixtures and explicit module identity parity, then separately measure sharding / process isolation interaction for long command. Preserve pinned geometry/Azure dependencies, topology and authorization tests. No GeoPackage source/workflow change here. Then dedicated PR merge-conflict analysis as owner requested before remaining frequent workflows.
