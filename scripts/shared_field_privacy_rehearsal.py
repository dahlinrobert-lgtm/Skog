"""Common P0.1 documentary and synthetic-use inspector.

The public entry points accept bounded pinned project-document bytes and
typed invented review metadata only. No raw records, I/O, clock, grants,
storage, deletion, customer projection, or real legal evaluation.
"""
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import re

from scripts import lansstyrelsen_production_field_register as p1b

POLICY_SHA256 = "b5720e94288907c9cff3d5673eb3c74386e57682c7cd7128e883b83f60844793"
MAX_BYTES = 65536
MAX_TICK = 1_000_000  # artificial fixture ticks, not a retention policy
KEYS = ("source_id", "product_version", "view", "field_path", "purpose_id",
        "operation", "recipient_or_surface")
OPERATIONS = ("collect", "persist", "derive", "customer_display", "export",
              "log", "backup_restore", "erase_or_correct")
REQUIREMENTS = (
    "controller_and_role", "purpose_and_necessity", "identifiability_and_join_risk",
    "source_rights_and_method", "lawful_basis_or_documented_non_personal_scope",
    "article_9_10_screen", "retention_and_review_date", "access_security_and_recipients",
    "transparency_and_rights_workflow", "impact_assessment_screen",
    "independent_approval_and_revision",
)
CLASSES = {
    "linked_identity": ("identity_reconciliation", 10),
    "scoped_context": ("coverage_freshness_or_source_semantics", 20),
    "restricted_context": ("separate_detail_quality_review", 7),
    "free_text": ("derived_classification_only_if_necessary", 4),
    "direct_identifier": ("none_proposed", 3),
    "opaque_container": ("none_proposed", 6),
    "location_linkage": ("none_proposed", 1),
}
PROFILES = (
    "lansstyrelsen.public_diary",
    "skogsstyrelsen.harvest_notifications",
    "lantmateriet.fastighetsindelning_nedladdning_vector",
)
GROUPS = (
    (("arendebeteckning_and_objectid", "linked_identity"),
     ("geometry", "location_linkage"),
     ("dates_status_type_area_county_municipality", "scoped_context")),
    (("property_designation_and_identifiers", "linked_identity"),
     ("property_geometry", "location_linkage"),
     ("owner_or_contact_if_present", "direct_identifier")),
)
FIXTURE_GROUP_VIEW = "documentary_category"
FIXTURE_VERSION = "fixture-v1"
FIXTURE_SURFACE = "synthetic_internal"
PIN_PATHS = {
    "docs/LANSSTYRELSEN_NATURE_PRODUCTION_FIELD_REGISTER_P1B_V1.json": "332d2a57bd7afc04c9e3116c5cdeff40a63e7d5d",
    "docs/LANSSTYRELSEN_DIARY_METHOD_CLARIFICATION_2026-12-28.md": "f64165004a988d63fd2e006cb74d5cc295dcee4c",
    "docs/rights-and-restrictions-matrix.md": "1967e4b6a87bdefebd3b697c28903c6a17c24de7",
    "data-platform/config/sources.yml": "0d9135d808f518a96d06c910eeae01b91a3beabb",
}


class _Reject(ValueError):
    """Fixed diagnostic reason only; never interpolate caller values."""


def _need(condition, reason):
    if not condition:
        raise _Reject(reason)


def _keys(value, names, reason):
    _need(type(value) is dict and set(value) == set(names.split()), reason)


def _token(value):
    return type(value) is str and 0 < len(value) <= 128 and all(
        33 <= ord(c) <= 126 for c in value)


def _digest(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _tick(value):
    return type(value) is int and 0 <= value <= MAX_TICK


def _pairs(items):
    result = {}
    for key, value in items:
        _need(key not in result, "duplicate_key")
        result[key] = value
    return result


def _validate(body, inherited):
    """Structural check behind exact byte pin, also exercised by mutations."""
    _keys(body, "schema id status base pins common profiles all_authority", "root")
    _need(type(body["schema"]) is int and body["schema"] == 1
          and body["id"] == "shared-field-privacy-p0-v1"
          and body["status"] == "documentary_candidate_hold"
          and body["base"] == "586e0512b99083b2b91dd9a320014de4c4137549"
          and body["all_authority"] is False and body["pins"] == PIN_PATHS,
          "policy_identity")
    common = body["common"]
    _keys(common, "use_key operations review_requirements default_unknown legal_basis "
          "retention_days all_authority classes", "common")
    _need(common["use_key"] == list(KEYS) and common["operations"] == list(OPERATIONS)
          and common["review_requirements"] == list(REQUIREMENTS)
          and common["default_unknown"] == "HOLD_AFFECTED_USE_ONLY"
          and common["legal_basis"] is None and common["retention_days"] is None
          and common["all_authority"] is False, "common_policy")
    classes = common["classes"]
    _need(type(classes) is dict and set(classes) == set(CLASSES), "classes")
    for name, row in classes.items():
        _keys(row, "risk candidate customer purpose", "class")
        _need(row["purpose"] == CLASSES[name][0]
              and all(_token(row[k]) for k in ("risk", "candidate", "customer")),
              "class_policy")
    profiles = body["profiles"]
    _need(type(profiles) is list and len(profiles) == len(PROFILES)
          and all(type(p) is dict for p in profiles)
          and [p.get("source_id") for p in profiles] == list(PROFILES), "profiles")
    diary = profiles[0]
    _keys(diary, "source_id binding fields approved_customer_fields detail_collection actual_data_read",
          "diary_profile")
    _need(diary["binding"] == "exact_p1b_diary_field_occurrences"
          and diary["approved_customer_fields"] == []
          and diary["detail_collection"] == "separately_gated"
          and diary["actual_data_read"] is False, "diary_authority")
    expected = {(view, row["path"]): row["display_lane"]
                for view in inherited["products"]["diary"]["views"]
                for row in inherited["views"][view]["fields"]}
    fields = diary["fields"]
    _need(type(fields) is list and len(fields) == len(expected) == 51, "field_count")
    index = {}
    counts = Counter()
    seen = set()
    for row in fields:
        _keys(row, "view path prior_lane privacy_class purpose_candidate legal_basis retention_days "
              "actual_population review_status raw_customer collection_authorized storage_authorized "
              "derivation_authorized customer_authorized", "field")
        view, path, lane, cls = (row[k] for k in ("view", "path", "prior_lane", "privacy_class"))
        _need(all(type(x) is str for x in (view, path, lane, cls)), "field_type")
        ident = (view, path)
        _need(ident not in seen and expected.get(ident) == lane and cls in CLASSES,
              "field_identity")
        seen.add(ident)
        counts[cls] += 1
        _need(row["purpose_candidate"] == CLASSES[cls][0]
              and row["legal_basis"] is None and row["retention_days"] is None
              and row["actual_population"] == "unknown" and row["review_status"] == "unresolved"
              and row["raw_customer"] == "excluded"
              and all(row[x] is False for x in ("collection_authorized", "storage_authorized",
                  "derivation_authorized", "customer_authorized")), "field_authority")
        index[(PROFILES[0], view, path)] = (cls, lane)
    _need(seen == set(expected) and dict(counts) == {k: v[1] for k, v in CLASSES.items()},
          "field_coverage")
    for n, profile in enumerate(profiles[1:]):
        _keys(profile, "source_id binding categories prior_rights actual_data_read", "example_profile")
        _need(profile["binding"] == "documentary_categories_not_exact_schema_or_new_rights_decision"
              and profile["actual_data_read"] is False
              and profile["prior_rights"] == (
                  "existing_product_specific_CC0_separate_from_privacy" if n == 0 else
                  "existing_exact_product_and_approved_purpose_only_not_OAPIF"),
              "example_authority")
        categories = profile["categories"]
        _need(type(categories) is list and len(categories) == len(GROUPS[n]), "example_count")
        actual = []
        for row in categories:
            _keys(row, "category privacy_class", "example_category")
            _need(_token(row["category"]) and _token(row["privacy_class"]), "example_type")
            actual.append((row["category"], row["privacy_class"]))
        _need(tuple(actual) == GROUPS[n], "example_binding")
        for group, cls in actual:
            index[(profile["source_id"], FIXTURE_GROUP_VIEW, group)] = (cls, "example_only")
    return index


def _index(policy_bytes, inherited_bytes):
    _need(type(policy_bytes) is bytes and 0 < len(policy_bytes) <= MAX_BYTES
          and hashlib.sha256(policy_bytes).hexdigest() == POLICY_SHA256, "policy_pin")
    try:
        inherited = p1b.decode(inherited_bytes)
    except (ValueError, TypeError, RecursionError):
        raise _Reject("inherited_pin") from None
    body = json.loads(policy_bytes, object_pairs_hook=_pairs,
                      parse_constant=lambda _: _need(False, "nonfinite"))
    return _validate(body, inherited)


@dataclass(frozen=True)
class Result:
    classification: str
    reason: str
    decision: str = "HOLD"
    live_collection_allowed: bool = False
    storage_allowed: bool = False
    derivation_allowed: bool = False
    customer_allowed: bool = False
    export_allowed: bool = False
    log_allowed: bool = False
    backup_restore_allowed: bool = False
    erase_or_correct_allowed: bool = False
    authority_verified: bool = False


@dataclass(frozen=True)
class UseKey:
    source_id: str
    product_version: str
    view: str
    field_path: str
    purpose_id: str
    operation: str
    recipient_or_surface: str


@dataclass(frozen=True)
class UseReview:
    key: UseKey
    policy_sha256: str
    privacy_class: str
    selected_fields: tuple
    payload_mode: str
    join_scope: tuple
    review_receipts: tuple
    retention_start_tick: int
    retention_end_tick: int
    review_until_tick: int


def inspect_policy(policy_bytes, inherited_bytes):
    """Check exact project documents. A PASS only describes their structure."""
    try:
        _index(policy_bytes, inherited_bytes)
        return Result("documentary_structure_consistent", "ok")
    except _Reject as e:
        return Result("unverified", str(e))


def _use(index, review, as_of):
    _need(type(review) is UseReview and type(review.key) is UseKey, "review_shape")
    k = review.key
    _need(all(_token(getattr(k, name)) for name in KEYS), "key_shape")
    _need(review.policy_sha256 == POLICY_SHA256 and type(review.policy_sha256) is str,
          "use_policy_pin")
    _need(k.product_version == FIXTURE_VERSION and k.recipient_or_surface == FIXTURE_SURFACE,
          "fixture_context_only")
    _need(k.operation in OPERATIONS, "unknown_operation")
    _need(k.operation in ("collect", "persist", "derive"), "operation_separate_gate")
    located = index.get((k.source_id, k.view, k.field_path))
    _need(located is not None, "unknown_field_or_scope")
    cls, lane = located
    _need(type(review.privacy_class) is str and review.privacy_class == cls, "class_mismatch")
    # Positive diagnostics limited to scoped context only. More sensitive
    # lanes have no implemented review profile, never a fallback or raw export.
    _need(cls == "scoped_context" and lane != "restricted", "restricted_or_unimplemented_lane")
    _need(k.purpose_id == CLASSES[cls][0], "purpose_mismatch")
    _need(type(review.selected_fields) is tuple and len(review.selected_fields) == 1
          and type(review.selected_fields[0]) is str and review.selected_fields[0] == k.field_path
          and type(review.payload_mode) is str
          and review.payload_mode == "minimized_metadata_only", "minimization")
    _need(type(review.join_scope) is tuple and not review.join_scope, "join_separate_gate")
    receipts = review.review_receipts
    _need(type(receipts) is tuple and len(receipts) == len(REQUIREMENTS), "review_coverage")
    for name, pair in zip(REQUIREMENTS, receipts):
        _need(type(pair) is tuple and len(pair) == 2 and type(pair[0]) is str
              and pair[0] == name and _digest(pair[1]), "review_receipt")
    _need(len({pair[1] for pair in receipts}) == len(receipts), "duplicate_receipt")
    start, end, until = (review.retention_start_tick, review.retention_end_tick,
                         review.review_until_tick)
    _need(all(_tick(x) for x in (start, end, until, as_of))
          and start <= as_of < end and as_of < until, "fixture_time_or_retention")


def review_use(policy_bytes, inherited_bytes, expected, candidate, as_of):
    """Match two fixture envelopes against same exact current context.

    The caller must independently supply the expected fixture envelope and
    artificial clock. Equality is not authentication; even a complete match
    remains HOLD. No payload, actual approval, or legal basis is accepted.
    """
    try:
        index = _index(policy_bytes, inherited_bytes)
        _use(index, expected, as_of)
        _use(index, candidate, as_of)
        _need(candidate == expected, "current_context_mismatch")
        return Result("synthetic_use_metadata_consistent", "ok")
    except _Reject as e:
        return Result("unverified", str(e))
