"""P0.2b: inspect invented qualitative assessment metadata, never decide law.

No I/O, source records, free-text findings, real grants or storage. The
independently supplied fixture envelope is not authenticated evidence.
"""
from dataclasses import dataclass
import hashlib

from scripts import shared_field_privacy_rehearsal as p01

RUBRIC_SHA256 = "abeba888efada0b9e1bc73c58b51957d4fb94e39b9ef17793b433ca4bb0bdba5"
DIMENSIONS = ("access_method", "license_contract", "law_privacy",
              "security_retention", "quality_freshness", "recipient")
# The reasons describe reviewer-asserted fixture metadata, not our legal view.
RULES = {
    "CLEAR_SUPPORT": {"documented_support": ("binding", "documentary", "fact")},
    "CONDITIONAL_SUPPORT": {"conditions_open": ("binding", "documentary"),
                            "conditions_verified": ("binding", "documentary")},
    "QUALITATIVE_REVIEW": {"balancing_needed": ("documentary", "fact", "guidance"),
                            "less_intrusive_alternative": ("documentary", "fact", "guidance"),
                            "interpretation_needed": ("documentary", "fact", "guidance")},
    "INSUFFICIENT_EVIDENCE": {"missing_evidence": ("none",),
                              "stale_evidence": ("binding", "documentary", "fact", "guidance"),
                              "conflicting_evidence": ("binding", "documentary", "fact", "guidance")},
    "CLEAR_RESTRICTION": {"binding_restriction": ("binding",)},
}
JOURNAL_RECEIPTS = ("purpose_necessity", "alternatives", "risk_before_after",
                    "mitigation_residual", "roles_review", "revision")
SURFACES = (p01.FIXTURE_SURFACE, "synthetic_customer_candidate")
COMBINATION_PURPOSE = "fixture_combination_review"


@dataclass(frozen=True)
class Scope:
    uses: tuple  # exact P0.1 UseKey instances
    combination_purpose: str | None = None


@dataclass(frozen=True)
class Finding:
    dimension: str
    status: str
    reason: str
    evidence_kind: str
    receipt: str | None
    reviewed_tick: int
    expires_tick: int
    conflicting_receipt: str | None = None


@dataclass(frozen=True)
class Journal:
    scope: Scope
    rubric_sha256: str
    policy_sha256: str
    findings: tuple
    review_receipts: tuple
    benefit: str
    alternative_review: str
    risk_before: str
    residual_risk: str
    revision: int
    review_until_tick: int


@dataclass(frozen=True)
class JournalResult:
    gate: p01.Result
    # Fixed vocabulary only; never echo source keys, receipt bytes or input prose.
    findings: tuple = ()
    recorded_restriction: bool = False
    evidence_gap: bool = False
    qualitative_review: bool = False
    conditions_open: bool = False
    alternative_available: bool = False


def _scope(index, scope):
    p01._need(type(scope) is Scope and type(scope.uses) is tuple
              and 1 <= len(scope.uses) <= 8, "scope_shape")
    keys = scope.uses
    for use in keys:
        p01._need(type(use) is p01.UseKey and all(
            p01._token(getattr(use, name)) for name in p01.KEYS), "use_key_shape")
        p01._need(use.product_version == p01.FIXTURE_VERSION
                  and use.recipient_or_surface in SURFACES
                  and use.operation in p01.OPERATIONS, "not_fixture_context")
        located = index.get((use.source_id, use.view, use.field_path))
        p01._need(located is not None, "unknown_field")
        p01._need(use.purpose_id == p01.CLASSES[located[0]][0], "purpose_mismatch")
    p01._need(len(set(keys)) == len(keys), "duplicate_use")
    if len(keys) == 1:
        p01._need(scope.combination_purpose is None, "unexpected_combination")
    else:
        p01._need(type(scope.combination_purpose) is str
                  and scope.combination_purpose == COMBINATION_PURPOSE,
                  "combination_scope_required")
        # No wildcard or implied transfer of purpose/recipient/operation.
        p01._need(len({(k.operation, k.recipient_or_surface) for k in keys}) == 1,
                  "mixed_combination_surface")


def _finding(finding, dimension, as_of):
    p01._need(type(finding) is Finding and type(finding.dimension) is str
              and finding.dimension == dimension
              and all(type(x) is str for x in
                      (finding.status, finding.reason, finding.evidence_kind)),
              "finding_shape")
    choices = RULES.get(finding.status, {}).get(finding.reason, ())
    p01._need(finding.evidence_kind in choices, "status_evidence_mismatch")
    start, end = finding.reviewed_tick, finding.expires_tick
    p01._need(p01._tick(start) and p01._tick(end) and start <= as_of
              and start < end, "finding_time")
    if finding.reason == "stale_evidence":
        p01._need(end <= as_of, "not_stale")
    else:
        p01._need(as_of < end, "stale_requires_evidence_gap")
    if finding.reason == "missing_evidence":
        p01._need(finding.receipt is None, "missing_evidence_receipt")
    else:
        p01._need(p01._digest(finding.receipt), "finding_receipt")
    if finding.reason == "conflicting_evidence":
        p01._need(p01._digest(finding.conflicting_receipt)
                  and finding.conflicting_receipt != finding.receipt,
                  "conflicting_receipts")
    else:
        p01._need(finding.conflicting_receipt is None, "unexpected_conflict")


def _journal(index, journal, as_of):
    p01._need(type(journal) is Journal
              and type(journal.rubric_sha256) is str
              and journal.rubric_sha256 == RUBRIC_SHA256
              and type(journal.policy_sha256) is str
              and journal.policy_sha256 == p01.POLICY_SHA256, "journal_pin")
    p01._need(p01._tick(as_of) and p01._tick(journal.revision)
              and journal.revision > 0 and p01._tick(journal.review_until_tick)
              and as_of < journal.review_until_tick, "journal_review_time")
    _scope(index, journal.scope)
    p01._need(type(journal.findings) is tuple
              and len(journal.findings) == len(DIMENSIONS), "dimension_coverage")
    for dimension, finding in zip(DIMENSIONS, journal.findings):
        _finding(finding, dimension, as_of)
    p01._need(type(journal.review_receipts) is tuple
              and len(journal.review_receipts) == len(JOURNAL_RECEIPTS),
              "journal_receipt_coverage")
    for name, pair in zip(JOURNAL_RECEIPTS, journal.review_receipts):
        p01._need(type(pair) is tuple and len(pair) == 2 and type(pair[0]) is str
                  and pair[0] == name and p01._digest(pair[1]), "journal_receipt")
    receipts = [pair[1] for pair in journal.review_receipts]
    receipts += [r for f in journal.findings
                 for r in (f.receipt, f.conflicting_receipt) if r is not None]
    p01._need(len(set(receipts)) == len(receipts), "duplicate_receipt")
    p01._need(all(type(r) is str and r in ("low", "moderate", "high", "unknown")
                  for r in (journal.benefit, journal.risk_before, journal.residual_risk)), "risk_shape")
    p01._need(type(journal.alternative_review) is str
              and journal.alternative_review in ("less_intrusive_available",
                  "not_resolved", "no_less_intrusive_identified"), "alternative_shape")
    # Risk labels are descriptive, not numeric weights; no rule reduces a
    # restriction or upgrades a missing premise based on reported risk.


def review_journal(policy_bytes, inherited_bytes, rubric_bytes, expected, candidate, as_of):
    """Validate metadata form/current context, not evidence truth or law.

    Restriction/gap/review flags coexist; no aggregate legal verdict. A
    malformed or stale optimistic assertion is unverified, not forbidden.
    """
    try:
        p01._need(type(rubric_bytes) is bytes and 0 < len(rubric_bytes) <= p01.MAX_BYTES
                  and hashlib.sha256(rubric_bytes).hexdigest() == RUBRIC_SHA256,
                  "rubric_pin")
        index = p01._index(policy_bytes, inherited_bytes)
        _journal(index, expected, as_of)
        _journal(index, candidate, as_of)
        p01._need(candidate == expected, "current_context_mismatch")
        findings = tuple((f.dimension, f.status, f.reason) for f in candidate.findings)
        return JournalResult(
            p01.Result("synthetic_journal_metadata_consistent", "ok"),
            findings,
            any(f.status == "CLEAR_RESTRICTION" for f in candidate.findings),
            any(f.status == "INSUFFICIENT_EVIDENCE" for f in candidate.findings),
            any(f.status == "QUALITATIVE_REVIEW" for f in candidate.findings),
            any(f.reason == "conditions_open" for f in candidate.findings),
            candidate.alternative_review == "less_intrusive_available",
        )
    except p01._Reject as error:
        return JournalResult(p01.Result("unverified", str(error)))
