"""Synthetic claims contract only. No JWT parsing, signature verification or network."""
from dataclasses import dataclass

@dataclass(frozen=True)
class FixtureClaims:
    issuer: str
    audience: str
    subject: str
    expires: int

def decide_fixture(token, *, resolve, entitlement, now):
    """Return HTTP-like decision; resolver is a trusted synthetic fixture."""
    if type(token) is not str or not token.startswith("fixture:") or len(token) > 256:
        return 401
    try:
        claims = resolve(token)
        if type(claims) is not FixtureClaims:
            return 401
        if (claims.issuer != "fixture-issuer" or claims.audience != "fixture-property"
                or type(claims.subject) is not str or not claims.subject
                or len(claims.subject) > 256 or type(claims.expires) is not int
                or type(now) is not int or claims.expires <= now):
            return 401
        return 200 if entitlement(claims.subject, "fixture-property") is True else 403
    except Exception:
        return 503
