"""One-shot synthetic consultant exception; never creates operational authority."""
from dataclasses import dataclass
from threading import Lock

from project_manager_ai_activation import _fixture_id, _time
from project_manager_ai_routing import (
    Task, Settlement, task_sha256, _check, _ident, _sha, _hash, _amount, _currency,
)
from project_manager_ai_responsibility import ALWAYS_DENIED

# Advice/drafts only, no project access or delegation.
CAPABILITIES = frozenset({"synthetic_review", "sanitized_review", "analysis_draft",
                          "patch_draft", "test_draft", "method_draft"})
DATA_CLASSES = frozenset({"synthetic", "public", "sanitized"})
MAX_MANDATE_SECONDS = 7 * 86400


@dataclass(frozen=True)
class Mandate:
    task: Task
    provider_id: str
    model_version: str
    owner_id: str
    rubric_sha256: str
    data_release_sha256: str
    provider_terms_sha256: str
    issued_at: int
    expires_at: int


@dataclass(frozen=True)
class OwnerConsent:
    owner_id: str
    mandate_sha256: str
    approved: bool


@dataclass(frozen=True)
class Delivery:
    mandate_sha256: str
    output_sha256: str
    rubric_sha256: str
    settlement: Settlement


@dataclass(frozen=True)
class Revocation:
    mandate_sha256: str
    reporter_id: str
    evidence_sha256: str


@dataclass(frozen=True)
class Result:
    status: str
    reservation_sha256: str | None = None
    reviewed_draft: bool = False
    execution_allowed: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False


@dataclass(frozen=True)
class Snapshot:
    result: Result
    delivery: Delivery | None
    revocation: Revocation | None
    reviewed_at: int | None
    held_tokens: int
    held_cost_micros: int
    spent_tokens: int
    spent_cost_micros: int


def mandate_sha256(m):
    _check(type(m) is Mandate, "mandate type")
    task_sha256(m.task)
    t = m.task
    _check(all(_fixture_id(x) for x in (m.provider_id,m.model_version,m.owner_id,t.reviewer_id))
           and len({m.provider_id,m.model_version,m.owner_id,t.reviewer_id})==4
           and t.capability in CAPABILITIES and t.capability not in ALWAYS_DENIED
           and t.data_class in DATA_CLASSES and t.input_cleared is True
           and t.token_reservation > 0
           and all(_sha(x) for x in (m.rubric_sha256,m.data_release_sha256,m.provider_terms_sha256))
           and _time(m.issued_at) and _time(m.expires_at)
           and 0 < m.expires_at-m.issued_at <= MAX_MANDATE_SECONDS, "consultant scope")
    return _hash(m)


class ConsultantFixture:
    """One exact mandate, one reservation and one independently reviewed draft.

    No Grant, promotion, qualification history or model comparison is needed.
    This is trusted synthetic input and a local accounting example only; it is
    not a shared operational budget or authorization boundary.
    """

    def __init__(self,mandate,retained_mandate_sha256):
        pin = mandate_sha256(mandate)
        _check(pin==retained_mandate_sha256,"mandate pin")
        self._m,self._pin=mandate,pin
        self._reservation=None
        self._delivery=None
        self._reviewed_at=None
        self._revocation=None
        self._hold=None
        self._last=0
        self._lock=Lock()

    def _clock(self,now):
        _check(_time(now),"fixture clock")
        if now<self._last:
            self._hold=self._hold or "clock_hold"
        self._last=max(now,self._last)
        if self._last>=self._m.expires_at:
            self._hold=self._hold or "expired_hold"

    def _result(self,now):
        if self._revocation is not None:
            status="revoked_hold"
        elif self._hold:
            status=self._hold
        elif self._delivery is not None:
            status="synthetic_reviewed_draft"
        elif self._reservation is not None:
            status="synthetic_consultant_reserved"
        elif now<self._m.issued_at:
            status="not_yet_valid"
        else:
            status="owner_required"
        return Result(status,self._reservation,status=="synthetic_reviewed_draft")

    def reserve(self,now,consent=None):
        with self._lock:
            self._clock(now)
            r=self._result(now)
            if r.status!="owner_required":
                return r if self._reservation is None or self._revocation or self._hold else Result("duplicate_hold")
            if (type(consent) is not OwnerConsent or consent.owner_id!=self._m.owner_id
                    or consent.mandate_sha256!=self._pin or consent.approved is not True):
                return Result("owner_hold")
            self._reservation=_hash(consent)
            return self._result(now)

    def settle(self,delivery,now):
        _check(type(delivery) is Delivery and delivery.mandate_sha256==self._pin
               and _sha(delivery.output_sha256) and delivery.rubric_sha256==self._m.rubric_sha256,
               "delivery scope")
        s=delivery.settlement
        _check(type(s) is Settlement and _ident(s.task_id) and _sha(s.approval_sha256)
               and s.independent is True and type(s.outcome) is str
               and s.outcome in ("passed","failed","disputed","critical")
               and (s.tokens is None or _amount(s.tokens))
               and (s.cost_micros is None or _amount(s.cost_micros))
               and _currency(s.currency) and _sha(s.evidence_sha256),"settlement schema")
        with self._lock:
            t=self._m.task
            _check(self._reservation is not None and self._delivery is None
                   and s.task_id==t.task_id and s.approval_sha256==self._reservation
                   and s.reviewer_id==t.reviewer_id,"review binding or replay")
            self._clock(now)
            self._delivery=delivery
            if s.outcome=="critical":
                self._hold="critical_hold"
            elif not self._known():
                self._hold="usage_hold"
            elif s.tokens>t.token_reservation or s.cost_micros>t.cost_reservation_micros:
                self._hold="overrun_hold"
            elif s.outcome!="passed":
                self._hold=self._hold or "review_hold"
            result=self._result(now)
            if result.reviewed_draft:
                self._reviewed_at=now
            return result

    def revoke(self,revocation):
        _check(type(revocation) is Revocation and revocation.mandate_sha256==self._pin
               and revocation.reporter_id in (self._m.owner_id,self._m.task.reviewer_id)
               and _sha(revocation.evidence_sha256),"revocation binding")
        with self._lock:
            _check(self._revocation is None,"revocation replay")
            self._revocation=revocation
            return self._result(self._last)

    def _known(self):
        if self._delivery is None:
            return False
        s=self._delivery.settlement
        return s.tokens is not None and s.cost_micros is not None and s.currency==self._m.task.currency

    def snapshot(self,now):
        with self._lock:
            self._clock(now)
            t=self._m.task
            held=self._reservation is not None and not self._known()
            s=self._delivery.settlement if self._known() else None
            return Snapshot(self._result(now),self._delivery,self._revocation,self._reviewed_at,
                            t.token_reservation if held else 0,t.cost_reservation_micros if held else 0,
                            s.tokens if s else 0,s.cost_micros if s else 0)
