"""Socket-free, mandatory-scope fixture adapter (not an HTTP endpoint).

This wrapper intentionally does not expose `require_scope` to a caller.
It does not verify JWTs or supply production tenant/entitlement authority.
"""
from scripts.private_property_synthetic_transport import handle


def handle_strict_fixture(store, method, content_type, token, chunks, *,
                          verify, entitled, scoped_entitled, admit):
    """Call the synthetic transport with an unconditional scope requirement."""
    return handle(
        store, method, content_type, token, chunks,
        verify=verify, entitled=entitled,
        scoped_entitled=scoped_entitled, admit=admit,
        require_scope=True,
    )
