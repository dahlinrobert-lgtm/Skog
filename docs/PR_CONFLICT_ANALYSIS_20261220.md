# PR conflict analysis — initial evidence 2026-12-20

## Scope and evidence

Task CI-CONFLICT-001, read-only inventory at main `693a45bf1e76633098e050360f461d7a769892e1` following verified GeoPackage permanent main/serial proof. This is a targeted sample of 14 PRs from active CI, property, satellite and V1 work: not a random sample, not the repository-wide conflict rate. GitHub current mergeability of an already merged/closed PR is not historical evidence. Search returned stale state for #2007 (open search hit but direct metadata confirms merged); direct metadata supersedes search. No change to another active branch, branch rules, or automatic merger. AI review inbox README/issue search and isolated review PR metadata checked; incoming file tree not enumerated, partial.

| Shared file | PRs in sample |
| --- | ---: |
| docs/AI_HANDOVER.md | 14/14 |
| docs/SKOGSKOLL_SOURCE_STATUS.md | 5/14 |
| docs/SKOGSKOLL_DATA_OVERVIEW.md | 5/14 |
| .github/workflows/lantmateriet-gpkg-tests.yml | 5/14 |
| scripts/ci_gpkg_checkout.py | 5/14 |
| tests/test_ci_gpkg_checkout.py | 5/14 |

Sample: #1943, #1946, #1952, #1967, #1971, #1974, #1984, #1988, #1993, #1997, #2000, #2005, #2007, #2008. File lists retrieved through GitHub. Current handover has 12,197 newline-delimited lines and 2,621,464 characters (not bytes). Frequent edits to common headings and prepends increase overlapping hunks. File overlap alone does not establish a conflict.

### Concrete cases

- [#1943](https://github.com/dahlinrobert-lgtm/Skog/pull/1943): owner screenshot in this development thread explicitly listed docs/AI_HANDOVER.md as conflicting. It also had separate failed benchmark jobs; CI failures are not merge conflicts.
- [#1971](https://github.com/dahlinrobert-lgtm/Skog/pull/1971): head commit message “Merge current main into census plan branch preserving parallel changes”. Demonstrates branch reconciliation; does not establish exact conflicting lines.
- [#2007](https://github.com/dahlinrobert-lgtm/Skog/pull/2007): observed open/not mergeable while #2005 was merged (previous turn); head [reconciliation commit](https://github.com/dahlinrobert-lgtm/Skog/commit/0c0f9e01ba3435e47dcae41a3e0e9ce9eeca7d1e) explicitly retains parallel gate and rebinds expanded 1014-main-test profile. Subsequent ordinary PR green; latest merge `693a45bf1e76633098e050360f461d7a769892e1`. The overlap was workflow, digest helper, profile tests and shared docs. Exact original conflicting lines are not recovered here. Confirms risk of merging old workflow structure over a new route and losing tests; retain both purposes.
- [#2008](https://github.com/dahlinrobert-lgtm/Skog/pull/2008): comparison against `693a45bf1e76633098e050360f461d7a769892e1` showed branch 7 behind/1 ahead, only shared changed file handover. PR patch prepends 8 lines, actual file equals base plus a 2,564-character prepend; current main retains original first 12 lines. Direct PR metadata subsequently reports mergeable=true. This is a counterexample: overlap and branch age do not imply conflict.

## Root causes and recommended order

1. **Shared mutable documentation hotspot.** Every sampled independent stream edits handover, often near the top. Three large central status documents are also updated by multiple streams. Same insertion context conflicts even if the underlying code changes are unrelated. Use dedicated workstream evidence/runbook documents plus a short unique section inserted beside that stream, never wholesale replacement/parallel prepends. Preserve append-only historical evidence; do not remove the required handover or create competing authoritative status. Test concurrent documentation edits in disposable fixtures before changing repo instructions.
2. **Coupled CI test scope and digest.** GeoPackage additions change path filter, canonical module sequence, counts and exact workflow hash in several shared files. CI architecture changes concurrent with new property tests require semantic reconciliation, not merely choosing ours/theirs. #2007 shows this concretely. Review a narrowly scoped manifest/registry separation proposal, preserving exact revision/digest, independent discovery, counts, expected module paths, no skipped/duplicated tests, serial reserve and existing ordinary trigger coverage. Do not remove digest enforcement or promote unverified auto-discovery.
3. **Moving base during high PR cadence.** Work in parallel on a fixed starting SHA, then refresh immediately before publication and again before merge. Compare changed files since merge base, identify overlapping active PRs (read direct metadata), and explicitly HOLD on actual overlap in high-risk workflow/profile or stale base requiring semantic reconciliation. Overlap alone is advisory, not automatic refusal. Maintain short-lived branches. If uncertainty, coordinate order of two interacting PRs rather than force-pushing or automatically merging.
4. **Separate failure classes.** Record confirmed Git merge conflict, shared-file overlap, failed checks and stale base separately. Collect actual merge-resolution commit evidence where accessible, not closed PR mergeable flags or number of commits as a proxy. No claim of exact historical frequency without event history.

## Next implementation candidate

Start small: versioned pre-publication checklist/read-only conflict preflight (current main SHA, intended file paths, PR compare/merge base, open PR overlapping filenames, report risk and action; no new automatic CI invocation, writes, force push or merge). Use synthetic fixtures for disjoint/same-file independent/overlapping hunk/stale base, and run against a small sample. Then introduce collision-safe workstream handover conventions via reviewed PR preserving existing mandatory status instructions. Measure repeated overlap/confirmed conflicts in a prospective bounded audit before larger CI manifest change. Do not modify active #2008 or stale PRs without task-specific approval.

## Publication refresh

Before publication, main advanced to `876ab815e4384cff9dd636a699c6479a2a997b7b`; #2008 now merged, confirming that the observed overlap did not prevent merge. Mandatory status docs reread. Ordinary GeoPackage workflow/profile and both experimental YAMLs byte-identical to prior base. No other branch edited.
