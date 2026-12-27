# NATURE-SNAPSHOT-RECOVERY D2.1 — synthetic Swedish diary title taxonomy

**PASS for local synthetic rehearsal with three known false negatives;
live acquisition, real classification quality, source method, rights/privacy,
custody and customer release remain HOLD.**
[#2532](https://github.com/dahlinrobert-lgtm/Skog/pull/2532) verified merged
`a0b17fad5a220ab69f0d95784f6cda3ca9ef2778`; three main status docs, [D1.2](LANSSTYRELSEN_DIARY_DELTA_D1_2_2026-12-27.md)
and [C1c.0](LANSSTYRELSEN_NATURE_SNAPSHOT_RECOVERY_C1C0_2026-12-27.md) read.
No real title/payload reads, source requests, private storage, new schedules,
data/production mutations, notification or costs.

## Existing seams (not replaced)

Main [scheduled diary search workflow](../.github/workflows/lansstyrelsen-diary-search.yml)
blob `f79c553b2b0a7efa7f2b15eba39cb084e85320a9`: existing configured default
naturvårdsbränning plus vattenverksamhet on schedule/push (21 counties as
documented in C1c.0); not a proof of current operation/coverage.
A separate A/B [action discovery workflow](../.github/workflows/lansstyrelsen-action-discovery.yml)
and [phrase config](../config/lansstyrelsen-action-search-terms.yml)
(blob `7adc3a90a9e9ca5720a4dd55282a62599d1cd54f`) already define
physical works and water operations (e.g. skogsbilväg, markavvattning,
dikesrensning, trumma, våtmarksanläggning, omgrävning av vattendrag).
Config presence is not proof of actual historical searches. Existing
[A/B title/handling classifier](../scripts/classify_lansstyrelsen_action_leads.py)
blob `6f8d717f555afcf9be924adeee04fe99ed1a2915`
and [A/B documentation](lansstyrelsen-action-radar-a-b.md)
remain independent: physical/water leads are not necessarily nature-care
leads. No changes to either classifier, workflow, config or historical data.
[Collection policy](LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md) remains HOLD
for unapproved automation/method expansion; no legal interpretation added.

## Synthetic candidate design

[Pure title module](../scripts/diary_nature_title_taxonomy_rehearsal.py)
and [authored synthetic challenge/tests](../tests/test_diary_nature_title_taxonomy_rehearsal.py)
not wired into live pipeline. Casefold/NFC, bounded 512 characters,
explicit Swedish word forms and hyphen variants, reject invalid/control
input to REVIEW. No stemming/model or provider matching assumptions.
Separate multi-tags for burn, wetland, watercourse restoration, forest
care, habitat care and protection; generic nature context and broad water
topic are tags, not affirmative nature-care labels. CANDIDATE = explicit
title topic only; REVIEW = broad/negative/ambiguous/mixed or administrative
context, invalid input; NO_SIGNAL = no clear nature-care signal, never proof
of irrelevance, cancellation or deletion. Conservative title-wide
negation/context heuristics may abstain even if negation concerns a
different clause. A decision titled nature-care is a topic candidate,
not a granted decision, execution or legal classification. Every result
sets action/legal/location/notification flags false. Reasons and matched
normalized strings retained in memory; no original data persisted.
Do not suppress A/B leads, change observation membership or infer alerts.
If later integrated, bind classifier version/raw title identity to derived
output independently from immutable observations, support review and rollback.

## Actual local results

Python 3.12.16; 10 new + 7 existing A/B = 17/17 tests PASS,
compileall PASS. Existing A/B source/test Git blob IDs verified locally.
58 hand-authored synthetic examples (24 explicit nature-care topic,
18 review, 16 no clear signal), not a blinded, statistically independent
or representative sample. Intentionally unsupported paraphrases kept as
known misses, not removed or retuned into the score. No claim of production
recall or false positive rate.

| Gold / predicted | CANDIDATE | REVIEW | NO_SIGNAL |
|---|---:|---:|---:|
| CANDIDATE | 21 | 0 | 3 |
| REVIEW | 0 | 18 | 0 |
| NO_SIGNAL | 0 | 0 | 16 |

21/21 candidate predictions match synthetic gold, 21/24 positive topics
detected (87.5%); 18/18 review cases abstained. Misses P21–P23:
återskapande av sumpskog, återföring av lekgrus för öring,
restaurera en tidigare utdikad myr. These are actionable *test vocabulary
gaps*, not authority to expand live collection. Existing broad water
example for trumma remains B lead in old classifier, NO_SIGNAL in nature
taxonomy (no clear nature intent), not rejection of the underlying case.
Tests cover Swedish diacritics/decomposition, case, hyphen, overlapping
tags, ambiguous broad terms, negation, invalid controls/bounds and authority
flags.

Separate normalized literal-substring **retrieval proxy** (not B3 or
verified Länsstyrelsen search semantics):
| Synthetic query set | All matched titles | Matched positive topics (of 24) |
|---|---:|---:|
| Existing two phrases | 18 | 4 |
| Existing + 13 C1c.0 candidates | 41 | 17 |

Per-phrase proxy counts (overlap possible; do not sum):
| Phrase | All | Positive | Review | No signal |
|---|---:|---:|---:|---:|
| naturvårdsbränning | 8 | 3 | 4 | 1 |
| vattenverksamhet | 10 | 1 | 2 | 7 |
| återvätning | 3 | 2 | 1 | 0 |
| våtmarksrestaurering | 2 | 1 | 1 | 0 |
| dikespluggning | 2 | 1 | 1 | 0 |
| restaurering av vattendrag | 3 | 2 | 1 | 0 |
| biotopvård | 1 | 1 | 0 | 0 |
| naturvårdsgallring | 3 | 2 | 1 | 0 |
| naturvårdsröjning | 1 | 1 | 0 | 0 |
| frihuggning | 2 | 2 | 0 | 0 |
| biotopskydd | 2 | 1 | 1 | 0 |
| naturreservat | 4 | 2 | 2 | 0 |
| naturvårdsavtal | 2 | 1 | 1 | 0 |
| naturvårdsåtgärd | 1 | 0 | 1 | 0 |
| skötselåtgärd | 1 | 0 | 1 | 0 |

Recommend narrow explicit care/restoration terms first for future
offline review, protection terms second with administrative disambiguation,
generic terms low priority. Broad vattenverksamhet remains important for A/B,
not evidence of nature-care purpose. No live search terms added;
actual query syntax/coverage/volume is unverified. In particular proxy
misses hyphenated naturvårds-bränning, and 7/24 positive titles still not
retrieved by expanded proxy. A classifier cannot recover uncollected data.

Commands:
```sh
python -m unittest tests.test_diary_nature_title_taxonomy_rehearsal tests.test_lansstyrelsen_action_leads -v
python -m compileall -q scripts/diary_nature_title_taxonomy_rehearsal.py tests/test_diary_nature_title_taxonomy_rehearsal.py
```
SHA-256 source `de5bfb741ff689766a0170b497a161d4c7494ce6f14e1b3612d4e95155225c4c`,
tests `afd958635173fb153cf47388616b7ae79cefdc31ae9f9a4c2461015f05bb3512`.
No hosted CI assertion.

## Next order

1. **D2.2 next:** documentary repo-only source method and incremental semantics
   review: existing CLI filters and workflow bounds, approved method gap,
   reliable last-modified scope/order, overlap watermark, complete
   reconciliation and quarantine. No new provider requests, no expansion or
   inferred capabilities. Then offline synthetic incremental contract if feasible.
2. **D2.3 conditional:** independent synthetic holdout with paraphrases and
   ambiguous clauses, multi-review rubric, measured precision/recall/
   abstention and query-budget trade-offs. Real validation only if separate
   source method/rights/privacy approval, no current release.
3. D1.3 conditional capacity/retention evaluation; C1c.1/2 custody separate
   rights/method/privacy/owner/transport; C1b optional original ZIP quarantine
   remains distinct (expiry not rechecked), C1d and derivative/release HOLD.

Preflight: #2532 merged; 23 older open PR file sets reviewed, older central
overlap REVIEW, #1072 source policy/#1073 data/#466 case handling data
untouched. Concurrent #2533 merged before publication; compared changed
paths (only AI_HANDOVER and infrastructure plan), reread three main docs at
`7a888003de4f817d8bd2067825849f0e0a5f2106` and confirmed entire previous handover intact.
Additive central checkpoint on fresh main, source/data overview unchanged
(no source or production status change). No auto-merge.
