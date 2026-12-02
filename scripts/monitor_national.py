#!/usr/bin/env python3
"""Nationwide daily archive of Skogsstyrelsen planned harvest notifications.

Uses ArcGIS object-ID discovery followed by bounded batches. Stores a compressed
full current state and compressed full/delta history; failed/incomplete queries
never replace the last known-good archive.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "national"
SNAPSHOTS = DATA / "snapshots"
LATEST = DATA / "latest.json.gz"
LATEST_MANIFEST = DATA / "latest-manifest.json"
FAILURE_DIAGNOSTICS = ROOT / "national-scan-diagnostics.json"
BASE_URL = "https://geodpags.skogsstyrelsen.se/arcgis/rest/services/Geodataportal/GeodataportalVisaAvverkningsanmalan/MapServer/0/query"
BATCH_SIZE = 250
CHECKPOINT_DAYS = 30
HEADERS = {"User-Agent": "Skog-National-Notification-Archive/1.0"}
SESSION = None


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def stamp(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def canonical_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def feature_id(feature: dict[str, Any]) -> str:
    props = feature.get("properties") or {}
    value = feature.get("id") or props.get("OBJECTID") or props.get("Beteckn")
    return str(value) if value not in (None, "") else ""


def read_gzip_json(path: Path) -> dict[str, Any] | None:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            value = json.load(stream)
        return value if isinstance(value, dict) else None
    except (OSError, EOFError, json.JSONDecodeError):
        return None


def write_gzip_json(path: Path, value: dict[str, Any]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as stream:
        json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)
    return path.stat().st_size

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    os.replace(tmp, path)


def build_snapshot_manifest(
    result: dict[str, Any],
    diagnostics: dict[str, Any],
    archive_path: str,
    archive_format: str,
    archive_bytes: int,
    archive_sha256: str,
    latest_state_sha256: str,
    change_counts: dict[str, int],
) -> dict[str, Any]:
    """Describe one complete national observation without embedding source features."""
    id_count = diagnostics.get("object_id_count")
    feature_count = diagnostics.get("feature_count")
    if not (
        diagnostics.get("inventory_stable") is True
        and diagnostics.get("inventory_checks") == 2
        and isinstance(id_count, int)
        and id_count > 0
        and feature_count == id_count
        and diagnostics.get("missing_after_retry") == 0
        and diagnostics.get("duplicate_feature_ids") == 0
        and diagnostics.get("unexpected_feature_ids") == 0
    ):
        raise RuntimeError("Refusing to create a complete national manifest without reconciled inventory evidence")
    cuts = result["cutting_notifications"]
    return {
        "schema_version": 2,
        "source_id": "skogsstyrelsen.harvest_notifications",
        "product_id": "skogsstyrelsen.avverkningsanmalan",
        "snapshot_id": Path(archive_path).name.removesuffix(".json.gz"),
        "captured_at_utc": result["checked_at"],
        "status": "complete",
        "scope": {
            "type": "national",
            "geography": "Sweden",
            "query_scope": {"where": "1=1", "spatial_filter": False},
        },
        "completeness": {
            "complete_scan": True,
            "inventory_stable": diagnostics.get("inventory_stable") is True,
            "inventory_checks": diagnostics.get("inventory_checks"),
            "id_count": diagnostics.get("object_id_count"),
            "feature_count": diagnostics.get("feature_count"),
            "missing_after_retry": diagnostics.get("missing_after_retry"),
            "duplicate_feature_ids": diagnostics.get("duplicate_feature_ids"),
            "unexpected_feature_ids": diagnostics.get("unexpected_feature_ids"),
        },
        "records": cuts.get("count"),
        "archive_snapshot": {
            "path": archive_path,
            "format": archive_format,
            "bytes": archive_bytes,
            "sha256": archive_sha256,
            "change_counts": change_counts,
        },
        "latest_complete_state": {
            "storage": "reconstructed_from_archive_chain",
            "head_snapshot": archive_path,
            "records": cuts.get("count"),
            "canonical_sha256": latest_state_sha256,
        },
        "diagnostics": diagnostics,
        "workflow": {
            "run_id": os.environ.get("GITHUB_RUN_ID"),
            "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        },
    }


def feature_map(snapshot: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        feature_id(f): f
        for f in (snapshot.get("cutting_notifications") or {}).get("features", [])
        if feature_id(f)
    }


def create_delta(previous: dict[str, Any], current: dict[str, Any], base_name: str) -> dict[str, Any]:
    old, new = feature_map(previous), feature_map(current)
    old_ids, new_ids = set(old), set(new)
    added = sorted(new_ids - old_ids)
    removed = sorted(old_ids - new_ids)
    updated = sorted(k for k in old_ids & new_ids if canonical_hash(old[k]) != canonical_hash(new[k]))
    geometry_unchanged = sorted(
        k for k in updated
        if canonical_hash(old[k].get("geometry")) == canonical_hash(new[k].get("geometry"))
    )
    payloads = {}
    for key in sorted(set(added) | set(updated)):
        feature = json.loads(json.dumps(new[key]))
        if key in geometry_unchanged:
            feature.pop("geometry", None)
        payloads[key] = feature
    compact = json.loads(json.dumps(current))
    cuts = dict(compact.get("cutting_notifications") or {})
    cuts.pop("features", None)
    compact["cutting_notifications"] = cuts
    compact["snapshot_format"] = "feature-delta-v1"
    compact["base_snapshot"] = base_name
    compact["feature_delta"] = {
        "added": added, "updated": updated, "removed": removed,
        "geometry_unchanged": geometry_unchanged, "features": payloads,
        "feature_count_before": len(old), "feature_count_after": len(new),
    }
    return compact


def apply_delta(base: dict[str, Any], delta_snapshot: dict[str, Any]) -> dict[str, Any]:
    delta = delta_snapshot.get("feature_delta") or {}
    features = feature_map(base)
    for key in delta.get("removed", []):
        features.pop(str(key), None)
    for key in delta.get("added", []):
        item = (delta.get("features") or {}).get(str(key))
        if isinstance(item, dict):
            features[str(key)] = item
    geometry_unchanged = {str(k) for k in delta.get("geometry_unchanged", [])}
    for key in delta.get("updated", []):
        key = str(key)
        item = (delta.get("features") or {}).get(key)
        if isinstance(item, dict):
            item = dict(item)
            if key in geometry_unchanged and key in features:
                item["geometry"] = features[key].get("geometry")
            features[key] = item
    result = json.loads(json.dumps(delta_snapshot))
    result.pop("snapshot_format", None)
    result.pop("base_snapshot", None)
    result.pop("feature_delta", None)
    cuts = dict(result.get("cutting_notifications") or {})
    cuts["features"] = [features[k] for k in sorted(features)]
    cuts["count"] = len(cuts["features"])
    result["cutting_notifications"] = cuts
    return result


def read_archive_rows(directory: Path) -> list[tuple[str, dict[str, Any]]]:
    """Reconstruct every dated archive file or fail closed.

    Skipping a corrupt snapshot or a delta with a missing parent can make a
    later delta appear usable even though it was calculated from a different
    state. Publishing from that partial history would create a broken chain.
    """
    raw_rows = []
    for path in directory.glob("*.json.gz"):
        raw = read_gzip_json(path)
        if raw is None:
            raise RuntimeError(
                f"Cannot read archive snapshot {path.name}; refusing to publish."
            )
        checked_at = str(raw.get("checked_at") or "")
        if not checked_at:
            raise RuntimeError(
                f"Archive snapshot {path.name} has no checked_at; refusing to publish."
            )
        raw_rows.append((path.name, raw))

    raw_rows.sort(key=lambda row: str(row[1]["checked_at"]))
    states: dict[str, dict[str, Any]] = {}
    rows = []
    seen_checked_at: set[str] = set()
    for name, raw in raw_rows:
        checked_at = str(raw["checked_at"])
        if checked_at in seen_checked_at:
            raise RuntimeError(
                f"Duplicate archive checked_at {checked_at} ({name}); refusing to publish."
            )
        seen_checked_at.add(checked_at)

        if raw.get("snapshot_format") != "feature-delta-v1":
            features = (raw.get("cutting_notifications") or {}).get("features")
            if not isinstance(features, list):
                raise RuntimeError(
                    f"Full archive snapshot {name} has no feature list; refusing to publish."
                )
            states[name] = raw
            rows.append((name, raw))
            continue

        base_name = str(raw.get("base_snapshot") or "")
        base = states.get(base_name)
        if base is None:
            raise RuntimeError(
                f"Delta archive snapshot {name} has missing or invalid base "
                f"{base_name!r}; refusing to publish."
            )

        delta = raw.get("feature_delta")
        if not isinstance(delta, dict):
            raise RuntimeError(
                f"Delta archive snapshot {name} has no valid feature_delta; refusing to publish."
            )
        before_count = len(feature_map(base))
        if delta.get("feature_count_before") != before_count:
            raise RuntimeError(
                f"Delta archive snapshot {name} declares feature_count_before="
                f"{delta.get('feature_count_before')}, but its base has {before_count}; "
                "refusing to publish."
            )
        try:
            current = apply_delta(base, raw)
        except Exception as exc:
            raise RuntimeError(
                f"Cannot apply delta archive snapshot {name}: {type(exc).__name__}: {exc}"
            ) from exc
        after_count = len(feature_map(current))
        if delta.get("feature_count_after") != after_count:
            raise RuntimeError(
                f"Delta archive snapshot {name} declares feature_count_after="
                f"{delta.get('feature_count_after')}, but reconstruction has {after_count}; "
                "refusing to publish."
            )
        states[name] = current
        rows.append((name, current))

    return rows


def get_json(params: dict[str, Any], timeout: int = 90, use_post: bool = False) -> dict[str, Any]:
    global SESSION
    if SESSION is None:
        import requests
        SESSION = requests.Session()
        SESSION.headers.update(HEADERS)
    # POST avoids very long query URLs when requesting hundreds of object IDs.
    # The ArcGIS endpoint supports both methods; use POST for bulk feature batches.
    response = (SESSION.post(BASE_URL, data=params, timeout=timeout) if use_post
                else SESSION.get(BASE_URL, params=params, timeout=timeout))
    response.raise_for_status()
    data = response.json()
    if data.get("error"):
        raise RuntimeError("ArcGIS error: " + json.dumps(data["error"], ensure_ascii=False))
    return data


def _read_object_ids() -> list[int]:
    """Read and validate one source-layer ID inventory."""
    response = get_json({
        "where": "1=1",
        "returnIdsOnly": "true",
        "returnGeometry": "false",
        "f": "json",
    })
    raw_ids = response.get("objectIds")
    if not isinstance(raw_ids, list):
        raise RuntimeError("ArcGIS did not return an objectIds list; refusing to publish a partial archive.")
    try:
        ids = [int(value) for value in raw_ids]
    except (TypeError, ValueError) as exc:
        raise RuntimeError("ArcGIS returned a non-numeric object ID; refusing to publish.") from exc
    if len(ids) != len(set(ids)):
        raise RuntimeError("ArcGIS returned duplicate object IDs in its inventory; refusing to publish.")
    if not ids:
        raise RuntimeError("ArcGIS returned zero object IDs; refusing to overwrite the archive with an empty baseline.")
    return sorted(ids)


def fetch_nationwide_features() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fetch every discovered ID and verify that the source inventory stayed stable."""
    object_ids = _read_object_ids()
    expected = {str(value) for value in object_ids}

    found: dict[str, dict[str, Any]] = {}
    duplicate_ids: set[str] = set()
    unexpected_ids: set[str] = set()
    batch_count = (len(object_ids) + BATCH_SIZE - 1) // BATCH_SIZE

    def accept_features(features: Any, batch_label: str) -> None:
        if not isinstance(features, list):
            raise RuntimeError(f"ArcGIS {batch_label} had no feature list.")
        for feature in features:
            if not isinstance(feature, dict):
                raise RuntimeError(f"ArcGIS {batch_label} returned a malformed feature.")
            key = feature_id(feature)
            if not key:
                raise RuntimeError(f"ArcGIS {batch_label} returned a feature without a stable ID.")
            if key not in expected:
                unexpected_ids.add(key)
                continue
            if key in found:
                duplicate_ids.add(key)
                continue
            found[key] = feature

    batch_diagnostics: list[dict[str, Any]] = []

    def transfer_limit_exceeded(data: dict[str, Any]) -> bool:
        value = data.get("exceededTransferLimit")
        return value is True or (isinstance(value, str) and value.strip().lower() == "true")

    def fetch_batch(batch: list[int], label: str) -> None:
        params = {
            "objectIds": ",".join(map(str, batch)),
            "outFields": "*",
            "returnGeometry": "true",
            "returnTrueCurves": "false",
            "outSR": "4326",
            "f": "geojson",
        }
        response_format = "geojson"
        attempts = 1
        try:
            data = get_json(params, use_post=True)
        except Exception as exc:
            print(f"{label} GeoJSON failed: {exc}; retrying as ArcGIS JSON.", flush=True)
            response_format = "json"
            attempts = 2
            data = get_json({**params, "f": "json"}, use_post=True)

        if transfer_limit_exceeded(data):
            raise RuntimeError(
                f"ArcGIS {label} reported exceededTransferLimit=true; "
                "refusing to treat a truncated batch as complete."
            )

        items = data.get("features")
        if not isinstance(items, list):
            raise RuntimeError(f"ArcGIS {label} had no feature list.")
        requested = {str(value) for value in batch}
        returned = [feature_id(item) for item in items if isinstance(item, dict)]
        returned_set = {value for value in returned if value}
        batch_diagnostics.append({
            "batch": len(batch_diagnostics) + 1,
            "requested_count": len(batch),
            "returned_count": len(items),
            "returned_unique_id_count": len(returned_set),
            "missing_count": len(requested - returned_set),
            "unexpected_count": len(returned_set - requested),
            "requested_ids_sha256": hashlib.sha256(
                ",".join(sorted(requested)).encode("utf-8")
            ).hexdigest(),
            "returned_ids_sha256": hashlib.sha256(
                ",".join(sorted(returned_set)).encode("utf-8")
            ).hexdigest(),
            "response_format": response_format,
            "request_attempts": attempts,
            "exceeded_transfer_limit": False,
        })
        accept_features(items, label)

    for batch_index, start in enumerate(range(0, len(object_ids), BATCH_SIZE), start=1):
        fetch_batch(object_ids[start:start + BATCH_SIZE], f"batch {batch_index}/{batch_count}")
        if batch_index < batch_count:
            time.sleep(0.15)

    if duplicate_ids:
        raise RuntimeError(f"ArcGIS returned duplicate feature IDs across batches: {sorted(duplicate_ids)[:20]}")
    if unexpected_ids:
        raise RuntimeError(f"ArcGIS returned IDs outside the discovered inventory: {sorted(unexpected_ids)[:20]}")

    # A missing feature is not immediately evidence of a permanently absent
    # source record. Probe IDs individually, with bounded retries, and retain
    # per-ID diagnostics. Never fill a gap with stale data or publish a
    # snapshot unless every ID is represented in this run.
    missing = sorted(expected - set(found))
    missing_retry_diagnostics: list[dict[str, Any]] = []
    for missing_id in missing:
        received = False
        last_error: str | None = None
        attempts = 3
        for attempt in range(1, attempts + 1):
            params = {
                "objectIds": missing_id,
                "outFields": "*",
                "returnGeometry": "true",
                "returnTrueCurves": "false",
                "outSR": "4326",
                "f": "geojson",
            }
            try:
                data = get_json(params, use_post=True)
                if transfer_limit_exceeded(data):
                    raise RuntimeError(
                        f"ArcGIS single-ID retry {missing_id} reported "
                        "exceededTransferLimit=true; refusing to publish."
                    )
                items = data.get("features")
                if not isinstance(items, list):
                    raise RuntimeError("ArcGIS response had no feature list")
                before = len(found)
                accept_features(items, f"single-ID retry {missing_id} attempt {attempt}")
                if str(missing_id) in found:
                    received = True
                    missing_retry_diagnostics.append({
                        "object_id": missing_id,
                        "attempts": attempt,
                        "status": "recovered",
                    })
                    break
                if len(found) > before:
                    raise RuntimeError("ArcGIS returned a feature that did not match the requested ID")
                last_error = "ArcGIS returned an empty feature list for this ID"
            except Exception as exc:
                if isinstance(exc, RuntimeError) and "exceededTransferLimit=true" in str(exc):
                    raise
                last_error = f"{type(exc).__name__}: {exc}"
            if attempt < attempts:
                time.sleep(attempt * 1.0)
        if not received:
            missing_retry_diagnostics.append({
                "object_id": missing_id,
                "attempts": attempts,
                "status": "unresolved",
                "last_error": last_error,
            })

    if duplicate_ids or unexpected_ids:
        raise RuntimeError(
            "ArcGIS returned duplicate or unexpected IDs during missing-ID retry; "
            "refusing to publish."
        )
    unresolved = [item for item in missing_retry_diagnostics if item["status"] == "unresolved"]
    if unresolved:
        inventory_digest = hashlib.sha256(
            ",".join(sorted(expected)).encode("utf-8")
        ).hexdigest()
        failure_report = {
            "schema_version": 1,
            "status": "partial",
            "mode": "failed_national_harvest_scan_diagnostics",
            "checked_at_utc": stamp(now_utc()),
            "source": BASE_URL,
            "source_inventory": {
                "initial_id_count": len(object_ids),
                "initial_id_sha256": inventory_digest,
                "final_inventory_check": "not_run_after_unresolved_feature_retries",
            },
            "feature_retrieval": {
                "fetched_count": len(found),
                "expected_count": len(object_ids),
                "unresolved_count": len(unresolved),
                "unresolved_ids": unresolved,
                "batch_count": batch_count,
                "batch_diagnostics": batch_diagnostics,
            },
            "safety": {
                "snapshot_written": False,
                "manifest_written": False,
                "archive_changed": False,
                "last_known_good_data_preserved": True,
                "customer_data_written": False,
                "alerts_published": False,
            },
        }
        write_json_atomic(FAILURE_DIAGNOSTICS, failure_report)
        object_ids_text = ", ".join(str(item["object_id"]) for item in unresolved[:20])
        first_error_detail = "; ".join(
            f'{item["object_id"]}: {item.get("last_error", "unknown error")}'
            for item in unresolved[:20]
        )
        raise RuntimeError(
            f"Incomplete nationwide result: {len(found)}/{len(object_ids)} IDs fetched; "
            f"{len(unresolved)} IDs unresolved after individual retries. "
            f"All unresolved IDs and retry details written to {FAILURE_DIAGNOSTICS.name}. "
            f"First unresolved IDs: {object_ids_text}. Details: {first_error_detail}. "
            "Last known-good data preserved."
        )

    # A second independent inventory detects additions/removals while the feature
    # batches were being read. Any mismatch is ambiguous and must fail closed.
    final_ids = _read_object_ids()
    final_set = {str(value) for value in final_ids}
    if final_set != expected:
        added = sorted(final_set - expected)
        removed = sorted(expected - final_set)
        raise RuntimeError(
            "ArcGIS source inventory changed during the scan; refusing to publish. "
            f"Added since initial inventory: {len(added)}; no longer listed: {len(removed)}."
        )

    features = sorted(found.values(), key=lambda feature: feature_id(feature))
    return features, {
        "object_id_count": len(object_ids),
        "feature_count": len(features),
        "batch_size": BATCH_SIZE,
        "batch_count": batch_count,
        "batch_diagnostics": batch_diagnostics,
        "transfer_limit_checks": batch_count,
        "transfer_limit_exceeded": False,
        "missing_after_retry": 0,
        "missing_id_retry_count": len(missing_retry_diagnostics),
        "missing_id_retry_diagnostics": missing_retry_diagnostics,
        "duplicate_feature_ids": 0,
        "unexpected_feature_ids": 0,
        "inventory_checks": 2,
        "inventory_stable": True,
        "query_method": "returnIdsOnly + objectIds batches + per-ID retry + final returnIdsOnly verification",
    }

def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    checked = now_utc()
    features, diagnostics = fetch_nationwide_features()
    result = {
        "checked_at": stamp(checked),
        "scope": "Sweden — all features returned by Skogsstyrelsen Avverkningsanmälan layer",
        "source": BASE_URL,
        "cutting_notifications": {
            "status": "ok",
            "url": BASE_URL,
            "query_scope": {"where": "1=1", "coverage": "entire source layer; no spatial filter"},
            "count": len(features),
            "features": features,
            "diagnostics": diagnostics,
            "note": "Nationwide source-layer snapshot. This is not a property register; records missing from later queries are not by themselves proof of cancellation, deletion or felling.",
        },
    }

    archive_rows = read_archive_rows(SNAPSHOTS)
    # The dated full/delta chain is authoritative. Read the old latest payload
    # only as a migration fallback when no dated archive exists.
    previous = (
        archive_rows[-1][1]
        if archive_rows
        else (read_gzip_json(LATEST) if LATEST.exists() else None)
    )
    previous_filename = archive_rows[-1][0] if archive_rows else None
    force_full = previous is None or previous_filename is None
    if not force_full and archive_rows:
        try:
            last_full = None
            for archive_path in sorted(SNAPSHOTS.glob("*.json.gz")):
                raw = read_gzip_json(archive_path)
                if raw is not None and raw.get("snapshot_format") != "feature-delta-v1":
                    last_full = raw
            last_full_dt = datetime.fromisoformat(str(last_full["checked_at"]).replace("Z", "+00:00")) if last_full else None
            force_full = last_full_dt is None or checked - last_full_dt >= timedelta(days=CHECKPOINT_DAYS)
        except (KeyError, ValueError):
            force_full = True

    filename = checked.strftime("%Y%m%dT%H%M%SZ") + ".json.gz"
    if force_full:
        archive_payload = result
        archive_format = "full"
        change_counts = {"added": len(features), "updated": 0, "removed": 0}
    else:
        archive_payload = create_delta(previous, result, previous_filename)
        archive_format = "delta"
        delta = archive_payload["feature_delta"]
        change_counts = {
            "added": len(delta["added"]),
            "updated": len(delta["updated"]),
            "removed": len(delta["removed"]),
        }

    archive_path = SNAPSHOTS / filename
    archive_bytes = write_gzip_json(archive_path, archive_payload)
    manifest = build_snapshot_manifest(
        result=result,
        diagnostics=diagnostics,
        archive_path=f"data/national/snapshots/{filename}",
        archive_format=archive_format,
        archive_bytes=archive_bytes,
        archive_sha256=sha256_file(archive_path),
        latest_state_sha256=canonical_hash(result),
        change_counts=change_counts,
    )
    write_json_atomic(LATEST_MANIFEST, manifest)
    print(json.dumps({
        "checked_at": result["checked_at"],
        "manifest": str(LATEST_MANIFEST.relative_to(ROOT)),
        "manifest_status": manifest["status"],
        "scope": result["scope"],
        "status": "ok",
        **diagnostics,
        "archive_file": filename,
        "archive_format": archive_format,
        "archive_bytes": archive_bytes,
        "latest_state_storage": "reconstructed_from_archive_chain",
        **change_counts,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
