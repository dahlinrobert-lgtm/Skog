"""Synthetic claims contract only. No JWT parsing, signature verification or network."""
from dataclasses import dataclass

@dataclass(frozen=True)
class FixtureClaims:
    issuer: str
    audience: str
    subject: str
    expires: int


def verify_fixture_subject(token, *, resolve, now):
    """Return (status, subject or None) for trusted synthetic fixture claims.

    This is deliberately not a real token parser or cryptographic verifier.
    """
    if type(token) is not str or not token.startswith("fixture:") or len(token) > 256:
        return 401, None
    try:
        claims = resolve(token)
        if type(claims) is not FixtureClaims:
            return 401, None
        if (type(claims.issuer) is not str or claims.issuer != "fixture-issuer"
                or type(claims.audience) is not str or claims.audience != "fixture-property"
                or type(claims.subject) is not str or not claims.subject
                or len(claims.subject) > 256 or type(claims.expires) is not int
                or type(now) is not int or claims.expires <= now):
            return 401, None
        return 200, claims.subject
    except Exception:
        return 503, None


def decide_fixture(token, *, resolve, entitlement, now):
    """Return HTTP-like fixture decision; no real authentication."""
    status, subject = verify_fixture_subject(token, resolve=resolve, now=now)
    if status != 200:
        return status
    try:
        return 200 if entitlement(subject, "fixture-property") is True else 403
    except Exception:
        return 503
