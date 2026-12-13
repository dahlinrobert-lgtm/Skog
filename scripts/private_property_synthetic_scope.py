"""Synthetic authorization scope contract; no real identity or storage access.

A scope is immutable server-side fixture data, never a request-body flag.
This module is deliberately not a production permission source.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class FixtureEntitlement:
    subject: str
    tenant: str
    product: str
    municipalities: frozenset
    active: bool


def authorize_fixture_scope(subject, *, tenant, municipality, lookup):
    """Return HTTP-like fixture decision; 200 means scope admitted, not index ready.

    Denials are independent of data availability and never imply no-match.
    """
    if (type(subject) is not str or not subject or len(subject) > 256 or
            type(tenant) is not str or not tenant or len(tenant) > 128 or
            type(municipality) is not str or len(municipality) != 4 or
            not municipality.isascii() or not municipality.isdigit()):
        return 403
    if not callable(lookup):
        return 503
    try:
        record = lookup(subject, tenant)
        if type(record) is not FixtureEntitlement:
            return 403
        if (type(record.subject) is not str or record.subject != subject or
                type(record.tenant) is not str or record.tenant != tenant or
                type(record.product) is not str or record.product != "fixture-property" or
                record.active is not True or type(record.municipalities) is not frozenset or
                not record.municipalities or
                any(type(code) is not str or len(code) != 4 or
                    not code.isascii() or not code.isdigit()
                    for code in record.municipalities)):
            return 403
        return 200 if municipality in record.municipalities else 403
    except Exception:
        return 503
