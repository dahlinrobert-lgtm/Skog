"""Offline FTPS control/data sequencing candidate; never a network client.

The numeric responses, TLS verdicts, credential phases and port are artificial.
No actual account, credential, hostname, socket, path or callable is accepted.
"""
if __name__ == "__main__":
    print('{"status":"blocked","reason":"ftps_activation_not_implemented","network_requests":0}')
    raise SystemExit(2)

from . import sentinel_reference_laser_ftps_directory_discovery as discovery
from . import sentinel_reference_laser_ftps_transport_rehearsal as transport

# Strict explicit-TLS/EPSV candidate, not an observed server capability.
# Command labels describe intent only and contain no arguments/secret bytes.
COMMAND_LIMIT = 9
EVENTS = (
    ("greeting", (220,)),
    ("AUTH_TLS", (234,)),
    ("control_certificate_and_hostname_verified", (True,)),
    ("control_tls_version", ("TLSv1.2", "TLSv1.3")),
    ("USER_fixture_only", (331,)),
    ("PASS_fixture_only", (230,)),
    ("PBSZ_0", (200,)),
    ("PROT_P", (200,)),
    ("TYPE_I", (200,)),
    ("EPSV", (229,)),
    ("epsv_numeric_port", None),
    ("data_peer_matches_control", (True,)),
    ("MLSD_no_argument", (125, 150)),
    ("data_certificate_and_hostname_verified", (True,)),
    ("data_tls_version", ("TLSv1.2", "TLSv1.3")),
    ("inventory_data", None),
    ("inventory_complete", (226,)),
    ("QUIT", (221,)),
    ("control_and_data_closed", (True,)),
)


def _report(reason, census=None, digest=None):
    return {**discovery._report(reason, census, digest),
            "synthetic_command_limit": COMMAND_LIMIT,
            "actual_control_tls_verified": False,
            "actual_data_tls_verified": False,
            "actual_credentials_verified": False,
            "actual_provider_mode_verified": False,
            "actual_provider_port_verified": False,
            "owner_activation_authorized": False}


def rehearse_candidate(scope, events):
    if not discovery._exact(scope, discovery.SCOPE):
        return _report("synthetic_scope_mismatch")
    if type(events) is not list or len(events) != len(EVENTS):
        return _report("synthetic_candidate_shape")
    prior = 0
    values = {}
    elapsed = {}
    for row, (event, expected) in zip(events, EVENTS):
        if (type(row) is not dict or set(row) != {"event", "value", "elapsed_ms"}
                or type(row["event"]) is not str or row["event"] != event):
            return _report("synthetic_candidate_order")
        current = row["elapsed_ms"]
        if type(current) is not int or not prior <= current <= transport.MAX_ELAPSED_MS:
            return _report("synthetic_deadline")
        prior = current
        value = row["value"]
        if event == "epsv_numeric_port":
            if type(value) is not int or not 1 <= value <= 65535:
                return _report("synthetic_epsv_port_invalid")
        elif event == "inventory_data":
            if transport._chunks(value) is None:
                return _report("synthetic_data_invalid")
        elif not any(type(value) is type(v) and value == v for v in expected):
            return _report("synthetic_candidate_phase_failed")
        values[event] = value
        elapsed[event] = current
    # Only after all control, protected data and terminal cleanup checks.
    # No transport calls are performed; reuse the earlier artificial transcript.
    projection = (
        "greeting", "AUTH_TLS", "control_certificate_and_hostname_verified",
        "PASS_fixture_only", "PBSZ_0", "PROT_P", "MLSD_no_argument",
        "data_certificate_and_hostname_verified", "inventory_data",
        "inventory_complete", "QUIT",
    )
    transcript = [{"phase": phase, "value": values[event], "elapsed_ms": elapsed[event]}
                  for (phase, _), event in zip(transport.PHASES, projection)]
    checked = discovery.rehearse_initial_discovery(scope, transcript)
    if checked["reason"] != "synthetic_initial_directory_census_complete":
        return _report(checked["reason"])
    return _report("synthetic_ftps_candidate_complete", checked["synthetic_census"],
                   checked["synthetic_listing_sha256"])
