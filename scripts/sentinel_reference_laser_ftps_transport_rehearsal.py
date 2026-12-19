"""Finite artificial explicit-FTPS inventory transcript, never a network client.

No host, directory, account, credential, socket, TLS library, file or storage
adapter is accepted. A synthetic TLS verdict is not real certificate evidence.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

from . import sentinel_reference_laser_ftps_inventory_contract as inventory

MAX_ELAPSED_MS = 10000
MAX_CHUNKS = 16
# Closed transcript; no real FTP commands or live connection are dispatched.
PHASES = (
    ("greeting", (220,)),
    ("explicit_tls", (234,)),
    ("peer_verified", (True,)),
    ("fixture_authenticated", (230,)),
    ("pbsz_zero", (200,)),
    ("protected_data", (200,)),
    ("single_inventory_start", (125, 150)),
    ("data_peer_verified", (True,)),
    ("inventory_data", None),
    ("inventory_complete", (226,)),
    ("session_closed", (221,)),
)

REASONS = (
    "synthetic_greeting_failed", "synthetic_tls_failed",
    "synthetic_peer_unverified", "synthetic_auth_failed",
    "synthetic_pbsz_failed", "synthetic_data_protection_failed",
    "synthetic_inventory_start_failed", "synthetic_data_peer_unverified", "synthetic_data_invalid",
    "synthetic_inventory_incomplete", "synthetic_cleanup_unverified",
)


def _report(reason, census=None):
    return {**inventory._report(reason, census), "synthetic_only": True,
            "actual_tls_verified": False, "actual_listing_complete": False,
            "retry_authorized": False}


def _chunks(value):
    if type(value) is not list or not 1 <= len(value) <= MAX_CHUNKS:
        return None
    data = bytearray()
    for chunk in value:
        if (type(chunk) is not bytes or not chunk
                or len(data) + len(chunk) > inventory.MAX_FIXTURE_BYTES):
            return None
        data.extend(chunk)
    return bytes(data)


def rehearse_transcript(transcript):
    """Review one fabricated fixed-order transcript; suppress partial census.

    elapsed_ms values model a shared budget only, not a live deadline. The
    inventory payload is artificial JSON, not actual MLSD wire framing.
    No callable, client, transport, or external data source can be supplied.
    """
    if type(transcript) is not list or len(transcript) != len(PHASES):
        return _report("synthetic_transcript_shape")
    prior_ms = 0
    data = None
    for i, (row, (phase, expected)) in enumerate(zip(transcript, PHASES)):
        if (type(row) is not dict or set(row) != {"phase", "value", "elapsed_ms"}
                or type(row["phase"]) is not str or row["phase"] != phase):
            return _report("synthetic_transcript_order")
        elapsed = row["elapsed_ms"]
        if type(elapsed) is not int or not prior_ms <= elapsed <= MAX_ELAPSED_MS:
            return _report("synthetic_deadline")
        prior_ms = elapsed
        value = row["value"]
        if expected is None:
            data = _chunks(value)
            if data is None:
                return _report(REASONS[i])
        elif not any(type(value) is type(v) and value == v for v in expected):
            return _report(REASONS[i])
    # Only after the terminal completion AND clean close can a complete
    # aggregate fixture be reviewed. Never expose transcript data or names.
    checked = inventory.review_synthetic(data)
    if checked["reason"] != "synthetic_inventory_complete":
        return _report(checked["reason"])
    return _report("synthetic_inventory_transport_complete", checked["synthetic_census"])
