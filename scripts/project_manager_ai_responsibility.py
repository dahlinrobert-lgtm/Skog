"""Offline advisory responsibility gate; not an identity or execution boundary."""
from dataclasses import dataclass

# Categories are capabilities, not actual GitHub/Azure permissions.
CAPABILITIES = (
    frozenset({"synthetic_review"}),
    frozenset({"sanitized_review"}),
    frozenset({"patch_draft", "test_draft"}),
    frozenset({"isolated_branch_proposal"}),
    frozenset({"coordinate_approved_work"}),
)
# Proposed minimum number of consecutive, independently reviewed cases.
MIN_CASES = (0, 3, 5, 10, 15)
ALWAYS_DENIED = frozenset({
    "merge", "main_write", "production", "secrets", "restricted_data",
    "external_send", "grant_access", "change_primary", "spend"
})


@dataclass(frozen=True)
class Grant:
    # Must originate from the owner-approved register, never model output.
    model_id: str
    scope: str
    level: int = 0
    active: bool = False
    suspended: bool = False


@dataclass(frozen=True)
class Review:
    case_id: str
    model_id: str
    scope: str
    level: int
    passed: bool
    independent: bool
    critical_failure: bool = False


def valid_grant(grant):
    return (
        isinstance(grant, Grant)
        and isinstance(grant.model_id, str) and bool(grant.model_id.strip())
        and isinstance(grant.scope, str) and bool(grant.scope.strip())
        and type(grant.level) is int and 0 <= grant.level < len(CAPABILITIES)
        and type(grant.active) is bool and type(grant.suspended) is bool
    )


def may_propose(grant, model_id, scope, capability, *, input_cleared=False):
    """Eligibility only; the invoking human/tool still enforces all actual gates."""
    if not valid_grant(grant) or not grant.active or grant.suspended:
        return False
    if (model_id, scope) != (grant.model_id, grant.scope):
        return False
    if not isinstance(capability, str) or capability in ALWAYS_DENIED:
        return False
    if input_cleared is not True:
        return False
    return any(capability in caps for caps in CAPABILITIES[:grant.level + 1])


def promotion_eligible(grant, target, reviews, *, owner_approved=False):
    """Evaluate a proposed one-step promotion; never changes the grant.

    Reviews must be a complete, ordered streak from trusted human-controlled
    evidence, bound to this exact model version, scope and current level.
    The caller must attest the owner approval; this module does not authenticate it.
    """
    if not valid_grant(grant) or not grant.active or grant.suspended:
        return False
    if type(target) is not int or target != grant.level + 1 or target >= len(CAPABILITIES):
        return False
    if owner_approved is not True or not isinstance(reviews, (tuple, list)):
        return False
    if len(reviews) < MIN_CASES[target]:
        return False
    seen = set()
    for review in reviews:
        if not isinstance(review, Review):
            return False
        if not isinstance(review.case_id, str) or not review.case_id.strip() or review.case_id in seen:
            return False
        seen.add(review.case_id)
        if (review.model_id, review.scope, review.level) != (grant.model_id, grant.scope, grant.level):
            return False
        if type(review.level) is not int:
            return False
        if review.passed is not True or review.independent is not True or review.critical_failure is not False:
            return False
    return True
