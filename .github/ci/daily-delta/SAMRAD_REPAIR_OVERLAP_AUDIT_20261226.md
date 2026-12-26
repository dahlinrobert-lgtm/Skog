# PM-033 — retained repair overlap audit (2026-12-26)

Main `91e0035d857a44cdf827bd00bed0559a7e571ccc`: #2368 merged; qualification note retained and active rebuild one-shot absent. Draft #2367 head `1a351515d1114bd46d2ba9e9e70d3502214f4e4c`: GitHub reports clean/mergeable, still draft. All 12 pinned main inputs and 44 baseline original blobs unchanged, and all 45 protected Samråd original objects match candidate path, blob and size. Fresh main has no changes to any of the five correction paths since draft base. Scope is preservation audit, not merge approval.

## Older open PRs

| PR and pinned head | Archive evidence | Disposition |
|---|---|---|
| #737 c99d16d8805956e1b975a534235f111be5f8b2f5 | One original and exact latest JSON/manifest pair all match #2367; gzip also in protected history c317e0c953b3cc877ea6b668e19b912c1d47a4bb | Supersession candidate only after verified #2367 main merge and owner decision |
| #1169 945066c5ab619dae9aef3975dae9f0cb15d51dc0 | 52 archive files (26 planned, 26 completed), 8,339,322 bytes absent on main and draft, all path/blob exact on previously inventoried regional ref 501b7e115bed2cefdc765f8a4518ee6a11a6114e | Keep open; independent regional qualification and durable retention required |
| #634 eee73d2f7e9cad706b88cacf023ef57b93ee6287 | Two archive files, 5,378,613 bytes absent on main, correction and pinned regional inventory | Keep open and preserve branch, qualify distinct Gräsmyr scope independently |

All compared tree responses nontruncated. The two #634 files are:
- data/snapshots/20261127T215603Z.json — 757,985 bytes, blob 6ba8d061f37a236b27024d56ab3e6b50ccbb4595
- data/snapshots/completed_20261127T215618Z.geojson.gz — 4,620,628 bytes, blob a8f3e8b552a661c82380d284c8baaabef47ff26f

This is exact Git metadata evidence, not a byte-level restoration test on regional/Gräsmyr payloads, and not proof these files are absent on every other branch. The regional pinned commit is not itself a qualified durable retention guarantee.

## Samråd bundle comparison

Read the #737 derived bundle (both copies share blob 7d10ce787f8a0bb98e5652018a49bf7fac741812), compare parsed content with independently validated #2367 bundle (a9e0305a33a979a2335246e72318576fbd40c3ca). Same schema and generated_at. All eight existing source-run receipts unchanged, 14 additional receipts, zero removals. All 185 events, 206 observations, 206 evidence entries, 164 chains and 8 relationships semantically identical. Together with exact three original/pair blob matches, no unique changed #737 data path is lost by the correction. The 14 run receipts are relative to #737 (15 relative to existing main, as recorded in #2368).

Only overlapping files from the regional and Gräsmyr PRs are the two derived bundle copies; those PRs also contain distinct snapshot and other derived data. No claim their unique derived records have been fully audited or integrated. Do not merge old bundles over the Samråd correction; do not close or delete old branches.

## Next gate

Owner review to release #2367 from draft with normal CI only, recheck current main and all relevant heads and resolve any new overlap or pin change. Owner merge only after green controls. Confirm exact five objects on main and all 45 originals; only then propose #737 closure (no branch deletion by this audit). Separate archive custody and scope-specific replay for #1169/#634 before any disposition. Regional live source timeout remains HOLD. No additional manual dispatch, external source access, production writer, schedule, private data, deletion or auto-merge authorized or performed by this audit.
