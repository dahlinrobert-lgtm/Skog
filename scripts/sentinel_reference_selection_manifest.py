"""Deterministic synthetic-only cohort selection and externally pinned byte verification."""
from dataclasses import asdict, dataclass
from datetime import date
import hashlib
import hmac
import json
import re

from scripts.sentinel_reference_cohort_guard import (
    MAX_ROWS, SPLITS, SyntheticCohortRow, audit_synthetic_cohort,
)

SCHEMA = "sentinel-reference-synthetic-selection-v1"
POLICY = "sha256-group-ranking-v1"
MAX_BYTES = 8 * 1024 * 1024
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}")
DIGEST = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class SyntheticCandidate:
    row: SyntheticCohortRow
    stratum: str


@dataclass(frozen=True)
class SyntheticQuota:
    split: str
    stratum: str
    group_count: int


def _token(value):
    if type(value) is not str or TOKEN.fullmatch(value) is None:
        raise ValueError("invalid bounded synthetic identifier")
    return value


def _canonical(value):
    def date_only(obj):
        if type(obj) is date:
            return obj.isoformat()
        raise TypeError("not a supported canonical value")
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False, default=date_only).encode("ascii")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def freeze_synthetic_selection(candidates: tuple[SyntheticCandidate, ...],
                               quotas: tuple[SyntheticQuota, ...], *,
                               frame_version: str, seed: int,
                               confirm_synthetic: bool) -> bytes:
    """Freeze all rows, quotas, exclusions and audits; no performance evaluation.

    Group membership is derived on the *entire* frame before ranking. Rank
    whole groups without using the eligibility labels or model output.
    Quota and group metadata are supplied hypothetical inputs, not verified
    sampling probabilities or real-world provenance.
    """
    if confirm_synthetic is not True:
        raise ValueError("synthetic fixture confirmation required")
    _token(frame_version)
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("invalid seed")
    if type(candidates) is not tuple or not 1 <= len(candidates) <= MAX_ROWS:
        raise ValueError("invalid candidate frame")
    if type(quotas) is not tuple or not 1 <= len(quotas) <= MAX_ROWS:
        raise ValueError("invalid quota collection")
    rows = []
    strata = {}
    for candidate in candidates:
        if type(candidate) is not SyntheticCandidate or type(candidate.row) is not SyntheticCohortRow:
            raise ValueError("invalid candidate")
        rid = _token(candidate.row.row_id)
        if rid in strata:
            raise ValueError("duplicate candidate identity")
        strata[rid] = _token(candidate.stratum)
        rows.append(candidate.row)
    # Check before any exclusions: an unselected bridge must not hide leakage.
    frame_audit = audit_synthetic_cohort(tuple(rows), confirm_synthetic=True)
    if frame_audit["cross_split_group_count"] or frame_audit["temporal_violations"]:
        raise ValueError("full frame split leakage or temporal violation")
    by_id = {r.row_id: r for r in rows}
    buckets = {}
    for group in frame_audit["groups"]:
        group_strata = {strata[rid] for rid in group["rows"]}
        if len(group_strata) != 1:
            raise ValueError("dependency group crosses strata")
        key = (group["splits"][0], next(iter(group_strata)))
        buckets.setdefault(key, []).append(group)
    counts = {}
    for quota in quotas:
        if type(quota) is not SyntheticQuota or type(quota.split) is not str or quota.split not in SPLITS:
            raise ValueError("invalid quota")
        key = (quota.split, _token(quota.stratum))
        if key in counts or key not in buckets:
            raise ValueError("duplicate or unknown quota bucket")
        if type(quota.group_count) is not int or not 0 <= quota.group_count <= len(buckets[key]):
            raise ValueError("invalid group quota")
        counts[key] = quota.group_count
    if counts.keys() != buckets.keys() or not sum(counts.values()):
        raise ValueError("all buckets require explicit quota and nonempty selection")

    ledger = []
    selected = set()
    for key, groups in sorted(buckets.items()):
        def rank(group):
            return _sha(_canonical([POLICY, seed, *key, group["group_id"]]))
        ranked = sorted(groups, key=lambda group: (rank(group), group["group_id"]))
        for index, group in enumerate(ranked):
            include = index < counts[key]
            if include:
                selected.update(group["rows"])
            ledger.append({
                "split": key[0], "stratum": key[1],
                "group_id": group["group_id"], "rows": group["rows"],
                "rank_sha256": rank(group), "included": include,
                "reason": "within_group_quota" if include else "outside_group_quota",
            })
    if len({rid for entry in ledger for rid in entry["rows"]}) != len(rows):
        raise ValueError("incomplete group ledger")
    frame = []
    for rid in sorted(by_id):
        row = asdict(by_id[rid])
        row["spatial_blocks"] = sorted(row["spatial_blocks"])
        row["acquisition_ids"] = sorted(row["acquisition_ids"])
        frame.append({"stratum": strata[rid], "row": row})
    selected_audit = audit_synthetic_cohort(
        tuple(by_id[rid] for rid in sorted(selected)), confirm_synthetic=True)
    body = {
        "schema": SCHEMA, "policy": POLICY, "synthetic_only": True,
        "frame_version": frame_version, "frame_sha256": _sha(_canonical(frame)),
        "seed": seed, "candidate_frame": frame,
        "quotas": [{"split": key[0], "stratum": key[1], "group_count": counts[key]}
                   for key in sorted(counts)],
        "group_ledger": ledger, "selected_row_ids": sorted(selected),
        "excluded_row_ids": sorted(set(by_id) - selected),
        "frame_audit": frame_audit, "selected_audit": selected_audit,
        "real_reference_verified": False, "model_evaluation_authorized": False,
        "statistical_independence_verified": False,
    }
    encoded = _canonical(body)
    if len(encoded) > MAX_BYTES:
        raise ValueError("manifest exceeds byte bound")
    return encoded


def verify_synthetic_selection(manifest: bytes, *, expected_sha256: str,
                               candidates: tuple[SyntheticCandidate, ...],
                               quotas: tuple[SyntheticQuota, ...],
                               frame_version: str, seed: int,
                               confirm_synthetic: bool) -> dict:
    """Compare exact bytes to an independently retained pin and rebuild.

    A digest alone is not a signature, timestamp or proof of pre-registration.
    Never accept a digest supplied solely with the untrusted manifest.
    The caller must retain the trusted pin and expected inputs separately.
    """
    if confirm_synthetic is not True or type(manifest) is not bytes or not 1 <= len(manifest) <= MAX_BYTES:
        raise ValueError("invalid bounded synthetic manifest")
    if type(expected_sha256) is not str or DIGEST.fullmatch(expected_sha256) is None:
        raise ValueError("invalid external pin")
    if not hmac.compare_digest(_sha(manifest), expected_sha256):
        raise ValueError("manifest pin mismatch")
    rebuilt = freeze_synthetic_selection(candidates, quotas, frame_version=frame_version,
                                         seed=seed, confirm_synthetic=True)
    if not hmac.compare_digest(rebuilt, manifest):
        raise ValueError("manifest does not match expected frame and policy")
    return {"synthetic_only": True, "manifest_sha256": expected_sha256,
            "exact_rebuild_verified": True, "real_reference_verified": False,
            "model_evaluation_authorized": False, "statistical_independence_verified": False}
