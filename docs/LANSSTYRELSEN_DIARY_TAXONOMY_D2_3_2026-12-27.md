# NATURE-SNAPSHOT-RECOVERY D2.3 — frozen synthetic nature-title holdout

2026-12-27; **evaluation/reproducibility PASS, classifier quality gate HOLD.** [#2539](https://github.com/dahlinrobert-lgtm/Skog/pull/2539) verified merged at `c10c818e66e5820cabaccf2a142f63400f767d76`. [D2.1](LANSSTYRELSEN_DIARY_TAXONOMY_D2_1_2026-12-27.md) classifier unchanged, [D2.2](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2_2026-12-27.md) and [D2.2b](LANSSTYRELSEN_DIARY_INCREMENTAL_D2_2B_2026-12-27.md) source/coverage HOLD unchanged. No source requests, actual diary records, private storage, new workflows, live query expansion, production or release.

## Protocol and rubric

[76 new artificial titles](../tests/fixtures/diary_nature_title_holdout_d23.json) (34 CANDIDATE, 24 REVIEW, 18 NO_SIGNAL) were hand-authored and explicitly labelled, with six domain topics, multi-topic controls, paraphrases, Swedish form/hyphens, relevant/irrelevant negative clauses, administrative/ambiguous/mixed titles and conventional/unrelated/compound controls. Exact fixture SHA-256 `25fb79061f36a88cf61f7e4969563025f5ab94ded4215ee060f9c8ab7d526c6f` calculated **before inference**, unchanged after. Disjoint exact normalized titles from 58 D2.1 development cases; not a blinded or independent human reviewer, no representative sampling or statistical validation. The same developer authored labels with knowledge of the frozen classifier; title gold intent is subjective and may be contested. No post-result relabelling or classifier tuning. Before any subsequent training or promotion, independent semantic review of ambiguous and unsafe candidate cases, document adjudication without erasing D2.3 results, and freeze a new untouched holdout.

Two rubric axes: (1) title disposition, (2) explicit nature-topic tag set for CANDIDATE gold. Do not equate tags with verified action. CANDIDATE = unambiguous nature-care/restoration/protection topic, even prospective or where a negative clause is about a distinct matter (e.g. H05 no road impact); not executed, legally approved, geolocated or notification-eligible. REVIEW = cancellation/denial/postponement, uncertainty, mixed conventional work, administrative references or unclear ecological purpose; also ambiguous purpose even without literal nature vocabulary. NO_SIGNAL = no clear standalone nature-care action/topic (including conventional work, unrelated and compound/lexical controls); not proof of underlying irrelevance. Multi-topic gold only for clear positives; report topic metrics on those 34, including tags on REVIEW predictions, not global tag precision or real recognition accuracy. Distinguish manual-review work from candidate errors; do not score REVIEW as automatically confirmed positive. Same-author strata are challenge weighting, not population proportions. A/B water/physical leads remain separate even when nature taxonomy NO_SIGNAL.

[Evaluator](../scripts/diary_nature_title_holdout_rehearsal.py) accepts only the fixed bounded synthetic file pin, pins D2.1 source SHA-256 `de5bfb741ff689766a0170b497a161d4c7494ce6f14e1b3612d4e95155225c4c` and version; schema/ID/order/class-count/unique normalized title checks, fixed nested query scenarios, reasons/IDs for disagreements, explicit numerator/denominator, zero denominator undefined. No source/data input/activation, all authority flags false. [Tests](../tests/test_diary_nature_title_holdout_rehearsal.py) assert deterministic reproduction, including known failures, not automatic classifier acceptance.

## Observed classification (frozen unchanged model)

| Gold / predicted | CANDIDATE | REVIEW | NO_SIGNAL |
|---|---:|---:|---:|
| CANDIDATE (34) | 18 | 2 | 14 |
| REVIEW (24) | 7 | 14 | 3 |
| NO_SIGNAL (18) | 0 | 2 | 16 |
| Total (76) | 25 | 18 | 33 |

- Candidate precision = 18/25 (72.0%); recall 18/34 (52.9%). Positive triage (candidate OR review) 20/34 (58.8%); 14/34 positive topics NO_SIGNAL (41.2%).
- Review capture 14/24 (58.3%); 7/24 uncertain/negative/admin gold incorrectly CANDIDATE (29.2%), 3/24 NO_SIGNAL. NO_SIGNAL classification 16/18 (88.9%), two conservative reviews. Review queue 18/76 (23.7%). 28 disposition disagreements in total, retained by ID.
- Strong positive topic tags only: 22/22 predicted tags correct among positive titles, 22/38 expected detected (57.9%); exact tag set 19/34 (55.9%), multitag 3/4. This restricted precision excludes non-positive titles by design, not proof of global precision.
- Strata: explicit 12/12 candidate, orthography 3/3, multitag 3/4; paraphrase 0/14 candidate (1 REVIEW, 13 NO_SIGNAL), H05 unrelated negative clause REVIEW. Negative review cases 4/6 incorrectly candidate; admin review cases 3/6 incorrectly candidate; mixed 4/4 review; broad ambiguous 5/8 review and 3/8 NO_SIGNAL. These are designed stress cases with biased composition.

| False candidate (gold REVIEW) | Failure family |
|---|---|
| H35, H36, H38, H39 | Postponement, opt-out, cancellation or removal phrasing not in caution vocabulary |
| H49, H50, H51 | Information example, meeting minutes or cost accounting not in caution vocabulary |

No action/legal/location/notification flags became true. These cases are candidate classification errors, not false customer notifications. Do not deploy D2.1 on real data based on a passing unit-test suite. D2.1's in-development 21/24 positive topics and 18/18 reviews must not be presented as the performance of this holdout.

## Separate literal retrieval proxy (not provider semantics)

Predeclared nested phrase sets: existing two (naturvårdsbränning, vattenverksamhet), plus first eight specific action phrases (återvätning, våtmarksrestaurering, dikespluggning, restaurering av vattendrag, biotopvård, naturvårdsgallring, naturvårdsröjning, frihuggning), plus remaining five protection/generic terms. Fixed before holdout inference, not an optimized source query choice. Count each matching title once in union; phrase occurrences are separate and may duplicate.

| Literal phrase budget | Distinct hit titles | Positive / 34 | Review / 24 | No signal / 18 | Positive retrieved AND classified candidate / 34 | Positive absent from query | Positive retrieved not candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | 13 | 3 | 4 | 6 | 2 | 31 | 1 |
| 10 | 36 | 11 | 17 | 8 | 10 | 23 | 1 |
| 15 | 44 | 15 | 20 | 9 | 13 | 19 | 2 |

2→10 yields 8 additional positive titles plus 13 review and 2 no-signal; 10→15 adds 4 positive plus 3 review and 1 no-signal. Phrase match occurrences 13/38/47, duplicate occurrences 0/2/3 (not source calls). Full 15 retrieves only 15/34 (44.1%) positives, and end-to-end candidate proxy only 13/34 (38.2%). A classifier cannot recover uncollected titles. Existing two phrases and proposed groups have different purposes: vattenverksamhet returned zero positive and 6 non-positive titles in this artificial set, but remains important for existing A/B and must not be removed from real configuration. Zero-hit synthetic terms not evidence of low real value. Literal proxy does not handle source lexical matching, order, pagination, timestamp, coverage, request counts, actual burden or rate limits; phrase counts are not live request budgets or authority. See evaluator for per-phrase gold counts, overlap and partition.

## Verification and next

Python 3.12.16; 9 new + 130 regression = **139/139 local tests PASS**, compileall PASS. 18 regression source/test Git blob IDs verified byte-identical to reviewed main. New evaluator SHA-256 `8aee9629798e636068f69ee8e0bc44ef304a5d39d47ae88245843219ca2437c4`; tests `a6b371ae305075ad7aa7ceef02c0a77fb2a4f7b3ca6b7db33bff4450d5a41bbe`. No hosted result claimed.

```sh
python -m scripts.diary_nature_title_holdout_rehearsal
PYTHONDONTWRITEBYTECODE=1 python -m unittest tests.test_diary_nature_title_holdout_rehearsal tests.test_diary_incremental_cursor_rehearsal tests.test_diary_delta_checkpoint_rehearsal tests.test_diary_delta_storage_rehearsal tests.test_nature_snapshot_continuity_rehearsal tests.test_nature_snapshot_durable_rehearsal tests.test_nature_snapshot_coverage_rehearsal tests.test_nature_snapshot_admission_rehearsal tests.test_diary_nature_title_taxonomy_rehearsal tests.test_lansstyrelsen_action_leads -q
python -m compileall -q scripts/diary_nature_title_holdout_rehearsal.py tests/test_diary_nature_title_holdout_rehearsal.py
```

1. **D1.3 next in established order:** realistic synthetic capacity/checkpoint/compaction, bounded parsing/replay, independent anchors, preserve originals; no real storage choice/retention/migration authority.
2. **D2.4 added quality remediation gate (offline, before any real classifier integration):** independent review/adjudication of frozen D2.3 categories, then versioned conservative clause/negation/admin and semantic paraphrase handling, separately test query proxy with no expansion. Keep D2.3 as regression challenge only; reserve newly frozen unseen evaluation (D2.5) and explicit acceptance thresholds independently reviewed before promotion. No threshold invented after seeing results.
3. Actual collection method, rights/privacy, source-qualified clock/coverage and finite request/byte scopes separately gated; C1c.1/2 custody, C1b optional original ZIP quarantine (expiry not rechecked), C1d and DERIVATIVE-C/RELEASE-D HOLD.

Preflight: #2539 merged, three latest main docs read; 23 old open PR path sets checked, older central overlaps REVIEW, #1072/#1073/#466 untouched. Additive central handover; source/data overview unchanged, no source changes or auto-merge.

Publication preflight: new active #2540 overlaps AI_HANDOVER only (infra GD9.3b/GD9.4a). Hold PR opening pending merge and fresh main/PR-path check, preserving the complete current handover. 24 open PR file sets now inspected; no D2.3 code/fixture intersection.

 Publication HOLD resolved after #2540 verified merge `d19f3f446254b0d159bb5e4556adbd35b345e914`; compare only GD9.3b/GD9.4a docs and central handover, three main docs reread, 23 older PR file sets rechecked unchanged. All new code/test/fixture blobs preserved exactly; fresh 139/139 local regression rerun PASS. Entire latest handover preserved, no auto-merge.
