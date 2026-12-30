"""Read-only local Samråd pointer/legacy bridge (not a publication authority).

No source calls, Git writes, history glob, or automatic legacy fallback.
Caller supplies independently trusted scope, legacy pins and freshness policy.
Single immutable checkout or quiescent local writer assumption.
"""
import gzip
import io
import json
from datetime import timedelta

from .samrad_archive_receipt import (
    MAX_MANIFEST, MAX_COMPRESSED, MAX_EXPANDED, decode, digest, require, sha,
    utc, validate_payload,
)
from .samrad_completeness import assess, COUNTS, LAYERS


def bounded(path, limit):
    require(not path.is_symlink() and not path.parent.is_symlink()
            and path.is_file(), "missing or linked receipt input")
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    require(0 < len(raw) <= limit, "receipt input outside size bound")
    return raw


def exact_keys(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys), "invalid receipt shape")


def timestamp_name(checked):
    return utc(checked).strftime("samrad_%Y%m%dT%H%M%SZ.json.gz")


def read_archive(data, identity, checked, expected_scope, manifest=None):
    exact_keys(identity, ("name", "bytes", "sha256"))
    require(identity["name"] == timestamp_name(checked), "archive name/time mismatch")
    digest(identity["sha256"])
    require(type(identity["bytes"]) is int and 0 < identity["bytes"] <= MAX_COMPRESSED,
            "invalid archive size")
    raw = bounded(data / "samrad_snapshots" / identity["name"], MAX_COMPRESSED)
    require(len(raw) == identity["bytes"] and sha(raw) == identity["sha256"],
            "archive bytes/digest mismatch")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            expanded = stream.read(MAX_EXPANDED + 1)
    except (OSError, EOFError) as exc:
        raise ValueError("invalid archive gzip") from exc
    require(len(expanded) <= MAX_EXPANDED, "expanded size limit")
    payload = decode(expanded)
    validate_complete_payload(payload, checked, expected_scope, manifest)
    return payload


def validate_complete_payload(payload, checked, expected_scope, manifest=None):
    """Shared candidate writer/reader structural guard; no I/O."""
    utc(checked)
    digest(expected_scope)
    require(not assess(payload), "strict completeness gate failed")
    if manifest is None:
        # Derive only the fields needed for the existing receipt payload guard;
        # this is not a persisted legacy manifest or independently pinned receipt.
        manifest = {
            "schema_version": 1, "source_id": payload["source_id"],
            "status": "success", "checked_at": checked, "scope_hash": expected_scope,
            "scope": payload.get("scope"), "source_total_reconciled": False,
            "completeness_status": "complete_for_configured_scope",
            "layers": {
                name: {"status": "complete_for_configured_scope",
                       "pagination_status": "exhausted",
                       **{k: payload["counts"][name][k] for k in COUNTS}}
                for name in LAYERS
            },
        }
    validate_payload(manifest, payload, {"checked_at": checked, "scope_hash": expected_scope})


def freshness(checked, observed_at, max_age_seconds):
    require(type(max_age_seconds) is int and max_age_seconds > 0, "invalid age limit")
    age = utc(observed_at) - utc(checked)
    require(age >= timedelta(0), "future observation")
    return "stale" if age > timedelta(seconds=max_age_seconds) else "within_age_limit"


def read_current(data, expected_scope, observed_at, max_age_seconds):
    """Read exactly one committed archive, or return no_baseline.

    A corrupt/missing state never falls back to mirrors or a directory scan.
    A valid prior snapshot can be read after a failed attempt, but its age and
    attempt status are separate; no notification/publication authority.
    """
    digest(expected_scope)
    utc(observed_at)
    require(type(max_age_seconds) is int and max_age_seconds > 0, "invalid age limit")
    state = decode(bounded(data / "samrad_snapshot_state.json", MAX_MANIFEST))
    exact_keys(state, ("schema_version", "last_attempt", "last_success", "last_complete_archive"))
    require(type(state["schema_version"]) is int and state["schema_version"] == 1, "invalid state version")
    attempt, success, identity = (state[k] for k in ("last_attempt", "last_success", "last_complete_archive"))
    if attempt is not None:
        exact_keys(attempt, ("attempted_at", "status"))
        require(attempt["status"] in ("started", "partial", "failed", "success"), "invalid attempt status")
        require(utc(attempt["attempted_at"]) <= utc(observed_at), "future attempt")
    if success is None:
        require(identity is None and (attempt is None or attempt["status"] != "success"),
                "missing successful receipt")
        return {"status": "no_baseline", "freshness": "unknown", "last_attempt": attempt,
                "payload": None, "publication_authorized": False}
    exact_keys(success, ("attempted_at", "checked_at", "scope_hash"))
    require(attempt is not None and success["scope_hash"] == expected_scope, "attempt/scope mismatch")
    require(utc(success["attempted_at"]) <= utc(success["checked_at"]), "invalid success ordering")
    if attempt["status"] == "success":
        require(attempt["attempted_at"] == success["attempted_at"], "success attempt mismatch")
    else:
        require(utc(attempt["attempted_at"]) >= utc(success["checked_at"])
                and utc(attempt["attempted_at"]) > utc(success["attempted_at"]), "overlapping/stale attempt")
    age = freshness(success["checked_at"], observed_at, max_age_seconds)
    payload = read_archive(data, identity, success["checked_at"], expected_scope)
    return {"status": "committed", "freshness": age, "last_attempt": attempt,
            "payload": payload, "archive": identity, "publication_authorized": False}


def read_legacy_baseline(data, expected_scope, pins, observed_at, max_age_seconds):
    """Explicit migration preflight only; never invent attempt or write state.

    Pins are independently authenticated SHA-256 values for legacy manifest,
    latest JSON and gzip. No automatic fallback; even invalid existing state
    forbids migration by this helper.
    """
    digest(expected_scope)
    exact_keys(pins, ("manifest_sha256", "latest_sha256", "archive_sha256"))
    for value in pins.values():
        digest(value)
    state_path = data / "samrad_snapshot_state.json"
    require(not state_path.exists() and not state_path.is_symlink(), "state exists; migration forbidden")
    mraw = bounded(data / "samrad_latest_manifest.json", MAX_MANIFEST)
    lraw = bounded(data / "samrad_latest.json", MAX_EXPANDED)
    require(sha(mraw) == pins["manifest_sha256"] and sha(lraw) == pins["latest_sha256"],
            "legacy pointer pins mismatch")
    manifest = decode(mraw)
    checked = manifest.get("checked_at")
    name = timestamp_name(checked)
    info = manifest.get("snapshot")
    exact_keys(info, ("path", "bytes", "sha256"))
    require(info["path"] == "data/samrad_snapshots/" + name
            and info["sha256"] == pins["archive_sha256"], "legacy archive pin/path mismatch")
    identity = {"name": name, "bytes": info["bytes"], "sha256": info["sha256"]}
    payload = read_archive(data, identity, checked, expected_scope, manifest)
    rendered = (json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    require(lraw == rendered, "legacy latest/manifest disagree")
    return {"status": "legacy_baseline_candidate", "freshness": freshness(checked, observed_at, max_age_seconds),
            "last_attempt": None, "payload": payload, "archive": identity,
            "publication_authorized": False}
