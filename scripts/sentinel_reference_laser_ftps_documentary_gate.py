"""Pure offline documentary boundary, not a provider connector or approval gate."""

if __name__ == "__main__":
    print('{"status":"blocked","reason":"documentary_review_only","network_requests":0}')
    raise SystemExit(2)

import hashlib
from types import MappingProxyType

# Public documentary observation; never used as a connection parameter.
DOCUMENTED_HOST = "ftpsks.skogsstyrelsen.se"
FIXTURE_HOST = "ftps.example.invalid"
MAX_EVIDENCE_BYTES = 16384
SCOPE = {
    "directory": "initial_login_directory",
    "mlsd_limit": 1,
    "cwd_limit": 0,
    "retr_limit": 0,
    "retry_limit": 0,
}
EVIDENCE_FIELDS = ("host", "mode", "port", "account_scope", "listing_scope", "terms")


def _report(reason, consistent=False):
    return {
        "status": "blocked",
        "reason": reason,
        "synthetic_documentary_binding_consistent": consistent,
        "actual_provider_mode_verified": False,
        "actual_provider_port_verified": False,
        "actual_account_scope_verified": False,
        "actual_package_rights_verified": False,
        "network_requests": 0,
        "credentials_accessed": False,
        "listing_authorized": False,
        "download_authorized": False,
    }


def documentary_status():
    """Known documentary facts do not fill unknown runtime/rights fields."""
    return {
        **_report("provider_documentary_gaps"),
        "documented_host": DOCUMENTED_HOST,
        "newer_tree_height_documented_as_open": True,
        "legacy_nh_separate_access": True,
        "documented_mode": None,
        "documented_port": None,
        "exact_initial_directory_scope": None,
        "exact_package_terms": None,
    }


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v
                    for k, v in expected.items()))


def rehearse_documentary_binding(review, evidence, candidate):
    """Bind artificial evidence bytes and a reviewed profile to an inert candidate.

    Digest binding is integrity of the supplied fixture only, not proof of
    documentary authenticity, semantics, rights, identity or owner consent.
    No endpoint or raw evidence is returned. No networking or credential code.
    """
    keys = {"synthetic_only", "evidence_sha256", "provenance", "host",
            "mode", "port", "account_scope", "scope", "terms_reviewed"}
    if type(review) is not dict or set(review) != keys or review["synthetic_only"] is not True:
        return _report("synthetic_review_required")
    if type(evidence) is not bytes or not 1 <= len(evidence) <= MAX_EVIDENCE_BYTES:
        return _report("evidence_invalid")
    if (type(review["evidence_sha256"]) is not str
            or review["evidence_sha256"] != hashlib.sha256(evidence).hexdigest()):
        return _report("evidence_binding_mismatch")
    if not _exact(review["provenance"], dict.fromkeys(EVIDENCE_FIELDS, "direct_fixture_statement")):
        return _report("direct_documentary_evidence_required")
    if (type(review["host"]) is not str or review["host"] != FIXTURE_HOST
            or type(review["account_scope"]) is not str
            or review["account_scope"] != "fixture_newer_tree_height_only"
            or review["terms_reviewed"] is not True
            or not _exact(review["scope"], SCOPE)):
        return _report("scope_or_terms_mismatch")
    if type(review["mode"]) is not str or review["mode"] not in ("explicit_tls", "implicit_tls"):
        return _report("mode_unresolved")
    if type(review["port"]) is not int or not 1 <= review["port"] <= 65535:
        return _report("port_unresolved")
    # Only explicit FTPS has been exercised by the existing native fixture.
    if review["mode"] != "explicit_tls":
        return _report("transport_mode_not_rehearsed")
    expected = {"synthetic_only": True, "host": FIXTURE_HOST,
                "mode": review["mode"], "port": review["port"]}
    if not _exact(candidate, expected):
        return _report("candidate_profile_mismatch")
    return _report("synthetic_documentary_binding_complete", True)


# Separate inert connection-policy rehearsal. These are conservative fixture
# budgets, not observed provider capabilities or approved production settings.
FIXTURE_RESOLUTION_MAX_MS = 2000
FIXTURE_RESOLUTION_MAX_AGE_MS = 2000
FIXTURE_SESSION_MAX_MS = 10000
FIXTURE_CONTEXT_ID = "fixture_same_context"
FIXTURE_TRUST_POLICY = MappingProxyType({
    "synthetic_only": True,
    "trust_source": "system_default_only",
    "verify_certificate": True,
    "verify_hostname": True,
    "common_name_fallback": False,
    "custom_ca": False,
    "fixture_ca": False,
    "certificate_override": False,
    "keylog": False,
    "proxy": False,
    "environment_override": False,
    "minimum_tls": "TLSv1.2",
    "maximum_tls": "TLSv1.3",
    "resolution_attempts": 1,
    "control_connect_attempts": 1,
    "data_connect_attempts": 1,
    "fallback": False,
})


def _connection_report(reason, documentary=False, consistent=False):
    return {
        **_report(reason, documentary),
        "synthetic_connection_policy_consistent": consistent,
        "actual_resolution_verified": False,
        "actual_peer_verified": False,
        "actual_trust_store_verified": False,
        "actual_tls_verified": False,
        "actual_connection_authorized": False,
    }


def connection_policy_status():
    """Always HOLD: no production resolution, trust loading or activation."""
    return _connection_report("provider_connection_policy_held")


def _fixture_ip(value):
    # Use only IETF documentation IPv4 ranges. They are NOT an allowlist of
    # production addresses and may never be used to connect from this module.
    import ipaddress
    if type(value) is not str or len(value) > 15:
        return False
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return (str(address) == value and any(address in ipaddress.IPv4Network(prefix)
                for prefix in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24"))
            and address.packed[-1] not in (0, 255))


def _time_ms(value, maximum):
    return type(value) is int and 0 <= value <= maximum


def _peer_observation(value, address, port, resumed):
    """Check exact artificial fields; never interpret them as actual TLS."""
    keys = {"address", "port", "elapsed_ms", "hostname", "certificate_verified",
            "hostname_verified", "context_id", "tls_version", "session_reused"}
    if type(value) is not dict or set(value) != keys:
        return False
    version = value["tls_version"]
    elapsed = value["elapsed_ms"]
    if (type(version) is not str or version not in ("TLSv1.2", "TLSv1.3")
            or not _time_ms(elapsed, FIXTURE_SESSION_MAX_MS)):
        return False
    return _exact(value, {
        "address": address, "port": port, "elapsed_ms": elapsed,
        "hostname": FIXTURE_HOST, "certificate_verified": True,
        "hostname_verified": True, "context_id": FIXTURE_CONTEXT_ID,
        "tls_version": version, "session_reused": resumed,
    })


def rehearse_connection_policy(review, evidence, candidate, policy, observation):
    """Validate a synthetic documentary-to-peer/trust policy, never connect.

    Resolution and handshake observations are supplied artificial values;
    this function cannot establish their truth, trust provenance or authority.
    It has no resolver/socket/context factory, caller-supplied executable,
    credential parameter, production endpoint or trust store access.
    """
    documentary = rehearse_documentary_binding(review, evidence, candidate)
    if documentary["synthetic_documentary_binding_consistent"] is not True:
        return _connection_report(documentary["reason"])
    if not _exact(policy, FIXTURE_TRUST_POLICY):
        return _connection_report("synthetic_trust_policy_mismatch", True)
    keys = {"resolution", "control", "epsv_port", "data"}
    if type(observation) is not dict or set(observation) != keys:
        return _connection_report("synthetic_observation_shape", True)
    resolution = observation["resolution"]
    if (type(resolution) is not dict
            or set(resolution) != {"host", "record_type", "answers", "attempts", "elapsed_ms"}
            or type(resolution["host"]) is not str or resolution["host"] != FIXTURE_HOST
            or type(resolution["record_type"]) is not str or resolution["record_type"] != "A"
            or type(resolution["attempts"]) is not int or resolution["attempts"] != 1
            or not _time_ms(resolution["elapsed_ms"], FIXTURE_RESOLUTION_MAX_MS)):
        return _connection_report("synthetic_resolution_mismatch", True)
    answers = resolution["answers"]
    # No guessing, choice among multiple answers or fallback to another peer.
    if type(answers) is not list or len(answers) != 1 or not _fixture_ip(answers[0]):
        return _connection_report("synthetic_resolution_answer_rejected", True)
    address = answers[0]
    control = observation["control"]
    if not _peer_observation(control, address, candidate["port"], False):
        return _connection_report("synthetic_control_peer_or_tls_mismatch", True)
    port = observation["epsv_port"]
    if type(port) is not int or not 1024 <= port <= 65535 or port == candidate["port"]:
        return _connection_report("synthetic_epsv_port_rejected", True)
    data = observation["data"]
    if (not _peer_observation(data, address, port, True)
            or data["tls_version"] != control["tls_version"]):
        return _connection_report("synthetic_data_peer_or_tls_mismatch", True)
    if not resolution["elapsed_ms"] <= control["elapsed_ms"] <= data["elapsed_ms"]:
        return _connection_report("synthetic_connection_order_rejected", True)
    if control["elapsed_ms"] - resolution["elapsed_ms"] > FIXTURE_RESOLUTION_MAX_AGE_MS:
        return _connection_report("synthetic_resolution_stale", True)
    return _connection_report("synthetic_connection_policy_complete", True, True)


# Future Windows bootstrap boundary: only a fixture plan and observations.
# A bare OpenSSL client context is not the Windows chain engine. In particular,
# importing ROOT/CA certificates alone cannot establish Windows distrust,
# usage restrictions or revocation policy. Never authorize from these fields.
FIXTURE_WINDOWS_ENV_KEYS = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP")
FIXTURE_WINDOWS_PROCESS = MappingProxyType({
    "environment_fixed_before_crypto_import": True,
    "isolated_interpreter": True,
    "executable_provenance_checked": True,
    "crypto_config_provenance_checked": True,
    "crypto_module_provenance_checked": True,
    "inherited_environment": False,
})
FIXTURE_WINDOWS_CONTEXT = MappingProxyType({
    "context_id": FIXTURE_CONTEXT_ID,
    "protocol": "PROTOCOL_TLS_CLIENT",
    "verify_mode": "CERT_REQUIRED",
    "check_hostname": True,
    "common_name_fallback": False,
    "minimum_tls": "TLSv1.2",
    "maximum_tls": "TLSv1.3",
    "keylog_enabled": False,
    "initial_x509_count": 0,
    "initial_ca_count": 0,
    "initial_crl_count": 0,
})
FIXTURE_WINDOWS_TRUST = MappingProxyType({
    "source": "synthetic_windows_system_chain_policy",
    "root_provenance_checked": True,
    "intermediate_not_promoted_to_root": True,
    "disallowed_store_checked": True,
    "server_auth_usage_checked": True,
    "revocation_policy_checked": True,
    "enumeration_complete": True,
    "warnings_or_errors": False,
    "custom_ca": False,
    "openssl_default_paths": False,
    "automatic_root_acquisition": False,
    "network_retrieval": False,
    "store_modified": False,
})
FIXTURE_WINDOWS_STAGES = (
    "environment_checked", "empty_context_configured",
    "synthetic_system_chain_policy_reviewed", "closed_without_connection",
)


def _windows_bootstrap_report(reason, documentary=False, consistent=False):
    return {
        **_connection_report(reason, documentary),
        "synthetic_windows_bootstrap_consistent": consistent,
        "actual_windows_environment_verified": False,
        "actual_windows_chain_policy_verified": False,
        "actual_windows_trust_loaded": False,
        "actual_tls_context_created": False,
        "trust_store_modified": False,
        "bootstrap_authorized": False,
    }


def windows_bootstrap_status():
    """Always HOLD: no actual Windows trust or context initialization."""
    return _windows_bootstrap_report("provider_windows_bootstrap_held")


def rehearse_windows_bootstrap(review, evidence, candidate, policy, observation):
    """Check a fictional pre-connection sequence without touching the host.

    Input is synthetic, never an actual environment dump, certificate store
    inventory, executable path, TLS object or authorizing receipt. No host
    APIs are called. All runtime/trust/authority flags stay false.
    """
    documentary = rehearse_documentary_binding(review, evidence, candidate)
    if documentary["synthetic_documentary_binding_consistent"] is not True:
        return _windows_bootstrap_report(documentary["reason"])
    if not _exact(policy, FIXTURE_TRUST_POLICY):
        return _windows_bootstrap_report("synthetic_trust_policy_mismatch", True)
    if (type(observation) is not dict or set(observation) != {
            "synthetic_only", "platform", "environment_keys", "context",
            "process", "system_chain_policy", "stages"}
            or observation["synthetic_only"] is not True
            or type(observation["platform"]) is not str
            or observation["platform"] != "fixture_win32"):
        return _windows_bootstrap_report("synthetic_windows_shape_rejected", True)

    # A closed fixture allowlist avoids relying on an incomplete denylist of
    # OpenSSL, Python, proxy and keylog overrides. Values are never accepted.
    # Windows variable names are case-insensitive; reject duplicate aliases.
    keys = observation["environment_keys"]
    if (type(keys) is not list or len(keys) != len(FIXTURE_WINDOWS_ENV_KEYS)
            or any(type(key) is not str or len(key) > 10 or not key.isascii()
                   for key in keys)):
        return _windows_bootstrap_report("synthetic_windows_environment_rejected", True)
    normalized = [key.upper() for key in keys]
    if (len(set(normalized)) != len(normalized)
            or set(normalized) != set(FIXTURE_WINDOWS_ENV_KEYS)):
        return _windows_bootstrap_report("synthetic_windows_environment_rejected", True)
    if not _exact(observation["process"], FIXTURE_WINDOWS_PROCESS):
        return _windows_bootstrap_report("synthetic_windows_process_rejected", True)
    if not _exact(observation["context"], FIXTURE_WINDOWS_CONTEXT):
        return _windows_bootstrap_report("synthetic_windows_context_rejected", True)
    if not _exact(observation["system_chain_policy"], FIXTURE_WINDOWS_TRUST):
        return _windows_bootstrap_report("synthetic_windows_chain_policy_rejected", True)
    stages = observation["stages"]
    if (type(stages) is not list or len(stages) != len(FIXTURE_WINDOWS_STAGES)
            or any(type(stage) is not str or stage != expected
                   for stage, expected in zip(stages, FIXTURE_WINDOWS_STAGES))):
        return _windows_bootstrap_report("synthetic_windows_stage_order_rejected", True)
    return _windows_bootstrap_report("synthetic_windows_bootstrap_complete", True, True)


# A logical-store observation plan is not a chain-policy result. Windows can
# aggregate physical siblings into each logical view, with overlap. This
# deliberately excludes Trust/CTL, CRL, MY, keys and physical-store discovery.
# No Windows binding, subprocess, environment read or certificate input.
FIXTURE_WINDOWS_CENSUS_STORES = tuple(
    (location, store)
    for location in ("CURRENT_USER", "LOCAL_MACHINE")
    for store in ("ROOT", "CA", "Disallowed")
)
FIXTURE_WINDOWS_CENSUS_MAX_CERTS = 4096
FIXTURE_WINDOWS_CENSUS_ROW_MAX_MS = 1000
FIXTURE_WINDOWS_CENSUS_MAX_MS = 6000
FIXTURE_WINDOWS_CENSUS_PLAN = MappingProxyType({
    "synthetic_only": True,
    "provider": "CERT_STORE_PROV_SYSTEM_W",
    "open_existing": True,
    "read_only": True,
    "enumeration": "CertEnumCertificatesInStore",
    "terminal": "CRYPT_E_NOT_FOUND",
    "close": "CERT_CLOSE_STORE_CHECK_FLAG",
    "max_certificates_per_store": FIXTURE_WINDOWS_CENSUS_MAX_CERTS,
    "max_row_ms": FIXTURE_WINDOWS_CENSUS_ROW_MAX_MS,
    "max_total_ms": FIXTURE_WINDOWS_CENSUS_MAX_MS,
    "attempts_per_store": 1,
    "network_isolation_required": True,
    "external_deadline_required": True,
    "chain_build": False,
    "automatic_root_acquisition": False,
    "private_key_access": False,
    "certificate_export": False,
    "store_modification": False,
})


def _windows_census_report(reason, consistent=False):
    return {
        **_windows_bootstrap_report(reason),
        "synthetic_windows_census_consistent": consistent,
        "actual_census_executed": False,
        "actual_physical_store_provenance_verified": False,
        "actual_chain_distrust_verified": False,
        "actual_revocation_verified": False,
        "actual_network_isolation_verified": False,
        "actual_store_handles_verified": False,
        "census_authorized": False,
    }


def windows_census_status():
    """Always HOLD: logical-store inventory is not authorized by this model."""
    return _windows_census_report("provider_windows_census_held")


def rehearse_windows_census(plan, observation):
    """Validate bounded fictional store traversal/cleanup; never run it.

    These synthetic counters cannot establish API execution, absence of
    network activity, store contents, provenance, or native chain trust.
    Unknown or missing observations fail closed, including an empty store
    distinguished from an enumeration failure. No counts leave this model.
    """
    if not _exact(plan, FIXTURE_WINDOWS_CENSUS_PLAN):
        return _windows_census_report("synthetic_census_plan_rejected")
    if (type(observation) is not dict or set(observation) != {
            "synthetic_only", "rows", "supervisor"}
            or observation["synthetic_only"] is not True):
        return _windows_census_report("synthetic_census_shape_rejected")
    rows = observation["rows"]
    if type(rows) is not list or len(rows) != len(FIXTURE_WINDOWS_CENSUS_STORES):
        return _windows_census_report("synthetic_census_scope_rejected")
    previous_end = 0
    for row, (location, store) in zip(rows, FIXTURE_WINDOWS_CENSUS_STORES):
        if type(row) is not dict or set(row) != {
                "location", "store", "opened_existing_read_only", "open_calls",
                "certificates_seen", "enumeration_calls", "contexts_consumed",
                "terminal", "close_calls", "close_check_passed",
                "start_ms", "end_ms"}:
            return _windows_census_report("synthetic_census_row_shape_rejected")
        count, start, end = row["certificates_seen"], row["start_ms"], row["end_ms"]
        if not (type(count) is int and 0 <= count <= FIXTURE_WINDOWS_CENSUS_MAX_CERTS
                and _time_ms(start, FIXTURE_WINDOWS_CENSUS_MAX_MS)
                and _time_ms(end, FIXTURE_WINDOWS_CENSUS_MAX_MS)
                and previous_end <= start <= end
                and end - start <= FIXTURE_WINDOWS_CENSUS_ROW_MAX_MS):
            return _windows_census_report("synthetic_census_budget_rejected")
        if not _exact(row, {
                "location": location, "store": store,
                "opened_existing_read_only": True, "open_calls": 1,
                "certificates_seen": count, "enumeration_calls": count + 1,
                "contexts_consumed": count, "terminal": "CRYPT_E_NOT_FOUND",
                "close_calls": 1, "close_check_passed": True,
                "start_ms": start, "end_ms": end}):
            return _windows_census_report("synthetic_census_row_rejected")
        previous_end = end
    supervisor = observation["supervisor"]
    if type(supervisor) is not dict or "elapsed_ms" not in supervisor:
        return _windows_census_report("synthetic_census_supervisor_rejected")
    elapsed = supervisor["elapsed_ms"]
    if not _time_ms(elapsed, FIXTURE_WINDOWS_CENSUS_MAX_MS) or elapsed < previous_end:
        return _windows_census_report("synthetic_census_budget_rejected")
    if not _exact(supervisor, {
            "external_deadline_armed": True, "worker_exit_confirmed": True,
            "worker_handle_released": True, "network_isolation_confirmed": True,
            "elapsed_ms": elapsed, "network_requests": 0, "store_writes": 0,
            "certificate_exports": 0, "chain_calls": 0}):
        return _windows_census_report("synthetic_census_supervisor_rejected")
    return _windows_census_report("synthetic_windows_census_complete", True)


# Fixed, in-memory simulation of the intended native call/ownership protocol.
# No ctypes, DLL, actual certificate, arbitrary backend or callable accepted.
FIXTURE_WINDOWS_WIRE_SCENARIOS = frozenset({
    "complete", "empty", "exact_cap", "stale_success_error",
    "open_denied", "enum_denied", "unexpected_end",
    "over_cap", "deadline", "free_failed", "close_failed",
})
_FIXTURE_OPEN_FLAGS = ("CERT_STORE_OPEN_EXISTING_FLAG", "CERT_STORE_READONLY_FLAG")
_FIXTURE_CLOSE_FLAG = "CERT_CLOSE_STORE_CHECK_FLAG"


class _FixtureWindowsCensusAPI:
    """Fake API with independently maintained handle/context ownership."""

    def __init__(self, scenario):
        self.scenario = scenario
        self.handle = self.context = None
        self.opens = self.enums = self.frees = self.closes = self.consumed = 0
        self.row_enums = self.row_consumed = 0
        self.elapsed = 0
        self.index = -1

    def open(self, location, store, provider, flags):
        self.opens += 1
        self.index += 1
        self.row_enums = self.row_consumed = 0
        assert self.handle is None and self.context is None
        assert (location, store) == FIXTURE_WINDOWS_CENSUS_STORES[self.index]
        assert provider == "CERT_STORE_PROV_SYSTEM_W" and flags == _FIXTURE_OPEN_FLAGS
        if self.scenario == "open_denied" and self.index == 2:
            return None, "ERROR_ACCESS_DENIED"
        self.handle = object()
        return self.handle, "ERROR_SUCCESS"

    def enumerate(self, handle, previous):
        assert handle is self.handle and handle is not None
        assert previous is self.context
        self.enums += 1
        self.row_enums += 1
        # The prior context is consumed by the call even on a null/error return.
        if previous is not None:
            self.consumed += 1
            self.row_consumed += 1
        self.context = None
        if self.index == 2 and self.row_enums == 2:
            if self.scenario == "enum_denied":
                return None, "ERROR_ACCESS_DENIED"
            if self.scenario == "unexpected_end":
                return None, "ERROR_NO_MORE_FILES"
        count = self.index + 1
        if self.scenario == "empty":
            count = 0
        elif self.index == 2 and self.scenario == "exact_cap":
            count = FIXTURE_WINDOWS_CENSUS_MAX_CERTS
        elif self.index == 2 and self.scenario in ("over_cap", "free_failed"):
            count = FIXTURE_WINDOWS_CENSUS_MAX_CERTS + 1
        if self.row_enums > count:
            return None, "CRYPT_E_NOT_FOUND"
        self.context = object()
        if self.scenario == "deadline" and self.index == 2:
            self.elapsed += FIXTURE_WINDOWS_CENSUS_ROW_MAX_MS + 1
        # Non-null success may have an irrelevant stale last-error value.
        error = "ERROR_ACCESS_DENIED" if self.scenario == "stale_success_error" else "ERROR_SUCCESS"
        return self.context, error

    def free(self, context):
        assert context is not None and context is self.context
        self.frees += 1
        if self.scenario == "free_failed":
            return False
        self.context = None
        return True

    def close(self, handle, flag):
        assert handle is self.handle and handle is not None
        assert flag == _FIXTURE_CLOSE_FLAG
        self.closes += 1
        self.handle = None
        # Checked-close failure must never be treated as verified cleanup.
        return self.context is None and not (self.scenario == "close_failed" and self.index == 2)


def _windows_wire_report(reason, api=None, complete=False, cleanup=False):
    return {
        **_windows_census_report(reason, complete),
        "synthetic_windows_wire_complete": complete,
        "synthetic_context_cleanup_verified": cleanup,
        "synthetic_open_calls": api.opens if api is not None else 0,
        "synthetic_enum_calls": api.enums if api is not None else 0,
        "synthetic_consumed_contexts": api.consumed if api is not None else 0,
        "synthetic_explicit_free_calls": api.frees if api is not None else 0,
        "synthetic_close_calls": api.closes if api is not None else 0,
        "actual_windows_api_called": False,
        "actual_external_deadline_verified": False,
    }


def rehearse_windows_census_wire(plan, scenario="complete"):
    """Drive the fixed fake API; return only synthetic aggregate call counts."""
    return _run_windows_census_wire(plan, scenario, False)


def _run_windows_census_wire(plan, scenario, abi):
    if not _exact(plan, FIXTURE_WINDOWS_CENSUS_PLAN):
        return _windows_wire_report("synthetic_census_plan_rejected")
    if type(scenario) is not str or scenario not in FIXTURE_WINDOWS_WIRE_SCENARIOS:
        return _windows_wire_report("synthetic_census_wire_scenario_rejected")
    api = _FixtureWindowsABIAPI(scenario) if abi else _FixtureWindowsCensusAPI(scenario)
    rows = []
    for location, store in FIXTURE_WINDOWS_CENSUS_STORES:
        start = api.elapsed
        handle, _ = api.open(location, store, "CERT_STORE_PROV_SYSTEM_W", _FIXTURE_OPEN_FLAGS)
        if handle is None:
            return _windows_wire_report("synthetic_census_open_failed", api, cleanup=True)
        previous = None
        count = 0
        reason = None
        cleanup = False
        try:
            # One extra call is needed to distinguish exact cap from overflow.
            # No retry even on a null/error return.
            for _ in range(FIXTURE_WINDOWS_CENSUS_MAX_CERTS + 1):
                previous, error = api.enumerate(handle, previous)
                if (api.elapsed - start > FIXTURE_WINDOWS_CENSUS_ROW_MAX_MS
                        or api.elapsed > FIXTURE_WINDOWS_CENSUS_MAX_MS):
                    reason = "synthetic_census_deadline"
                    break
                if previous is None:
                    if error != "CRYPT_E_NOT_FOUND":
                        reason = "synthetic_census_enum_failed"
                    break
                count += 1
                if count > FIXTURE_WINDOWS_CENSUS_MAX_CERTS:
                    reason = "synthetic_census_cap_exceeded"
                    break
            else:
                reason = "synthetic_census_terminal_missing"
        finally:
            # A context returned on cap or deadline is still owned by us.
            # A null/error result already consumed its predecessor.
            try:
                freed = previous is None or api.free(previous)
            finally:
                # Close is attempted once even when freeing fails.
                closed = api.close(handle, _FIXTURE_CLOSE_FLAG)
            cleanup = freed and closed and api.context is None and api.handle is None
        if not cleanup:
            return _windows_wire_report("synthetic_census_cleanup_unverified", api)
        if reason is not None:
            return _windows_wire_report(reason, api, cleanup=True)
        rows.append({
            "location": location, "store": store, "opened_existing_read_only": True,
            "open_calls": 1, "certificates_seen": count, "enumeration_calls": api.row_enums,
            "contexts_consumed": api.row_consumed, "terminal": "CRYPT_E_NOT_FOUND",
            "close_calls": 1, "close_check_passed": True, "start_ms": start, "end_ms": api.elapsed,
        })
    # These are explicitly fictional supervisor assertions for the #1987
    # shape validator, NOT actual process or network isolation observations.
    observation = {"synthetic_only": True, "rows": rows,
                   "supervisor": {"external_deadline_armed": True, "worker_exit_confirmed": True,
                                  "worker_handle_released": True, "network_isolation_confirmed": True,
                                  "elapsed_ms": api.elapsed, "network_requests": 0, "store_writes": 0,
                                  "certificate_exports": 0, "chain_calls": 0}}
    if abi and api.fault:
        return _windows_wire_report("synthetic_abi_callback_fault", api)
    result = rehearse_windows_census(plan, observation)
    if not result["synthetic_windows_census_consistent"]:
        return _windows_wire_report(result["reason"], api, cleanup=True)
    return _windows_wire_report("synthetic_windows_wire_complete", api, complete=True, cleanup=True)


# Reviewed candidate values from Windows SDK wincrypt.h; no actual SDK or
# executable provenance on the owner's host has been established.
WINDOWS_CENSUS_ABI_PLAN = MappingProxyType({
    "candidate_only": True, "platform": "win32", "architecture": "x64",
    "python_implementation": "CPython", "python_version": "3.12.10",
    "pointer_bits": 64, "dword_bits": 32, "bool_bits": 32, "wchar_bits": 16,
    "dll": "Crypt32.dll", "calling_convention": "WINAPI",
    "system32_only_required": True, "use_last_error_required": True,
    "provider": 10, "current_user_flags": 0x0001C000,
    "local_machine_flags": 0x0002C000, "checked_close_flag": 2,
    "normal_terminal": 0x80092004,
})
_ABI_LOCATION_FLAGS = MappingProxyType({"CURRENT_USER": 0x0001C000,
                                        "LOCAL_MACHINE": 0x0002C000})
_ABI_ERRORS = MappingProxyType({"ERROR_SUCCESS": 0, "ERROR_ACCESS_DENIED": 5,
                               "ERROR_NO_MORE_FILES": 18, "CRYPT_E_NOT_FOUND": 0x80092004})


def windows_native_candidate_status():
    """No DLL binding or executable/host approval exists in this module."""
    return {
        **_windows_wire_report("windows_native_candidate_held"),
        "synthetic_abi_marshalling_verified": False,
        "actual_dll_loaded": False, "actual_abi_verified": False,
        "actual_runtime_pin_verified": False, "actual_last_error_verified": False,
        "native_execution_authorized": False,
    }


class _FixtureWindowsABIAPI(_FixtureWindowsCensusAPI):
    """Call real ctypes callback trampolines, never an OS DLL.

    Callback addresses are owned by this object; opaque high-bit tokens are
    never dereferenced. Only the locally allocated UTF-16 store-name buffer is
    read. Error slot is an artificial DWORD, not Windows GetLastError.
    """

    def __init__(self, scenario):
        super().__init__(scenario)
        import ctypes as c
        self.c = c
        self.fault = False
        self.last = c.c_uint32(0)
        self.handle_token = self.context_token = None
        # Win32 WINAPI on Windows, C ABI synthetic check elsewhere. Explicit
        # Windows widths avoid Linux wchar_t and C long width assumptions.
        fn = getattr(c, "WINFUNCTYPE", c.CFUNCTYPE)
        pointer, dword, boolean = c.c_void_p, c.c_uint32, c.c_int32

        def guarded(action, failure):
            def callback(*args):
                try:
                    return action(*args)
                except Exception:
                    self.fault = True
                    self.last.value = 5
                    return failure
            return callback

        self.open_call = fn(pointer, pointer, dword, c.c_size_t, dword, pointer)(
            guarded(self._open_callback, None))
        self.enum_call = fn(pointer, pointer, pointer)(guarded(self._enum_callback, None))
        self.free_call = fn(boolean, pointer)(guarded(self._free_callback, 0))
        self.close_call = fn(boolean, pointer, dword)(guarded(self._close_callback, 0))

    def _open_callback(self, provider, encoding, crypto_provider, flags, name_pointer):
        location, store = FIXTURE_WINDOWS_CENSUS_STORES[self.index + 1]
        if (provider, encoding, crypto_provider, flags) != (10, 0, 0, _ABI_LOCATION_FLAGS[location]):
            raise ValueError("fixture open arguments")
        # Pointer references only our own exact fixed-size UTF-16 buffer.
        if name_pointer != self.c.addressof(self.name_buffer):
            raise ValueError("fixture name pointer")
        expected = store.encode("utf-16-le") + b"\x00\x00"
        units = tuple(int.from_bytes(expected[i:i + 2], "little") for i in range(0, len(expected), 2))
        if tuple(self.name_buffer) != units:
            raise ValueError("fixture name")
        handle, error = super().open(location, store, "CERT_STORE_PROV_SYSTEM_W", _FIXTURE_OPEN_FLAGS)
        self.last.value = _ABI_ERRORS[error]
        self.handle_token = None if handle is None else 0x100000000 + self.index + 1
        return self.handle_token

    def _enum_callback(self, handle, previous):
        if handle != self.handle_token or previous != self.context_token:
            raise ValueError("fixture context ownership")
        context, error = super().enumerate(self.handle, self.context)
        self.last.value = _ABI_ERRORS[error]
        self.context_token = None if context is None else 0x200000000 + self.row_enums
        return self.context_token

    def _free_callback(self, previous):
        if previous != self.context_token or previous is None:
            raise ValueError("fixture free ownership")
        ok = super().free(self.context)
        if ok:
            self.context_token = None
        return -1 if ok else 0  # BOOL nonzero, not only 1

    def _close_callback(self, handle, flag):
        if handle != self.handle_token or flag != 2:
            raise ValueError("fixture close arguments")
        ok = super().close(self.handle, _FIXTURE_CLOSE_FLAG)
        self.handle_token = None
        return -1 if ok else 0

    def _symbolic_error(self):
        return next((name for name, value in _ABI_ERRORS.items() if value == self.last.value),
                    "fixture_unknown_error")

    def open(self, location, store, provider, flags):
        if provider != "CERT_STORE_PROV_SYSTEM_W" or flags != _FIXTURE_OPEN_FLAGS:
            raise ValueError("fixture open policy")
        raw = store.encode("utf-16-le") + b"\x00\x00"
        units = tuple(int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2))
        self.name_buffer = (self.c.c_uint16 * len(units))(*units)
        token = self.open_call(10, 0, 0, _ABI_LOCATION_FLAGS[location],
                               self.c.addressof(self.name_buffer))
        return token, self._symbolic_error()

    def enumerate(self, handle, previous):
        token = self.enum_call(handle, previous)
        return token, self._symbolic_error()

    def free(self, previous):
        return bool(self.free_call(previous))

    def close(self, handle, flag):
        if flag != _FIXTURE_CLOSE_FLAG:
            raise ValueError("fixture close policy")
        return bool(self.close_call(handle, 2))


def rehearse_windows_native_abi(abi_plan, census_plan, scenario="complete"):
    """64-bit fixture marshalling only; all native execution stays disabled."""
    report = windows_native_candidate_status()
    if not _exact(abi_plan, WINDOWS_CENSUS_ABI_PLAN):
        return dict(report, reason="synthetic_abi_plan_rejected")
    import ctypes as c
    if tuple(c.sizeof(t) for t in (c.c_void_p, c.c_size_t, c.c_uint32,
                                  c.c_int32, c.c_uint16)) != (8, 8, 4, 4, 2):
        return dict(report, reason="synthetic_abi_width_rejected")
    result = _run_windows_census_wire(census_plan, scenario, True)
    # Completion means every callback used by that particular path met the
    # fixture checks; explicit free is seen only on abort paths. Negative paths
    # remain blocked, even where synthetic cleanup is verified.
    return {**report, **result,
            "synthetic_abi_marshalling_verified": result["synthetic_windows_wire_complete"]}
