"""Offline preflight for a reviewed three-counter Samråd writer profile.

No fallback, migration, source call, event, state write or completeness claim.
The caller must independently verify archive membership and writer provenance;
passing a blob string is not authentication. Legacy payload is not returned.
"""
import gzip
import io

from .samrad_archive_receipt import canonical, decode, digest, require, sha, SOURCE, LAYERS
from .samrad_archive_custody import PREFIX, valid_path
from .samrad_snapshot_reader import timestamp_name
from .samrad_compatibility_audit import git_blob_id, MAX_BLOB, MAX_EXPANDED, OID


# Observed writer blob in the 2 Nov and 22 Nov archive-introduction commits.
# Not an allowlist of real archives and not proof of actual runner checkout.
REVIEWED_WRITER_BLOB = "f197fd06bef42b696a84655e0e0f918249c448ce"
LEGACY_COUNTERS = ("pages", "records_fetched_in_envelope", "records_in_scope")
UNOBSERVED = ("records_outside_scope", "records_missing_geometry", "records_geometry_error")


def _number(value):
    return type(value) is int and value >= 0


def qualify_legacy_presence(raw, entry, expected_scope, *, reviewed_writer_blob):
    """Validate an explicit pinned legacy object, not a complete observation.

    The caller must supply independently verified membership and provenance.
    No dates, missing-field heuristic or native failure select this profile.
    Even when all checks pass, absence/deletion and baseline authority remain
    false; the old writer could silently skip missing/invalid geometry.
    """
    require(reviewed_writer_blob == REVIEWED_WRITER_BLOB, "unqualified writer profile")
    digest(expected_scope)
    require(isinstance(entry, dict) and set(entry) == {"path", "blob", "bytes"}
            and isinstance(entry["path"], str)
            and isinstance(entry["blob"], str) and OID.fullmatch(entry["blob"])
            and type(entry["bytes"]) is int and 0 < entry["bytes"] <= MAX_BLOB,
            "invalid legacy pin")
    valid_path(entry["path"])
    require(isinstance(raw, bytes) and len(raw) == entry["bytes"]
            and git_blob_id(raw) == entry["blob"], "legacy object identity mismatch")
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            expanded = stream.read(MAX_EXPANDED + 1)
    except (OSError, EOFError) as exc:
        raise ValueError("invalid legacy gzip") from exc
    require(len(expanded) <= MAX_EXPANDED, "legacy expansion bound")
    return _qualify_decoded_legacy_presence(decode(expanded), entry, expected_scope,
                                             reviewed_writer_blob=reviewed_writer_blob)


def _qualify_decoded_legacy_presence(payload, entry, expected_scope, *, reviewed_writer_blob):
    """Internal check only after caller verified blob and bounded expansion."""
    require(reviewed_writer_blob == REVIEWED_WRITER_BLOB, "unqualified writer profile")
    digest(expected_scope)
    require(isinstance(payload, dict), "legacy payload shape")
    require(type(payload.get("schema_version")) is int and payload["schema_version"] == 1
            and payload.get("source_id") == SOURCE and payload.get("status") == "success",
            "legacy source/schema/status")
    require(entry["path"] == PREFIX + timestamp_name(payload.get("checked_at")),
            "legacy observation time")
    require(payload.get("scope_hash") == expected_scope
            and isinstance(payload.get("scope"), dict)
            and sha(canonical(payload["scope"])) == expected_scope, "legacy scope mismatch")
    for item in (payload.get("layers"), payload.get("counts")):
        require(isinstance(item, dict) and set(item) == set(LAYERS), "legacy layer set")
    for name in LAYERS:
        layer, count = payload["layers"][name], payload["counts"][name]
        require(isinstance(layer, dict) and isinstance(count, dict)
                and layer.get("status") == "success" and layer.get("layer") == name
                and set(count) == set(LEGACY_COUNTERS)
                and not any(k in layer for k in UNOBSERVED), "legacy counter profile")
        for key in LEGACY_COUNTERS:
            native = "records_fetched" if key == "records_fetched_in_envelope" else key
            require(_number(count[key]) and _number(layer.get(native))
                    and count[key] == layer[native], "legacy counter mismatch")
        require(count["records_fetched_in_envelope"] >= count["records_in_scope"]
                and (count["records_fetched_in_envelope"] == 0 or count["pages"] > 0),
                "legacy count bounds")
        features = layer.get("features")
        require(isinstance(features, list) and len(features) == count["records_in_scope"],
                "legacy feature count")
        seen = set()
        for feature in features:
            require(isinstance(feature, dict) and isinstance(feature.get("geometry"), dict)
                    and bool(feature["geometry"]), "legacy feature geometry shape")
            props = feature.get("properties") or {}
            require(isinstance(props, dict), "legacy property shape")
            oid = feature.get("id")
            if oid in (None, ""):
                oid = props.get("ObjectId")
            if oid in (None, ""):
                oid = props.get("OBJECTID")
            require(type(oid) in (str, int) and oid != "", "legacy feature identity")
            key = str(oid)
            require(key not in seen, "duplicate legacy feature identity")
            seen.add(key)
    # Do not compute fetched minus retained as outside_scope; geometry loss is
    # not separately measured. Return no raw features or per-archive metadata.
    return {"status": "legacy_presence_only_candidate",
            "unobserved_counters": UNOBSERVED, "complete": False,
            "source_total_reconciled": False, "absence_authorized": False,
            "baseline_authorized": False, "publication_authorized": False,
            "event_authorized": False}
