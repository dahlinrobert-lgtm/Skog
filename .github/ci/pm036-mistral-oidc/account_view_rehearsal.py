"""Categorical, offline rehearsal for the owner service-account view.

These are caller declarations, not authenticated or fresh portal evidence.
No names, IDs, credentials, actual counts or raw content are accepted.
"""
from readiness_inventory import GATE_NAMES, UNKNOWN, inventory

FIELDS = {
    "account": ("expected", "other", "not_visible"),
    "roles": ("member_only", "other", "not_visible"),
    "workload_identity": ("empty", "present", "not_visible"),
    "api_keys": ("empty", "present", "not_visible"),
    "shared_resources": ("none_visible", "present", "not_visible"),
}


def rehearse_account_view(view):
    """Classify a sanitized view; do not infer actual access or authorization."""
    blank = {name: dict(UNKNOWN) for name in GATE_NAMES}
    valid = (type(view) is dict and view.keys() == set(FIELDS)
             and all(type(view[k]) is str and view[k] in values
                     for k, values in FIELDS.items()))
    if valid:
        def mark(name, state):
            blank[name] = {"status": state, "source": "owner_ui"}

        if view["account"] == "other":
            mark("workspace_service_account", "mismatch")
        elif view["account"] == "expected":
            mark("workspace_service_account", "match")
            if view["roles"] != "not_visible":
                mark("member_role", "match" if view["roles"] == "member_only"
                     else "mismatch")
            credentials = (view["workload_identity"], view["api_keys"])
            if "present" in credentials:
                mark("no_active_credentials", "mismatch")
            elif credentials == ("empty", "empty"):
                mark("no_active_credentials", "match")

    # A visible empty list alone never establishes isolation, nor can this
    # classifier infer pending registrations, cached sessions or effective roles.
    return {
        "valid_view": valid,
        "observations": blank,
        "shared_resource_view": view["shared_resources"] if valid else "not_visible",
        "effective_access_verified": False,
        "pending_registration_verified": False,
        "inventory": inventory(blank),
    }
