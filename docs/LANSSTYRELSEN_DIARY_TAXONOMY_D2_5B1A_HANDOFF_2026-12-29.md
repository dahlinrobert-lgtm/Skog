# D2.5b1a — exact reviewer-only handoff, pending reviewer selection

Owner B (2026-12-29) continues offline without new authority contact.
#2633 verified merged at 11e3f9adc9c20e0b9b7261c95b0ab03a2246d7ff,
regular PR customer UI and snapshot store CI succeeded. Three main docs
read. Shared P0.3c is separate; D1.4b prior compaction work retained.
No actual source data, mail, reviewer dispatch or inference.

## Two exact reviewer inputs (unchanged)

| File | Bytes | SHA-256 |
|---|---:|---|
| diary_nature_title_d25_review_packet.json | 10589 | f29c9adf407f8529b8642a67e0ef163e2de83584cc13d3886c51487db6f795bd |
| LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md | 3129 | f998d5aac9afc14d73f615b35faefa803c2c14dd96d4a5e22eab0c8c7816eae6 |

Exact Git source blobs at reviewed revision: packet
cc3c861195f387f77ea68a8913a3fafa91974499; rubric
c2389ab0116bee02850601499fe579fd5978012b. Only 96 ordered J001–J096
invented title/ID rows; no truth labels, stratum distribution or predictions
in packet. The rubric provides the fixed Swedish decision taxonomy and
receipt format, no case answers. Preserve original LF bytes. Give reviewer
only these two files and their two hashes; not this plan, repository links,
preregistration, provisional labels, classifier source, development chat or
model results. The owner can download the exact files separately and pass
copies manually. No model transfer or service selection assumed.

## Executable handoff rehearsal

New standalone `scripts/diary_nature_title_d25_review_handoff.py` uses the
existing D2.5b0 title-only validator, reads only the two exact pinned input
files, creates new local directory (never overwrites), writes exactly two
files and reads back the bytes. Extra/missing/mutated files or symlink
outputs fail, source-pin mismatch stops before directory creation. No
zip archive, hidden result or third file; owner receipt is stdout only,
all dispatch/independence/gold/scoring/production flags false.
No remote transfer, cryptographic reviewer identity, durable custody or
hostile file-system boundary. Trusted local scratch only; no automatic
cleanup/retry of partial writes. No reviewer access is provided by this tool.

Owner-side optional offline command from repo root (new absolute directory,
not existing Git tree; the module form is required):
```sh
python -B -m scripts.diary_nature_title_d25_review_handoff --prepare /absolute/new-review-directory
```
Only send complete, verified copies after a separate owner decision.
The output does not approve any dispatch or actual classification.

Six new tests +12 existing intake tests = 18/18 local PASS; compileall
PASS. Five inherited Git blobs matched in disposable directory, deliberately
no provisional-label file, classifier, other fixtures or results present.
Actual 2/2 handoff file bytes verified locally, 0/96 independent labels,
0 inference and 0 gold freeze. Full old broader suite not rerun. No hosted
CI yet. Eight selected workflow files read, census-to-main compare 105
changed files and no workflow changes; new test path matches snapshot
tests, handover matches customer UI; diary live paths do not match selected
filters. No workflow changes/dispatch or global pause proof.

## Next decision — D2.5b1b reviewer

Preferred truly independent qualified human, or explicitly authorized
separate model/reviewer lane with no prior development context (e.g. owner
manually uploads only the two files in a clean session). Another model
name, self-attestation or new chat alone does not establish independence.
Owner chooses reviewer, exact scope and any cost beforehand. No real data,
external source retrieval, repository browsing or expanded scope. Propose
one independent complete receipt, all 96 rows in original order, role/alias
and explicit attestations; no automatic retry or alternative reviewer.
If independence cannot be established, retain advisory result separately,
never freeze as independent gold. Custody of exact reply and reviewer
identity/attestation separately verified and reviewed before D2.5b0 intake.
Do not publish private reviewer details or actual response in Git without
separate decision. Contradictions or uncertainty require distinct reviewer
adjudication and later explicit freeze. D2.5b2 scoring remains HOLD.
No contact with Länsstyrelsen, other source, or real acquisition/deployment
under owner B; P1c, actual geocoding, AIV, Life2Taiga and browser gates unchanged.
