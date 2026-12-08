#!/usr/bin/env python3
"""Write and reconstruct full/delta archives for completed-harvest GeoJSON."""
from __future__ import annotations

import gzip
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

FORMAT = "completed-feature-delta-v1"
CHECKPOINT_DAYS = 30
PREFIX = "completed_"
SUFFIX = ".geojson.gz"


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def feature_id(feature: dict[str, Any]) -> str:
    props = feature.get("properties") or {}
    value = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
    return str(value) if value not in (None, "") else ""


def feature_content_hash(feature: dict[str, Any]) -> str:
    """Hash source content while excluding the unstable ArcGIS OBJECTID identity."""
    normalized = dict(feature)
    normalized.pop("id", None)
    properties = dict(normalized.get("properties") or {})
    properties.pop("OBJECTID", None)
    normalized["properties"] = properties
    return canonical_hash(normalized)


def _unmatched_content_features(
    previous_features: dict[str, dict[str, Any]],
    current_features: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Return current records whose source content was not present before, regardless of OBJECTID."""
    from collections import Counter

    previous_counts = Counter(feature_content_hash(item) for item in previous_features.values())
    unchanged_same_id = set()
    for key, item in current_features.items():
        previous_item = previous_features.get(key)
        if previous_item is not None and feature_content_hash(previous_item) == feature_content_hash(item):
            fingerprint = feature_content_hash(item)
            previous_counts[fingerprint] -= 1
            unchanged_same_id.add(key)

    unmatched = {}
    for key, item in sorted(current_features.items()):
        if key in unchanged_same_id:
            continue
        fingerprint = feature_content_hash(item)
        if previous_counts[fingerprint] > 0:
            previous_counts[fingerprint] -= 1
        else:
            unmatched[key] = item
    return unmatched


def _rekeyed_id_pairs(
    previous_features: dict[str, dict[str, Any]],
    current_features: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    """Pair identical source records whose OBJECTID changed between snapshots."""
    from collections import defaultdict

    previous_by_hash = defaultdict(list)
    current_by_hash = defaultdict(list)
    for key, item in previous_features.items():
        previous_by_hash[feature_content_hash(item)].append(str(key))
    for key, item in current_features.items():
        current_by_hash[feature_content_hash(item)].append(str(key))

    pairs = []
    for fingerprint in sorted(set(previous_by_hash) & set(current_by_hash)):
        old_ids = sorted(previous_by_hash[fingerprint])
        new_ids = sorted(current_by_hash[fingerprint])
        same_ids = set(old_ids) & set(new_ids)
        old_ids = [key for key in old_ids if key not in same_ids]
        new_ids = [key for key in new_ids if key not in same_ids]
        for old_id, new_id in zip(old_ids, new_ids):
            if old_id != new_id:
                pairs.append({"previous_id": old_id, "current_id": new_id})
    return sorted(pairs, key=lambda item: (item["previous_id"], item["current_id"]))


def _feature_map(collection: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result = {}
    for feature in collection.get("features") or []:
        key = feature_id(feature)
        if key:
            result[key] = feature
    return result



def compare_completed_latest(
    previous: dict[str, Any] | None,
    current_features_by_id: dict[str, dict[str, Any]],
    current_scope_sha256: str,
) -> dict[str, Any]:
    """Compare latest completed-layer IDs only across an identical query scope."""
    previous_scope = (previous or {}).get("query_scope_sha256")
    previous_features = (previous or {}).get("features_by_id")
    same_scope = bool(previous and previous_scope and previous_scope == current_scope_sha256)
    comparable = same_scope and isinstance(previous_features, dict)

    if comparable:
        previous_ids = set(previous_features)
        current_ids = set(current_features_by_id)
        rekeyed_ids = _rekeyed_id_pairs(previous_features, current_features_by_id)
        rekeyed_previous = {item["previous_id"] for item in rekeyed_ids}
        rekeyed_current = {item["current_id"] for item in rekeyed_ids}
        new_ids = sorted((current_ids - previous_ids) - rekeyed_current)
        missing_ids = sorted((previous_ids - current_ids) - rekeyed_previous)
        changed_geometry_ids = sorted(
            key for key in current_ids & previous_ids
            if current_features_by_id[key].get("geometry_sha256")
            != previous_features[key].get("geometry_sha256")
        )
        status = "comparable"
        transition = "same"
    else:
        new_ids = []
        missing_ids = []
        rekeyed_ids = []
        changed_geometry_ids = []
        if previous is None:
            status = "baseline"
            transition = "initial"
        elif not previous_scope:
            status = "scope_unknown"
            transition = "unknown"
        elif previous_scope != current_scope_sha256:
            status = "scope_changed"
            transition = "changed"
        else:
            status = "previous_snapshot_incomplete"
            transition = "incomplete"

    return {
        "baseline": not comparable,
        "comparable": comparable,
        "comparison_status": status,
        "scope_transition": transition,
        "new_ids": new_ids,
        "missing_ids": missing_ids,
        "rekeyed_ids": rekeyed_ids,
        "changed_geometry_ids": changed_geometry_ids,
    }


def _read_raw(path: Path) -> dict[str, Any] | None:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else None
    except (OSError, EOFError, json.JSONDecodeError):
        return None


def _write_gzip(path: Path, value: dict[str, Any]) -> int:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    path.write_bytes(gzip.compress(payload, mtime=0))
    return path.stat().st_size


def _apply_delta_features(base_features: dict[str, dict[str, Any]], raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Apply a validated archive delta to a feature map without copying full history."""
    delta = raw.get("feature_delta")
    if not isinstance(delta, dict):
        raise ValueError("Invalid completed archive delta")
    features = dict(base_features)
    for key in delta.get("removed", []):
        features.pop(str(key), None)
    payloads = delta.get("features") or {}
    for key in delta.get("added", []):
        item = payloads.get(str(key))
        if isinstance(item, dict):
            features[str(key)] = item
    geometry_unchanged = {str(key) for key in delta.get("geometry_unchanged", [])}
    for key in delta.get("updated", []):
        key = str(key)
        item = payloads.get(key)
        if not isinstance(item, dict):
            continue
        if key in geometry_unchanged and key in features:
            item = dict(item)
            item["geometry"] = features[key].get("geometry")
        features[key] = item
    return features


def _reconstruct_archive_state(filename: str, paths_by_name: dict[str, Path]):
    """Rebuild one archive by following its declared base chain to a full checkpoint.

    Archive filenames are identifiers, not an ordering guarantee. A delta must be
    applied to the archive named by base_snapshot, even if unrelated or skipped
    files occur between the two in chronological directory order.
    """
    chain = []
    seen = set()
    current_name = filename
    while current_name:
        if current_name in seen:
            return None
        seen.add(current_name)
        path = paths_by_name.get(current_name)
        if path is None:
            return None
        raw = _read_raw(path)
        if raw is None:
            return None
        if raw.get("snapshot_format") != FORMAT:
            if not isinstance(raw.get("features"), list):
                return None
            state = _feature_map(raw)
            metadata = raw
            break
        delta = raw.get("feature_delta")
        base_name = raw.get("base_snapshot")
        if not isinstance(delta, dict) or not base_name:
            return None
        chain.append(raw)
        current_name = str(base_name)
    else:
        return None

    for raw in reversed(chain):
        scope = raw.get("query_scope_sha256")
        if not scope or scope != metadata.get("query_scope_sha256"):
            return None
        state = _apply_delta_features(state, raw)
        metadata = raw
    return state, metadata


def iter_completed_archive_transitions(snapshots_dir: Path):
    """Yield added/updated features for each valid archive transition.

    Deltas are resolved against their declared base_snapshot, not assumed to be
    the immediately preceding filename. Only one reconstructed feature map is
    retained; a broken/missing chain is skipped rather than treated as deletion.
    """
    paths = sorted(snapshots_dir.glob(f"{PREFIX}*{SUFFIX}"))
    paths_by_name = {path.name: path for path in paths}
    state: dict[str, dict[str, Any]] = {}
    state_filename = None
    state_checked_at = None
    state_scope = None

    for path in paths:
        raw = _read_raw(path)
        if raw is None:
            continue
        filename = path.name
        checked_at = raw.get("checked_at")
        scope = raw.get("query_scope_sha256")

        if raw.get("snapshot_format") != FORMAT:
            if not isinstance(raw.get("features"), list):
                continue
            current = _feature_map(raw)
            comparable = bool(
                state_filename is not None and state_scope and scope
                and state_scope == scope and state_checked_at != checked_at
            )
            changed = {}
            before = {}
            reason = None
            if comparable:
                changed = _unmatched_content_features(state, current)
                before = {key: state[key] for key in changed if key in state}
            elif state_filename is not None and (not state_scope or not scope or state_scope != scope):
                reason = "Completed-layer query scope is missing or changed; source differences are not interpreted as evidence transitions."
            yield {
                "before_snapshot": state_filename,
                "after_snapshot": filename,
                "before_checked_at": state_checked_at,
                "after_checked_at": checked_at,
                "scope_sha256": scope,
                "comparable": comparable,
                "skip_reason": reason,
                "before_features": before,
                "after_features": changed,
            }
            state = current
            state_filename = filename
            state_checked_at = checked_at
            state_scope = scope
            continue

        delta = raw.get("feature_delta")
        base_name = str(raw.get("base_snapshot") or "")
        if not isinstance(delta, dict) or not base_name:
            continue

        if base_name == state_filename and scope and scope == state_scope:
            base_state = state
            base_metadata = {"checked_at": state_checked_at, "query_scope_sha256": state_scope}
        else:
            rebuilt = _reconstruct_archive_state(base_name, paths_by_name)
            if rebuilt is None:
                continue
            base_state, base_metadata = rebuilt

        if not scope or scope != base_metadata.get("query_scope_sha256"):
            continue

        current = _apply_delta_features(base_state, raw)
        after = _unmatched_content_features(base_state, current)
        before = {key: base_state[key] for key in after if key in base_state}
        comparable = base_metadata.get("checked_at") != checked_at
        yield {
            "before_snapshot": base_name,
            "after_snapshot": filename,
            "before_checked_at": base_metadata.get("checked_at"),
            "after_checked_at": checked_at,
            "scope_sha256": scope,
            "comparable": comparable,
            "skip_reason": None,
            "before_features": before,
            "after_features": after,
        }
        state = current
        state_filename = filename
        state_checked_at = checked_at
        state_scope = scope

def read_latest_completed_archive(snapshots_dir: Path):
    """Return the latest reconstructable archive by following declared base links.

    Snapshot filenames are chronological identifiers, so the latest readable
    archive is the last valid candidate. Resolve only that candidate's declared
    base chain instead of reconstructing every intermediate delta independently.
    A broken newest chain is skipped and the previous valid candidate is retained.
    """
    paths = sorted(snapshots_dir.glob(f"{PREFIX}*{SUFFIX}"))
    paths_by_name = {path.name: path for path in paths}
    candidates = []

    for path in paths:
        raw = _read_raw(path)
        if raw is None:
            continue
        if raw.get("snapshot_format") != FORMAT:
            if isinstance(raw.get("features"), list):
                candidates.append((path.name, raw))
            continue
        delta = raw.get("feature_delta")
        base_name = raw.get("base_snapshot")
        if isinstance(delta, dict) and base_name:
            candidates.append((path.name, raw))

    # Try newest candidates first. Usually the newest chain succeeds on the
    # first attempt; only a broken late chain causes a fallback to an older
    # candidate. This avoids reconstructing every historical archive.
    for filename, latest_raw in reversed(candidates):
        if latest_raw.get("snapshot_format") != FORMAT:
            state = _feature_map(latest_raw)
            metadata = latest_raw
        else:
            rebuilt = _reconstruct_archive_state(filename, paths_by_name)
            if rebuilt is None:
                continue
            state, metadata = rebuilt
        break
    else:
        return None

    collection = {
        key: value for key, value in metadata.items()
        if key not in {"snapshot_format", "base_snapshot", "feature_delta"}
    }
    collection["type"] = metadata.get("type") or "FeatureCollection"
    collection["features"] = [state[key] for key in sorted(state)]
    return filename, collection

def read_completed_archives(snapshots_dir: Path) -> list[tuple[str, dict[str, Any]]]:
    """Load chronological archives, rebuilding delta archives against their declared base.

    Older compressed GeoJSON FeatureCollections stay readable. A delta whose base is
    missing or unreadable is skipped, never treated as an empty source layer.
    """
    raw_rows = []
    for path in snapshots_dir.glob(f"{PREFIX}*{SUFFIX}"):
        raw = _read_raw(path)
        if raw is not None:
            raw_rows.append((path.name, raw))
    raw_rows.sort(key=lambda row: str(row[1].get("checked_at") or row[0]))

    reconstructed: dict[str, dict[str, Any]] = {}
    rows: list[tuple[str, dict[str, Any]]] = []
    for filename, raw in raw_rows:
        if raw.get("snapshot_format") != FORMAT:
            if isinstance(raw.get("features"), list):
                reconstructed[filename] = raw
                rows.append((filename, raw))
            continue

        base_name = raw.get("base_snapshot")
        base = reconstructed.get(str(base_name)) if base_name else None
        delta = raw.get("feature_delta")
        if not isinstance(base, dict) or not isinstance(delta, dict):
            continue
        if (
            not raw.get("query_scope_sha256")
            or raw.get("query_scope_sha256") != base.get("query_scope_sha256")
        ):
            continue

        features = _feature_map(base)
        for key in delta.get("removed", []):
            features.pop(str(key), None)
        payloads = delta.get("features") or {}
        for key in delta.get("added", []):
            item = payloads.get(str(key))
            if isinstance(item, dict):
                features[str(key)] = item
        geometry_unchanged = {str(key) for key in delta.get("geometry_unchanged", [])}
        for key in delta.get("updated", []):
            key = str(key)
            item = payloads.get(key)
            if not isinstance(item, dict):
                continue
            if key in geometry_unchanged and key in features:
                item = dict(item)
                item["geometry"] = features[key].get("geometry")
            features[key] = item

        current = {
            key: value for key, value in raw.items()
            if key not in {"snapshot_format", "base_snapshot", "feature_delta"}
        }
        current["type"] = raw.get("type") or "FeatureCollection"
        current["features"] = [features[key] for key in sorted(features)]
        reconstructed[filename] = current
        rows.append((filename, current))

    rows.sort(key=lambda row: str(row[1].get("checked_at") or row[0]))
    return rows


def write_completed_archive(collection: dict[str, Any], snapshots_dir: Path,
                            previous_collection: dict[str, Any] | None = None,
                            previous_filename: str | None = None,
                            checkpoint_days: int = CHECKPOINT_DAYS,
                            prefer_delta: bool = False) -> dict[str, Any]:
    """Write a full checkpoint or compressed feature delta, choosing full if smaller.

    prefer_delta is intended for tests that exercise reconstruction independently
    of compression efficiency; production callers should leave it False.
    """
    if not isinstance(collection.get("features"), list):
        raise ValueError("Refusing to write completed archive without a GeoJSON feature list")
    scope = collection.get("query_scope_sha256")
    if not scope:
        raise ValueError("Refusing to write completed archive without a query-scope fingerprint")

    snapshots_dir.mkdir(parents=True, exist_ok=True)
    stamp = str(collection.get("checked_at") or datetime.now(timezone.utc).isoformat())
    try:
        observed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if observed.tzinfo is None:
            observed = observed.replace(tzinfo=timezone.utc)
    except ValueError:
        observed = datetime.now(timezone.utc)
    filename = PREFIX + observed.strftime("%Y%m%dT%H%M%SZ") + SUFFIX
    destination = snapshots_dir / filename

    full_collection = json.loads(json.dumps(collection))
    full_payload = json.dumps(full_collection, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    full_compressed_bytes = len(gzip.compress(full_payload, mtime=0))

    # A scope transition is always a checkpoint; this rule must take precedence
    # over any test-only compression preference.
    full_checkpoint = previous_collection is None or not previous_filename
    if previous_collection is not None:
        if (
            not previous_collection.get("query_scope_sha256")
            or previous_collection.get("query_scope_sha256") != scope
        ):
            full_checkpoint = True

    checkpoint_time = None
    if not full_checkpoint:
        rows = read_completed_archives(snapshots_dir)
        for old_name, old_collection in reversed(rows):
            raw = _read_raw(snapshots_dir / old_name) or {}
            if raw.get("snapshot_format") != FORMAT:
                checkpoint_time = old_collection.get("checked_at")
                break
        if checkpoint_time:
            try:
                prior = datetime.fromisoformat(str(checkpoint_time).replace("Z", "+00:00"))
                if prior.tzinfo is None:
                    prior = prior.replace(tzinfo=timezone.utc)
                full_checkpoint = observed - prior >= timedelta(days=checkpoint_days) and not prefer_delta
            except ValueError:
                full_checkpoint = True
        else:
            # No on-disk checkpoint chain yet (e.g. unit test with an in-memory base).
            # Production has a checkpoint in the archive directory before writing a delta.
            full_checkpoint = not prefer_delta

    # Test hook may bypass cadence checkpoints only for controlled reconstruction tests;
    # a query-scope transition always forces a full baseline.
    if full_checkpoint:
        archive_bytes = _write_gzip(destination, full_collection)
        return {
            "filename": filename, "format": "full", "feature_count": len(full_collection["features"]),
            "added": len(full_collection["features"]), "updated": 0, "removed": 0,
            "geometry_omitted": 0, "archive_bytes": archive_bytes,
            "full_compressed_bytes": full_compressed_bytes, "estimated_savings_pct": 0.0,
        }

    previous_features = _feature_map(previous_collection or {})
    current_features = _feature_map(full_collection)
    previous_ids, current_ids = set(previous_features), set(current_features)
    added = sorted(current_ids - previous_ids)
    removed = sorted(previous_ids - current_ids)
    updated = sorted(
        key for key in current_ids & previous_ids
        if canonical_hash(current_features[key]) != canonical_hash(previous_features[key])
    )
    geometry_unchanged = sorted(
        key for key in updated
        if canonical_hash(current_features[key].get("geometry")) ==
        canonical_hash(previous_features[key].get("geometry"))
    )
    changed_ids = set(added) | set(updated)
    payloads: dict[str, dict[str, Any]] = {}
    feature_hashes = {}
    for key in sorted(changed_ids):
        feature = json.loads(json.dumps(current_features[key]))
        if key in geometry_unchanged:
            feature.pop("geometry", None)
        payloads[key] = feature
        feature_hashes[key] = {
            "attributes_sha256": canonical_hash(current_features[key].get("properties") or {}),
            "geometry_sha256": canonical_hash(current_features[key].get("geometry")),
        }

    delta_collection = {
        key: value for key, value in full_collection.items() if key != "features"
    }
    delta_collection.update({
        "snapshot_format": FORMAT,
        "base_snapshot": previous_filename,
        "feature_count": len(current_features),
        "feature_delta": {
            "added": added,
            "updated": updated,
            "removed": removed,
            "geometry_unchanged": geometry_unchanged,
            "features": payloads,
            "feature_hashes": feature_hashes,
            "feature_count_before": len(previous_features),
            "feature_count_after": len(current_features),
        },
    })
    delta_payload = json.dumps(delta_collection, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    delta_compressed_bytes = len(gzip.compress(delta_payload, mtime=0))

    # A full archive is safer and smaller when the source layer changes extensively.
    if delta_compressed_bytes >= full_compressed_bytes and not prefer_delta:
        archive_bytes = _write_gzip(destination, full_collection)
        return {
            "filename": filename, "format": "full_fallback", "feature_count": len(current_features),
            "added": len(added), "updated": len(updated), "removed": len(removed),
            "geometry_omitted": 0, "archive_bytes": archive_bytes,
            "full_compressed_bytes": full_compressed_bytes, "estimated_savings_pct": 0.0,
        }

    archive_bytes = _write_gzip(destination, delta_collection)
    return {
        "filename": filename, "format": "delta", "feature_count": len(current_features),
        "added": len(added), "updated": len(updated), "removed": len(removed),
        "geometry_omitted": len(geometry_unchanged), "archive_bytes": archive_bytes,
        "full_compressed_bytes": full_compressed_bytes,
        "estimated_savings_pct": round((1 - archive_bytes / full_compressed_bytes) * 100, 1) if full_compressed_bytes else 0.0,
    }
