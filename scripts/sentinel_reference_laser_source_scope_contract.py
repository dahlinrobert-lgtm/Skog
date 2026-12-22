"""Inert product/role boundary for the initial tree-height catalog.

Only artificial, closed identifiers are accepted. This is not a provider
manifest, a credential resolver, an acquisition plan or a validation result.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_source_scope_contract"}')
    raise SystemExit(2)

from types import MappingProxyType

# The initial catalog can cover only the newer tree-height product.
# Auxiliary sources are documentary context only; none is a Sentinel
# independent reference or a fallback acquisition route.
_FIXTURE_ROWS = (
    ("fixture_laser_skog", "fixture_initial_catalog", "fixture_g2_mrf_g3_cog"),
    ("fixture_laser_nh", "fixture_documentary_context", "fixture_legacy_unspecified"),
    ("fixture_damage_risk", "fixture_documentary_context", "fixture_risk_unspecified"),
    ("fixture_slu_forest_map", "fixture_documentary_context", "fixture_modeled_geotiff"),
)
FIXTURE_PRODUCTS = MappingProxyType({p: (r, f) for p, r, f in _FIXTURE_ROWS})


def _report(reason, consistent=False):
    return {
        "decision": "HOLD",
        "reason": reason,
        "synthetic_source_scope_consistent": consistent,
        "actual_product_verified": False,
        "actual_account_scope_verified": False,
        "actual_provider_profile_verified": False,
        "actual_dataset_rights_verified": False,
        "actual_independent_validation_verified": False,
        "owner_approval_verified": False,
        "credentials_accessed": False,
        "listing_authorized": False,
        "download_authorized": False,
        "storage_write_authorized": False,
        "fallback_authorized": False,
        "network_requests": 0,
    }


def rehearse_source_scope(plan):
    """Check a finite plan; no paths, URLs, credentials or arbitrary labels."""
    if (type(plan) is not dict or set(plan) != {
            "synthetic_only", "catalog_product", "sources", "fallback", "validation"}
            or plan["synthetic_only"] is not True or plan["fallback"] is not False
            or type(plan["catalog_product"]) is not str
            or plan["catalog_product"] != "fixture_laser_skog"
            or type(plan["validation"]) is not str
            or plan["validation"] != "fixture_independent_validation_pending"):
        return _report("fixture_source_plan_rejected")
    rows = plan["sources"]
    if type(rows) is not list or not 1 <= len(rows) <= len(_FIXTURE_ROWS):
        return _report("fixture_source_rows_rejected")
    seen = set()
    for row in rows:
        if (type(row) is not dict or set(row) != {"product", "role", "format_family"}
                or any(type(v) is not str for v in row.values())):
            return _report("fixture_source_row_shape_rejected")
        product = row["product"]
        if product in seen or product not in FIXTURE_PRODUCTS:
            return _report("fixture_source_identity_rejected")
        if (row["role"], row["format_family"]) != FIXTURE_PRODUCTS[product]:
            return _report("fixture_source_role_or_format_rejected")
        seen.add(product)
    if "fixture_laser_skog" not in seen:
        return _report("fixture_catalog_product_missing")
    return _report("synthetic_source_scope_complete", True)
