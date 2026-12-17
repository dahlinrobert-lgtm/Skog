"""Offline-tested acquisition candidate for rewetting agreements.

No live transport is installed here. All responses come from an explicitly
injected request function. The existing scheduled collector is unchanged.
A real transport requires a separate review of timeouts, response byte limits,
retry policy and authorization. Two inventories establish ID-set consistency,
not an atomic source version or full national physical coverage.
"""
from __future__ import annotations

from dataclasses import dataclass

from scripts import collect_skogsstyrelsen_rewetting as legacy
from scripts import rewetting_publication_contract as contract

LAYER_NAME = "ÅtervätningYta_Skogsstyrelsen"
MAX_IDS = 10_000
MAX_BATCH_SIZE = 500
MAX_BATCH_CALLS = 20


@dataclass(frozen=True)
class Observation:
    layer_name: str
    before_ids: list
    after_ids: list
    features: list
    request_count: int


def require(condition, message):
    if not condition:
        raise ValueError(message)


def collect_candidate(request, *, batch_size=500):
    """Use one metadata call, two exact ID calls and <=20 feature calls.

    No endpoint probe/fallback, implicit retry or pagination inference. Stop
    immediately on malformed responses, drift, mismatched batch IDs or UUIDs.
    request(url, params) is injected, with no default network implementation.
    """
    require(callable(request), "Explicit transport required")
    require(type(batch_size) is int and 1 <= batch_size <= MAX_BATCH_SIZE,
            "Invalid batch size")
    calls = 0

    def call(url, params):
        nonlocal calls
        require(calls < MAX_BATCH_CALLS + 3, "Request budget exhausted")
        calls += 1
        response = request(url, dict(params))
        require(isinstance(response, dict) and "error" not in response,
                "Invalid or failed ArcGIS response")
        require(response.get("exceededTransferLimit", False) is False,
                "Transfer limit or invalid transfer-limit flag")
        return response

    metadata = call(contract.LAYER_URL, {"f": "pjson"})
    require(type(metadata.get("id")) is int and metadata["id"] == 0
            and metadata.get("name") == LAYER_NAME
            and metadata.get("type") == "Feature Layer"
            and metadata.get("geometryType") == "esriGeometryPolygon",
            "Unexpected layer identity or geometry type")
    fields = metadata.get("fields")
    require(isinstance(fields, list) and all(isinstance(f, dict) and
            isinstance(f.get("name"), str) for f in fields), "Invalid field metadata")
    names = {f["name"] for f in fields}
    require(len(names) == len(fields) and legacy.REQUIRED_FIELDS <= names,
            "Required fields missing or duplicated")
    require(any(f["name"] == "OBJECTID" and f.get("type") == "esriFieldTypeOID"
                for f in fields), "OBJECTID field type mismatch")

    def inventory():
        response = call(contract.QUERY_URL, {
            "where": "1=1", "returnIdsOnly": "true", "returnGeometry": "false", "f": "json",
        })
        ids = response.get("objectIds")
        require(response.get("objectIdFieldName") == "OBJECTID"
                and isinstance(ids, list) and 0 < len(ids) <= MAX_IDS,
                "Missing, empty or oversized ID inventory")
        require(all(type(i) is int and i > 0 for i in ids) and len(ids) == len(set(ids)),
                "Nonpositive, noninteger or duplicate inventory ID")
        return sorted(ids)

    before = inventory()
    require((len(before) + batch_size - 1) // batch_size <= MAX_BATCH_CALLS,
            "Feature batch budget exceeded")
    features = []
    for offset in range(0, len(before), batch_size):
        batch = before[offset:offset + batch_size]
        payload = call(contract.QUERY_URL, {
            "objectIds": ",".join(map(str, batch)), "outFields": "*",
            "returnGeometry": "true", "outSR": "3006",
            "returnZ": "false", "returnM": "false", "f": "json",
        })
        sr = payload.get("spatialReference")
        require(isinstance(sr, dict) and type(sr.get("wkid")) is int and sr["wkid"] == 3006
                and ("latestWkid" not in sr or
                     (type(sr["latestWkid"]) is int and sr["latestWkid"] == 3006)),
                "Unverified output CRS")
        rows = payload.get("features")
        require(isinstance(rows, list) and len(rows) == len(batch), "Incomplete feature batch")
        _, returned = contract._features(rows)
        require(returned == set(batch), "Batch returned unexpected or missing IDs")
        features.extend(rows)

    _, returned = contract._features(features)
    require(returned == set(before), "Returned feature set differs")
    after = inventory()
    require(before == after, "ID inventory changed during acquisition")
    features.sort(key=lambda f: f["attributes"]["OBJECTID"])
    return Observation(LAYER_NAME, before, after, features, calls)


def stage_mocked_observation(repo, request, *, observed_at, batch_size=500):
    """Collect injected responses and stage through the existing synthetic Git CAS harness."""
    # Import locally; no real repository can be injected by a production workflow.
    from scripts.rewetting_synthetic_publication import SyntheticRepository
    require(type(repo) is SyntheticRepository, "Only the isolated synthetic repository is accepted")
    outcome = collect_candidate(request, batch_size=batch_size)
    staged = repo.stage(features=outcome.features, before_ids=outcome.before_ids,
                        after_ids=outcome.after_ids, observed_at=observed_at,
                        layer_name=outcome.layer_name)
    return staged, outcome
