"""Documentary, closed-enum inventory; never an operational authorization gate.

Only fixed status codes and provenance categories are accepted, not screenshots,
credentials, JWTs, URLs, actual account identifiers, or provider responses.
A declared provenance is not authenticated. Output deliberately remains HOLD.
"""

# Separate UI observations from independent validation of effective controls.
OWNER = ("owner_ui", "independent_review")
REVIEW = ("independent_review",)
GATES = (
    ("issuer_jwks", OWNER),
    ("workspace_service_account", OWNER),
    ("member_role", OWNER),
    ("no_active_credentials", OWNER),
    ("workspace_connector_scope", OWNER),
    ("workspace_api_monthly_cap", OWNER),
    ("pay_as_you_go_off", OWNER),
    ("effective_budget_enforcement", REVIEW),
    ("repository_subject_template", ("github_readonly", "independent_review")),
    ("workflow_subject_binding", REVIEW),
    ("protected_execution_context", REVIEW),
    ("provider_subject_enforcement", REVIEW),
    ("confidential_proof_handoff", REVIEW),
    ("credential_expiry_revocation", REVIEW),
    ("durable_attempt_custody", REVIEW),
    ("owner_exact_activation_approval", REVIEW),
)
GATE_NAMES = tuple(name for name, _ in GATES)
UNKNOWN = {"status": "unknown", "source": "none"}


def inventory(observations):
    """Classify a complete fixed-key inventory; malformed input fails closed.

    The caller supplies categorical observations, not live verification. Even
    independent_review is only a declaration and must never grant authority.
    """
    result = {
        "status": "HOLD",
        "valid_input": False,
        "documentary_complete": False,
        "documentary_matching": 0,
        "unknown": list(GATE_NAMES),
        "mismatch": [],
        "insufficient_source": [],
        "activation_authorized": False,
        "registration_authorized": False,
        "token_mint_authorized": False,
        "api_authorized": False,
        "provider_calls": 0,
    }
    if type(observations) is not dict or observations.keys() != set(GATE_NAMES):
        return result
    for obs in observations.values():
        if type(obs) is not dict or obs.keys() != {"status", "source"}:
            return result
        status, source = obs["status"], obs["source"]
        if type(status) is not str or type(source) is not str:
            return result
        if status not in ("unknown", "match", "mismatch"):
            return result
        if source not in ("none", "owner_ui", "owner_report", "github_readonly",
                          "provider_documentation", "independent_review"):
            return result
        if (status == "unknown") != (source == "none"):
            return result
    result.update(valid_input=True, unknown=[])
    for name, allowed in GATES:
        obs = observations[name]
        if obs["status"] == "unknown":
            result["unknown"].append(name)
        elif obs["status"] == "mismatch":
            result["mismatch"].append(name)
        elif obs["source"] not in allowed:
            result["insufficient_source"].append(name)
        else:
            result["documentary_matching"] += 1
    result["documentary_complete"] = result["documentary_matching"] == len(GATES)
    return result
