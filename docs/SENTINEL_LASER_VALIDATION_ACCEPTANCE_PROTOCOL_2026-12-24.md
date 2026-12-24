# Sentinel / laser – validation sample and acceptance protocol (16c)

**Work ID:** SAT-LASER-16C-VALIDATION-PROTOCOL. **Status:** proposed protocol for owner review; not a frozen evaluation intent, approval, sampling frame, actual score, or release decision. 2026-12-24.

## 1. Baseline and distinction between three trials

PR [#2231](https://github.com/dahlinrobert-lgtm/Skog/pull/2231) merged at `43959b678ca8e995076c78d3477ead44b98bae33`; PR Sentinel independent reference synthetic contract, customer UI and snapshot workflows succeeded on attempt 1. The [holdout replay](../scripts/sentinel_reference_laser_holdout_candidate_contract.py) and [metric bridge](../scripts/sentinel_reference_laser_holdout_metric_contract.py) verify invented group/receipt/disposition consistency, not independent truth, locked timing, actual model execution or accuracy. Actual independent labels remain 0 positive / 0 negative on the documented evidence; no new reference data read.

| Trial | Objective | Current boundary |
|---|---|---|
| 15a–15d engineering pilot | Read and QA one exact local raster and, if a distinct valid delivery exists, compare its two-date pair; private retention/recovery | No actual geographic nomination, raster receipt, archive or recovery. A one-cell sample is not a validation cohort. |
| Existing Luleå/Boden reference feasibility | Determine whether independent labels and matched controls can be obtained blind with known product, acquisition and coverage | At most 5 potential positives + 5 matched potential controls; no real slots selected; shortages retained. Not sample adequacy or a performance target. |
| Future 16d evaluation | Estimate class-specific detection, confusion, coverage and uncertainty for the **predefined** eligible population | No approved sample size, frame, precision target, model or evaluation authority. Never extrapolate the first two trials or synthetic data to this one. |

This supplements, not replaces, [independent reference design](SENTINEL_INDEPENDENT_REFERENCE_DESIGN_2026-12-09.md), [transition gate](SENTINEL_REFERENCE_TRANSITION_GATE_2026-12-17.md), [coastal scope](SENTINEL_ORTHOPHOTO_LULEA_BODEN_PILOT_SCOPE_2026-12-18.md), [forest frame plan](SENTINEL_LULEA_BODEN_FOREST_FRAME_FEASIBILITY_2026-12-18.md) and [laser owner runbook](SENTINEL_LASER_OWNER_ONE_SHOT_RUNBOOK_2026-12-19.md). The older 20–30 + matched controls suggestion is a broader methodology trial, not authorization or a statistically sufficient cohort; the later 5+5 feasibility cap governs the current pilot.

## 2. Frame and independent truth before actual sampling

Keep the existing pilot bounds: municipality codes 2580 (Luleå) and 2582 (Boden), independently reviewed coastal study mask and pre-event forest frame, reported-date anchors 2022–2025, fixed feasibility as-of 2026-12-18, existing minus 60 / plus 360 day window with end strictly before cutoff (latest anchor 2025-12-22). These are feasibility parameters, not a new production event-time model or a new selection. The completed-harvest candidate backup and planned-harvest notification archive are distinct; the historical 692/939 notification counts must not be used as completed-event positives. The real frame and historical forest eligibility remain unverified.

- Freeze eligibility definition, geography, forest population, group construction, sampling design, strata, frame/source identities and omission rules before looking at holdout predictions and before choosing by imagery availability. Candidate positives and matched controls are not already true positive/negative labels. Retain all selected slots, shortages, attempts, ineligible/unknown rows and reasons.
- Independent truth: prefer separately acquired field or aerial before/after evidence, with original product/capture provenance, time interval, same-area coverage, quality and rights. A reference input reused by the evaluated model is not independent. An administrative boundary, harvest notification/completed register, absence of an event, Sentinel/Satmosaik input, tree-height change used as input or mere metadata availability is not independent proof of a class. Laser can support frame/feature work, but cannot independently label a model that uses it.
- Positive change must have a reviewed interval wholly within the evaluation window; stable controls must bracket the full window and have independently reviewed stability. Preserve actual acquisition ranges and uncertainty (including mosaic contributors), not assumed file or publication dates. No shortening the window or substituting a favourable scene/slot after a miss.
- Two separately authorized blinded reviewers use only permitted independent evidence, never score, candidate decision, or source-derived target label. Record votes, disagreements, adjudication and indeterminate result. Distinguish clearcut, thinning and stable only when subtype/stability is actually supported. Harvest unspecified, selective/partial harvest without verified thinning, storm, other/mixed change and uncertain/unsupported cases stay explicit.
- Group unit is a single independently auditable event/control site or linked dependency component, not a pixel, overlapping polygon, scene or repeated date. Use the existing transitive group/leakage and blind-review architecture; require reviewed physical/spatial/acquisition connections, disjoint development/calibration/holdout groups and separately documented temporal separation. Unknown dependency is not independence. No group splitting to increase n, and no fit/tune/retry based on holdout outcome.

## 3. Design for the larger evaluation, not a pilot expansion approval

Before sampling, define the estimand and eligible population: operational area/time period, forest definition, accepted observation opportunity/availability, group unit, target class and time-window endpoint. The evaluation design must separate:

- A probability-based or otherwise justified representative sample to estimate rates in the declared population. Retain selection probabilities, strata/population totals, allocation, weights and all nonresponse. Any claim beyond these limits is prohibited; a selected/matched/enriched set cannot establish population prevalence, population precision or national generalization.
- Class/condition-enriched challenge cohorts (clearcut, thinning, stable, storm, selective/partial harvest, mixed/other change). Report these separately unless a predeclared supported population weighting scheme justifies combination. Include rare/ambiguous cases; absent strata are unknown, not zero risk.
- Predeclared strata for region/forest and treatment type, size/shape, year/season, terrain, scan/acquisition group and observation suitability. Bounded feasible allocations, minimum independent groups per required stratum, shortfall and clustering rules must be frozen after feasibility/cost review and before held-out outcomes. No arbitrary quota or boundary chosen here.

Sample-size plan must use the anticipated rate/uncertainty for each **independent group denominator**, desired interval width or lower/upper acceptance limit, confidence level, expected reference support, model abstention/missingness, stratification, clustering/design effect and nonresponse. Estimate feasibility using method pilot or development/calibration evidence only; do not use holdout results to reset sample size or targets. Unequal weights or clustered observations require an appropriate survey/cluster uncertainty method; if its assumptions or number of independent groups fail, interval/decision is unavailable. Even zero observed misses/false alerts never proves zero risk. A point estimate with no interval or a small/empty denominator cannot pass. No numerical confidence level, sample size, margin, target or minimum coverage adopted yet; owner-reviewed and methodologically justified decision required.

## 4. Outcome accounting and candidate-only metric semantics

Use the existing [two-class metric](../scripts/sentinel_reference_laser_two_class_metric_contract.py) / custody chain as a synthetic baseline, not a production evaluator. Count every predeclared holdout group once in an explicit flow: planned, missing selection/eligible evidence, supported reference (known/challenge/uncertain) or unsupported reference, candidate outcome (clearcut/thinning/abstain/missing), review exclusions. Retain raw independent prediction provenance even when reference is unsupported; these are not scored reference truths. The ledger must reconcile totals at each stage, including when a group has no model result. Do not mix calibration into held-out denominators.

| Required view | Numerator / denominator, with explicit counts | Interpretation |
|---|---|---|
| Reference support | Supported reference groups / all planned evaluation groups (also report selected and complete denominators) | Availability/selection limitation, not model accuracy |
| Prediction availability | Present valid replay/prediction / all planned groups | Distinct from deliberately undecided/abstained; broken replay/receipt is invalid, not abstention |
| Candidate coverage | Report three distinct ratios: supported-reference candidate decisions / supported references; same supported numerator / all planned groups; all raw candidate decisions (including unsupported reference) / all planned groups; stratify separately | Candidate-only coverage, not accuracy. The first two reconcile to existing metric semantics (within its selected test scope); the third uses separate prediction provenance. Do not equate these when references are unsupported. |
| Class-specific recall | Correct target-class candidate / all independently supported target-class groups, including abstentions/missing | End-to-end detection in the evaluated group cohort; decided-only recall is a separate conditional diagnostic |
| Class-specific precision | Correct target-class candidates / all target-class candidates with supported known truth, plus expanded challenge report | Known-class conditional measure; separately report alerts with supported challenge/uncertain or missing reference; no population precision from enriched/matched sample without defensible design |
| Stable-control alert rate | Either candidate class / all independently supported stable groups; per-class numerators and abstain/missing separately | Stable false-alert burden in tested controls; not absence of all real change in surrounding forest |
| Challenge alert rate | Each candidate class and either candidate / each supported challenge stratum; include abstain/missing | Do not pool storm, selective/partial harvest, other/mixed change or uncertain subtype into stable; never infer subtype from general harvest truth |
| Uncertainty | Point, numerator, denominator, interval/method and applicable weights/independent group counts for each required estimate | Unsupported, undefined or invalid estimates marked unavailable, not zero or perfect |

Existing candidate-only one-vs-rest metric's competing candidate is a decided non-target, not a validated stable/no-change output. Its decided-only specificity and all-supported-negative specificity therefore cannot be treated as operational stable-forest specificity; an abstention is neither a true negative nor a no-change prediction. A production metric/report must explicitly distinguish stable false alerts, challenge errors, unknown results and decision coverage. No threshold tuning on test. Publish no customer-visible certainty percentage from synthetic counts, conditional known-class precision, or unsupported observations.

## 5. Separate pre-execution and release decisions

| Gate | Mandatory evidence | Current disposition |
|---|---|---|
| A: real data and rights | Exact product, scope, permitted storage/processing/derived label/commercial use/customer visibility separately; private capacity/custody and safe runtime/source/transport; exact acquisition dates/extent and QA | HOLD (no actual source or archive approval here) |
| B: sample/reference readiness | Actual reviewed forest frame/mask, candidate and independent control frames, selected group ledger, design/strata/dependencies, blinded review and negative stability, known reference provenance/label rules; approved minimum denominator and shortfall policy | HOLD, 0/0 eligible actual labels documented |
| C: frozen evaluation intent | Exact independent holdout scope kept confidential from prediction, resolved dependency isolation, model/input/policy bytes and approved metric/uncertainty plan with thresholds; durable prior intent/time and one-use result custody; distinct owner authorization | HOLD; synthetic hashes/fixture sequence do not establish this |
| D: evaluation evidence | Complete results, class/stratum metrics, raw coverage/abstention/missing/unsupported counts, uncertainty and comparison with every predeclared threshold; deviations/insufficient denominators HOLD | Not run |
| E: actual release | Separate owner review of evidence/risks, applicable rights and F03/F04, operational monitoring and safe customer representation | Not authorized |

Any unknown prerequisite, invalid chain, missing required class/stratum, invalid uncertainty/denominator, unreconciled count or threshold miss retains HOLD. No silent replacement, automatic re-run, lowered threshold or release. New model/threshold/design requires a new separately approved evaluation and independent holdout. Pilot results may justify design changes for a future cohort *before* that cohort is locked, not acceptance by reuse.

## 6. Decisions to resolve before the actual validation cohort is locked

Record in the existing evaluation-intent/custody lineage, not this proposal as an alternate source of truth:

| Decision | State |
|---|---|
| Target population, estimand, frame/forest definition, geographic/time scope beyond 5+5 | UNSET; reconcile with feasibility and source rights |
| Group sampling/strata/allocation, inclusion probabilities/weights, cluster and missing-data plan | UNSET |
| Minimum independent denominators by class/required strata, sample-size rationale and expected resource envelope | UNSET |
| Classwise minimum recall/precision lower bounds and coverage/reference support; maximum stable/challenge alert upper bounds; ambiguity/missing tolerance | UNSET |
| Interval confidence level, estimator, method for sparse/clustering/weights and multiplicity where applicable | UNSET |
| Final frozen model/input/protocol identities, reviewers, independent holdout custodian, actual one-shot execution scope and expiry | UNSET |
| Customer release decision and scope | NOT AUTHORIZED |

The owner can review the design now while away from the personal PC. Approval of this document is not a real run, provider contact, fresh consent, authorization to use work equipment, threshold approval or customer release. Next: resolve the actual 15c private boundary and named paired-raster prerequisites after the personal PC is available; complete the limited 5+5 reference feasibility only under its separate access/selection/rights gates; use evidence to propose justified numerical evaluation and sample/resource decisions before 16d. No provider request, original/raster read, cloud write, new runtime, actual geographic choice, data transfer, spending or production change in this step.
