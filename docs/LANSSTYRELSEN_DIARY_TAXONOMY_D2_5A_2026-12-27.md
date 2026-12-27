# D2.5a — preregister fresh synthetic title evaluation, before inference

2026-12-27. [#2547](https://github.com/dahlinrobert-lgtm/Skog/pull/2547) verified merged at `f3155fd3dbdba67a3f4aa1f519abab34b9d95d21`. [D2.4](LANSSTYRELSEN_DIARY_TAXONOMY_D2_4_2026-12-27.md) remains development regression on the consulted D2.3 fixture. **PRE-INFERENCE FREEZE ONLY; quality HOLD.** No new title inference, independent label review, real source or source requests, private access, changed search terms, classifier edits or customer use. D2.5a separates the irreversible freeze from D2.5b scoring. The development author wrote titles and draft labels; no claim of independent authoring or independent labels.

## Frozen review packet and provisional design

- [Review packet, titles only](../tests/fixtures/diary_nature_title_d25_review_packet.json): 96 invented Swedish titles, shuffled order fixed before any inference (seed 251225), 10,589 bytes, SHA-256 `f29c9adf407f8529b8642a67e0ef163e2de83584cc13d3886c51487db6f795bd`. IDs J001–J096; no gold, strata, model predictions or retrieval outcomes in this packet.
- [Separate provisional labels](../tests/fixtures/diary_nature_title_d25_provisional_labels.json): bound to exact packet SHA-256, 11,742 bytes, SHA-256 `caf08640e059396ae7c07830e6ebd0af3317d784f9abb1bec86a32a150fc0fdc`. **Same-author draft, not reviewed gold.** Never give this file to a blind reviewer before receiving their independent labels; it is in the repo for audit, so the reviewer must deliberately be given only the title packet and rubric, and attest not having read it or model code/results. No secrecy or blinding guaranteed merely by separate files.
- 36 provisional candidate (12 explicit, 18 paraphrase, 6 multitag); 36 provisional REVIEW (9 negative, 9 admin, 9 mixed, 9 ambiguous); 24 provisional NO_SIGNAL (8 conventional, 8 lexical, 8 unrelated). Six strong topics, seven provisional occurrences each (42 topic assignments including six two-topic cases). Includes novel action phrasing, nearby unrelated context, negation, compounds, unusual dash/case/combining Unicode, an intentionally truncated title and mixed commercial context. Designed challenge, not a random/representative sample or actual case reconstruction. Exact normalized overlap with 76 D2.3 titles and valid string literals in D2.1 development/D2.4 regression test files: 0. No claim of semantic dissimilarity, all possible training exposure or reviewer independence.
- [Pre-inference integrity inspector](../scripts/diary_nature_title_d25_preregistration.py) pins eight files, including both classifiers, old fixture and relevant tests/old evaluator; validates exact schema/label identity/strata/coverage, normalized uniqueness and lexical overlap via AST and prior fixture, without importing classifiers. Reports counts, the *predeclared* thresholds below and HOLD, inference count zero; no model scoring function or real release grant. Pins freeze byte identity; not external authentication. Existing D2.1/2.3/2.4 code/fixtures unchanged.

## Independent review protocol (before inference)

Give reviewer(s) **only** the review packet and this rubric subsection, not the provisional class distribution, labels, classifier code or predictions. Ask a qualified independent human reviewer or explicitly owner-authorized independent review lane, not the development author. If unavailable, keep D2.5b quality HOLD. A separate owner decision may permit exploratory same-author scoring after freeze; it still cannot satisfy independence. This work does not dispatch a reviewer, send a packet off-platform or authorize a paid model.

Rubric (title-only, never establish an action has occurred or any legal decision/location):

- **CANDIDATE:** explicit/concretely paraphrased proposed or described nature-care/restoration/protection action and plausible purpose, not administrative/negative/mixed/unclear. Tag all supported strong topics only: `burn` nature conservation fire, `wetland` hydrological restoration, `watercourse` stream restoration/passage, `forest_care` conservation-oriented tree/stand care, `habitat_care` specific habitat/species care, `area_protection` formal/intended protective area or agreement. Stratum explicit / paraphrase / multitag (multitag if more than one topic).
- **REVIEW:** relevant but uncertain, ambiguous, negative/withdrawn/postponed, administrative, mixed or incomplete; distinguish strata negative / administrative / mixed / ambiguous. If multiple caution types, pick strongest using negative > administrative > mixed > ambiguous; no strong tags in the label when not candidate. Scope of negation must be assessed from title alone; if uncertain, abstain.
- **NO_SIGNAL:** conventional water works or production, lexical coincidence or unrelated work without a concrete nature-care signal; stratum conventional / lexical / unrelated. No strong tags. NO_SIGNAL never means cancellation/absence.
- Return exactly packet SHA-256, reviewer identifier/role and independence attestation, 96 ordered rows with ID, disposition, stratum, topic list and brief title-based rationale (no outside/live material). Distinguish reviewer uncertainty. No new titles or excluded difficult cases.
- Before inference: validate exact 96-identity coverage, schema and no duplicates, freeze reviewed labels/receipt hashes, independently reconcile disagreements with draft labels (all changed IDs and justified reasons retained; no dropping cases). Ideally second independent adjudicator for disagreements; absent qualified adjudication, disputed cases remain unresolved and confirmatory score HOLD, not silently mapped to draft. Final gold reviewed labels and strata, frozen before inference, supply denominators, not the draft class counts. Reconfirm exact classifier and preregistration pins after merge. No model result visible to reviewer. Any new/changed title or classifier/rubric/gate after inference requires a fresh holdout/version; no reusing the present set as confirmatory.

## Predeclared synthetic quality gate (before results)

All ratios evaluated by exact integer comparisons (not rounded displayed percentages); every denominator must be positive, each required stratum/topic present, exact one prediction per ID and no invalid result. Report counts and ratio for both models, D2.1 baseline and D2.4 candidate. D2.4 must meet ALL proposed synthetic thresholds with independent reviewed gold before synthetic gate can be considered; baseline descriptive, no post-score threshold changes, no production authority. Topic metrics use six strong tags only (weak context tags separately reported), and count a success only when the gold candidate is predicted candidate with required tag(s). These are project proposal thresholds, not estimated provider accuracy or SLA.

| Metric / denominator | Gate |
|---|---:|
| True candidates / all predicted candidates (precision) | >=90% |
| Correct predicted candidates / all gold candidates (recall) | >=80% |
| Candidate or REVIEW / all gold candidates (candidate+review recall) | >=95% |
| Predicted REVIEW / all gold REVIEW | >=80% |
| Predicted NO_SIGNAL / all gold NO_SIGNAL | >=85% |
| Exact strong topic set AND candidate / all gold candidates | >=75% |
| Correct candidate / gold candidate paraphrases | >=70% |
| Exact strong topic set AND candidate / gold multitag candidates | >=65% |
| Correct candidate with each expected topic / all gold candidates with that topic, each of six separately | >=70% |
| Gold negative/admin/mixed REVIEW predicted candidate | 0 |
| Gold NO_SIGNAL predicted candidate | 0 |
| Action/legal/location/notification authority true; missing/duplicate prediction | 0 |

Always report the complete confusion matrix, per-stratum counts, all disagreements and candidate/review/no-signal coverage; review/abstention vs outright misses separately. Report overall and topic exact/tag extra/missing counts; each reviewed gold candidate denominator includes those missed or abstained. Report descriptive Wilson 95% intervals for proportions with a clear caveat that these are synthetic challenge cases authored by same developer, not an iid sample or inferential field performance. Zero unsafe count does not prove zero future errors.

Retrieval is deliberately separate: retain the exact D2.3 three nested literal-proxy budgets (existing 2, existing + direct 8 =10, existing + all 13 =15), no new query phrases, no calls. Report union, overlap, per-term increment, gold positive retrieval, end-to-end candidate intersection and missed by retrieval versus classifier for each; require set nesting and exact reconciliation. Do not mix retrieval and classifier precision/recall, impose a source recall/SLA or claim that literal matches represent provider search. No numeric retrieval-quality gate can be justified here; a failed nesting/accounting is HOLD for evaluation integrity.

## Validation and next steps

10 new structural/pre-inference test methods PASS; 172 previous regression methods PASS (84 diary, 69 observation, 7 action leads, 12 P1b); total 182/182 local PASS, compileall PASS. The previous regression suite scores only old material, not the new packet. No new fixture inference was performed and there is no D2.5 result. No workflow/dedicated hosted selection claim.
- D2.5b: first verify merged freeze, obtain independent reviewer receipt and reconcile, then separately score pinned models exactly once on frozen reviewed set and report thresholds/limitations. Until then quality HOLD. If reviewer not available, continue **LST-P1c-preflight** (repo-only bounded sampling plan) or conditional D1.4 rather than consume test set prematurely. Actual P1c sample, source access/custody and production release remain separate HOLD gates.
