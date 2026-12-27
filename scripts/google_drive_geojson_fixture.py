"""GD8d exact offline synthetic GeoJSON specimen; not a general GeoJSON validator."""
import hashlib
import json

EXPECTED_SIZE = 373
EXPECTED_SHA256 = "5170e48d35f9017b66987df5e0dc5f848f97fd16f48bcaf33378a8cc4c8def79"
EXPECTED_MD5 = "497089d6408f3aac7df5761a4c97ffcb"
_TEXT = (
    '{"type":"FeatureCollection","features":['
    '{"type":"Feature","id":"synthetic-point","properties":{"label":"Syntetisk punkt – åäö"},'
    '"geometry":{"type":"Point","coordinates":[0.0,0.0]}},'
    '{"type":"Feature","id":"synthetic-polygon","properties":{"label":"Syntetisk yta"},'
    '"geometry":{"type":"Polygon","coordinates":[[[0.0,0.0],[0.01,0.0],[0.01,0.01],'
    '[0.0,0.01],[0.0,0.0]]]}}]}\n'
)


def build_fixture():
    payload = _TEXT.encode("utf-8")
    if len(payload) != EXPECTED_SIZE or hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        raise ValueError("fixture_pin_mismatch")
    return payload


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_key")
        result[key] = value
    return result


def _reject_constant(_value):
    raise ValueError("nonfinite_constant")


def _exact(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _exact(actual[k], v) for k, v in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _exact(a, b) for a, b in zip(actual, expected)
        )
    return actual == expected


def _check_features(payload):
    parsed = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique,
                        parse_constant=_reject_constant)
    expected = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "id": "synthetic-point",
             "properties": {"label": "Syntetisk punkt – åäö"},
             "geometry": {"type": "Point", "coordinates": [0.0, 0.0]}},
            {"type": "Feature", "id": "synthetic-polygon",
             "properties": {"label": "Syntetisk yta"},
             "geometry": {"type": "Polygon", "coordinates": [
                 [[0.0, 0.0], [0.01, 0.0], [0.01, 0.01], [0.0, 0.01], [0.0, 0.0]]
             ]}},
        ],
    }
    return _exact(parsed, expected)


def assess_fixture(payload):
    result = {
        "decision": "HOLD", "reason": "invalid_payload",
        "byte_identity_verified": False, "synthetic_features_verified": False,
        "synthetic_geometry_verified": False, "source_schema_verified": False,
        "real_geometry_verified": False, "transport_verified": False,
        "file_read_authorized": False, "upload_authorized": False,
        "pilot_authorized": False, "publication_authorized": False,
    }
    if type(payload) is not bytes or len(payload) != EXPECTED_SIZE:
        return result
    if hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        result["reason"] = "fixture_pin_mismatch"
        return result
    result.update(byte_identity_verified=True, reason="feature_mismatch")
    try:
        if not _check_features(payload):
            return result
    except (ValueError, TypeError, RecursionError):
        return result
    result.update(synthetic_features_verified=True, synthetic_geometry_verified=True,
                  reason="exact_synthetic_fixture")
    return result
