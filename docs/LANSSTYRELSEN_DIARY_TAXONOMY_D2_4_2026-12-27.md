# D2.4 — synthetic semantic title remediation

Date: 2026-12-27. Main evidence: `c471cbe75e3812e14c02daed29a36ad2f7097484`, [#2543](https://github.com/dahlinrobert-lgtm/Skog/pull/2543) merged. [D2.3](LANSSTYRELSEN_DIARY_TAXONOMY_D2_3_2026-12-27.md) remains the original descriptive evaluation of D2.1. **Quality/release HOLD.** D2.4 is development only, not a new holdout or independent review.

## Provisional adjudication and design

The same development author examined the synthetic disagreement IDs and implemented a separately versioned `synthetic-d2.4-v1` classifier. No independent reviewer was available; gold labels were not changed. The 76 D2.3 titles are now a development set for D2.4; their original evaluation/pins remain valid for D2.1, not a fresh assessment of D2.4.

- H02–H24 paraphrase misses: recognize bounded action/context combinations (burn purpose, wetland hydrology, stream habitat, forest and habitat care). Keep existing explicit phrases and cautious title-only framing. Forest/habitat combinations require a domain purpose; clauses/coordinating conjunctions and maximum 96-character span limit cross-context composition. No general negation or dependency parser.
- H27/H30 protection paraphrases: recognize defined protection action plus explicit context; not proof of legal status. H33: separate adjacent clauses; habitat tag accepted as a candidate, forest tag missing because the explicit purpose belongs to the other clause. Retain the original multitag gold rather than silently changing it.
- H35/36/38/39, H49–51: postponement, opt-out, cancellation/removal from plan, example/information/minutes/cost review override. H43/45/46: broad or ambiguous contexts go to REVIEW. H59/61: conventional water works without ecological evidence NO_SIGNAL.
- H05: gold candidate but title-wide negation still REVIEW (negation may apply to an unrelated road; intentional abstention). Do not relax caution to fit one title. Definite negative, uncertain, administrative and mixed contexts remain REVIEW.
- D2.1/2.3 baseline scripts and fixture unchanged. Existing retrieval terms and all proposed phrases unchanged; this is classification *after* possible retrieval, not expanded provider searches. Every result is title-only and has action/legal/location/notification flags false. No actual source data, requests, storage, workflow or customer changes.

## Measured development regression

Rows are gold, columns candidate / review / no signal. Both runs use the same pinned 76 synthetic cases (34/24/18); the second is tuned on this material, so the change is not independent generalization evidence.

| Gold | D2.1 C/R/N | D2.4 C/R/N |
|---|---:|---:|
| Candidate | 18 / 2 / 14 | 33 / 1 / 0 |
| Review | 7 / 14 / 3 | 0 / 24 / 0 |
| No signal | 0 / 2 / 16 | 0 / 0 / 18 |

- Candidate precision 18/25 (72%) → 33/33; recall 18/34 → 33/34 (97.1%); candidate + review 20/34 → 34/34. Paraphrases 0/14 → 14/14; exact positive-topic sets 19/34 → 33/34 (H33 remaining). Zero observed review-to-candidate on this consulted set does not establish zero future errors.
- Original D2.1 synthetic development 58: 21/24 positive candidates initially → 24/24; 18/18 reviews and 16/16 no signal both versions.
- 9 new unittest methods; 151 prior regressions, 160/160 local PASS (84 diary, 69 observation, 7 existing action leads); compileall PASS. Added adversarial development checks of negation across clauses, administrative review, conventional work, clause separation, span, Unicode/invalid inputs, multitag and flags. No new untouched holdout, external reviewer or real data test.
- SHA-256 baseline `de5bfb741ff689766a0170b497a161d4c7494ce6f14e1b3612d4e95155225c4c`; old fixture `25fb79061f36a88cf61f7e4969563025f5ab94ded4215ee060f9c8ab7d526c6f`; new classifier `26910f2c8fd916726fc3db85202639810d30607c5a34ea3aa0843280a50f6195`; tests `bdc32a67f29eb7c6163e8b1cf633745b55a663a92900e2f2a0eaf726d321e0fb`.

## Next decision

D2.5: before any new fixture inference, freeze a distinct synthetic set, classifier/fixture pins and evaluation rubric, confirm independent title-label review and predeclare candidate precision/recall, unsafe negative/admin candidate limits, abstention, tag parity and retrieval-separation acceptance criteria. Report raw counts and uncertainty; if reviewer or preregistration unavailable, treat as exploratory and keep HOLD. Challenge novel phrasing, unrelated co-occurrence, scope of negation, compounds, title truncation, mixed commercial context, ambiguous and multi-topic cases. The heuristic can still confuse grammatical relationships or miss unseen forms. No real-data use or automatic alert derived from these scores.

Separate [LST-P1 production readiness](LANSSTYRELSEN_NATURE_PRODUCTION_READINESS_P1_2026-12-27.md) is a new workstream; no dependency on expanding query terms. D1.4 only if durable compaction/anchor limits need qualification. C1c.1/2, C1b, C1d, DERIVATIVE-C and RELEASE-D remain HOLD under existing approvals.
