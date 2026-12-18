"""Portable synthetic work checkpoint; no chat import, dispatch or authority."""
from dataclasses import dataclass

from project_manager_ai_activation import _fixture_id
from project_manager_ai_consultant import CAPABILITIES, mandate_sha256
from project_manager_ai_routing import COMMIT, _check, _hash, _ident, _sha


@dataclass(frozen=True)
class Checkpoint:
    work_id: str
    prior_task_id: str
    owner_id: str
    scope: str
    capability: str
    source_commit: str
    work_evidence_sha256: str
    next_step_sha256: str
    prior_activity: str
    prior_usage_reconciled: bool


@dataclass(frozen=True)
class ResumeOffer:
    status: str
    checkpoint_sha256: str
    mandate_sha256: str | None = None
    execution_allowed: bool = False
    grant_allowed: bool = False
    promotion_evidence: bool = False


def checkpoint_sha256(c):
    _check(type(c) is Checkpoint and _fixture_id(c.work_id)
           and _fixture_id(c.owner_id) and _ident(c.prior_task_id)
           and _ident(c.scope) and type(c.capability) is str
           and c.capability in CAPABILITIES
           and type(c.source_commit) is str
           and COMMIT.fullmatch(c.source_commit) and c.source_commit != "0"*40
           and _sha(c.work_evidence_sha256) and _sha(c.next_step_sha256)
           and type(c.prior_activity) is str
           and c.prior_activity in ("stopped", "active", "unknown", "finished")
           and type(c.prior_usage_reconciled) is bool,
           "synthetic checkpoint schema")
    return _hash(c)


def assess_resume(c, retained_checkpoint_sha256, current_main, conflict_free,
                  new_mandate):
    """Assess one caller-retained fixture, never reserve or create permission.

    The caller must supply trusted synthetic observations. Neither a hash nor
    a bool is proof of real stop, metering, clearance, freshness or identity.
    """
    pin = checkpoint_sha256(c)
    _check(pin == retained_checkpoint_sha256, "checkpoint pin mismatch")
    _check(type(current_main) is str and COMMIT.fullmatch(current_main)
           and current_main != "0"*40 and type(conflict_free) is bool,
           "observation schema")
    mandate_pin = mandate_sha256(new_mandate)
    t = new_mandate.task
    if current_main != c.source_commit:
        return ResumeOffer("stale_main_hold", pin)
    if not conflict_free:
        return ResumeOffer("conflict_hold", pin)
    if c.prior_activity != "stopped":
        return ResumeOffer("prior_activity_hold", pin)
    if not c.prior_usage_reconciled:
        return ResumeOffer("prior_usage_hold", pin)
    if not (new_mandate.owner_id == c.owner_id and t.task_id != c.prior_task_id
            and t.source_commit == current_main and t.scope == c.scope
            and t.capability == c.capability and t.data_class == "synthetic"
            and t.input_sha256 == pin):
        return ResumeOffer("binding_hold", pin)
    return ResumeOffer("fresh_owner_required", pin, mandate_pin)
