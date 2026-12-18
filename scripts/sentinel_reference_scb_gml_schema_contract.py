"""Synthetic-only normalized GML observation contract; never parses XML.

Fixture fields are hypothetical adapter outputs, not the SCB source schema.
No adapter, real-input entry point, filesystem, network or native parser.
"""

YEARS = (2022, 2025)
TARGETS = frozenset(("2580", "2582"))
MAX_FEATURES = 300
CHECKS = frozenset(("well_formed", "complete_document", "namespace_resolved",
                    "resource_limits_respected"))
FORBIDDEN = frozenset(("doctype", "entity_declaration", "external_resolution",
                       "external_schema_fetch", "xinclude", "parser_error"))


class Blocked(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def review_fixture(documents):
    """Rehearse fail-closed behavior on invented observations, not parser proof."""
    require(type(documents) is tuple and len(documents) == 2, "document_count")
    counts = {}
    for doc in documents:
        require(type(doc) is dict and doc.keys() == {
            "fixture_only", "year", "root", "checks", "forbidden_events", "features"
        }, "document_shape")
        require(doc["fixture_only"] is True, "synthetic_only")
        year = doc["year"]
        require(type(year) is int and year in YEARS and year not in counts, "year_scope")
        require(doc["root"] == "FeatureCollection", "unexpected_root")
        checks = doc["checks"]
        require(type(checks) is dict and checks.keys() == CHECKS and
                all(value is True for value in checks.values()), "incomplete_observation")
        events = doc["forbidden_events"]
        require(type(events) is tuple and not events, "forbidden_or_unknown_event")
        features = doc["features"]
        require(type(features) is tuple and 0 < len(features) <= MAX_FEATURES, "feature_budget")
        seen = set()
        for feature in features:
            require(type(feature) is dict and feature.keys() == {
                "municipality_code", "crs", "geometry_kind"
            }, "feature_shape")
            code = feature["municipality_code"]
            require(type(code) is str and len(code) == 4 and code.isascii() and code.isdecimal()
                    and code not in seen, "municipality_code")
            require(feature["crs"] == "EPSG:3006", "fixture_crs")
            require(feature["geometry_kind"] in ("Polygon", "MultiPolygon"), "geometry_kind")
            seen.add(code)
        require(TARGETS <= seen, "missing_target")
        counts[year] = len(seen)
    return {"status": "synthetic_gml_observation_contract_complete",
            "synthetic_feature_counts": counts, "actual_source_schema_verified": False,
            "xml_parsed": False, "xml_parser_security_verified": False,
            "municipality_codes_verified": False, "geometry_verified": False,
            "historical_fitness_verified": False, "accepted_reference": False,
            "actual_selection_verified": False, "model_evaluation_authorized": False,
            "customer_publication": False, "network_requests": 0}
