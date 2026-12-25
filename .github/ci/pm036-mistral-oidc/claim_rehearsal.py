"""Fixed hypothetical claim comparison only; never validates or requests JWTs."""

# Deliberately fictitious repo/IDs, subject and audience; no real token material.
EXPECTED = (
    ("iss", "https://issuer.example.invalid"),
    ("aud", "mistral-auth:SYNTHETIC-NOT-A-REGISTRATION"),
    ("sub", "repo:example-owner@100/example-repo@200:environment:synthetic-oidc"),
    ("repository", "example-owner/example-repo"),
    ("repository_id", "200"),
    ("repository_owner_id", "100"),
    ("ref", "refs/heads/main"),
    ("environment", "synthetic-oidc"),
    ("workflow_ref", "example-owner/example-repo/.github/workflows/synthetic-oidc.yml@refs/heads/main"),
    ("sha", "a" * 40),
    ("event_name", "workflow_dispatch"),
    ("run_attempt", "1"),
    ("actor_id", "300"),
    ("runner_environment", "github-hosted"),
)
TIMES = {"iat": 1000, "nbf": 1000, "exp": 1060}
# Fixed virtual clock, not a real provider token TTL or a trusted clock.
NOW = 1010


def rehearse(claims, *, stop=False):
    """Compare a closed mock record. No actual token parsing or authority."""
    result = {
        "status": "HOLD",
        "synthetic_claim_match": False,
        "authentication_verified": False,
        "token_mint_authorized": False,
        "registration_authorized": False,
        "api_authorized": False,
        "provider_calls": 0,
    }
    if type(stop) is not bool or stop or type(claims) is not dict:
        return result
    expected = dict(EXPECTED) | TIMES
    if claims.keys() != expected.keys():
        return result
    if any(type(claims[k]) is not type(v) or claims[k] != v
           for k, v in expected.items()):
        return result
    if not claims["iat"] <= NOW < claims["exp"] or not claims["nbf"] <= NOW:
        return result
    result["synthetic_claim_match"] = True
    return result
