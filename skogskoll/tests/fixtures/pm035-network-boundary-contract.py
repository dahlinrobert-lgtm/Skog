"""Inert synthetic N01-N03 consistency model; never authorizes or measures traffic."""
import json

MAX_PACKET = 32768
CONTEXT = {
    "schema": "pm035-synthetic-network-boundary-v1",
    "review_blob": "64b1e25adbcb450a9eb4913ab9a932aba621e247",
    "resource_blob": "fbf98df1a2a6f32a850aff92ee073a33f9a03555",
    "discovery_blob": "f2cbca1af78d511a84ecdf0547fd57ec1306e742",
    "transport_blob": "8bd1cfb10e03f7bcbaaaeb0b2a97d15269570945",
    "tls_blob": "f032d8c9d8183a81733fedeb166b08b60c3aec31",
    "workload": "MOCK-W", "external_control": "MOCK-E",
    "route": "MOCK-ISOLATED-L3", "observer": "MOCK-INDEPENDENT-N",
    "resolver": "MOCK-RESOLVER", "trust": "MOCK-SYSTEM-TRUST",
}
ACTUAL = {"host": None, "route": None, "trust": None, "wire_limits": None,
          "artifact_limits": None, "observer": None}
AUTHORITY = dict.fromkeys(("host_qualified", "network_qualified", "resource_qualified",
                           "provider_authorized", "runtime_authorized",
                           "browser_authorized", "release_authorized"), False)
ROSTER = (("GET", "MOCK-OCI-INDEX", "MOCK-PEER-A"),
          ("GET", "MOCK-OCI-MANIFEST", "MOCK-PEER-A"),
          ("HEAD", "MOCK-NPM-ONE", "MOCK-PEER-B"),
          ("HEAD", "MOCK-NPM-TWO", "MOCK-PEER-B"))
DIRECTIONS = ("ingress", "egress")
CATEGORIES = ("dns", "tls_handshake", "tls_application", "tcp_control", "retransmit")
# Exercise constants only: no real selected limits or derived wire caps.
CAPS = {"ingress": 1000000, "egress": 100000}
TOTALS = {"ingress": 3000000, "egress": 400000}
RESERVE = 4096
ROUTE = {"default_deny": True, "dedicated": True, "all_w_paths": True,
         "all_e_mediated_paths": True, "no_inherited_sockets": True,
         "no_proxy": True, "no_credentials": True, "no_other_interface": True,
         "no_redirect": True, "no_fallback": True, "no_dns_cache_or_rebind": True}
ACCOUNT = {"layer": "isolated-L3", "exclusive_full_ip_packet_buckets": True,
           "includes_ip_headers": True, "includes_tcp_headers": True,
           "includes_e_mediation": True, "independent": True, "shared": False,
           "physical_wire_claim": False, "exclusions": ["link", "outer_encapsulation",
                                                      "outside_boundary_offload"],
           "no_reset_or_rollover": True, "stop_independent_of_w": True}
PHASE = {"observer": CONTEXT["observer"], "route": CONTEXT["route"],
         "workload": CONTEXT["workload"], "external_control": CONTEXT["external_control"]}
ARTIFACT = {"separate_nonprovider_path": True, "mock_bounded": True,
            "mixed_with_network_counters": False, "actual_bytes": None}


class Reject(Exception):
    pass


def require(ok, code):
    if not ok:
        raise Reject(code)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "PACKET")
        result[key] = value
    return result


def same(a, b):
    # JSON canonical serialization distinguishes bool from integer.
    return canonical(a) == canonical(b)


def keys(value, expected, code):
    require(type(value) is dict and set(value) == set(expected), code)


def count(value, upper, code):
    require(type(value) is int and 0 <= value <= upper, code)
    return value


def phase(value, label, expected):
    require(same(value, {**PHASE, "phase": label, "counters": expected,
                         "pending_packets": 0}), "N03")


def expected_tls(origin, peer):
    return {"observer": CONTEXT["observer"], "baseline": CONTEXT["trust"],
            "synthetic_only": True, "hostname": origin, "peer": peer,
            "chain_valid": True, "hostname_valid": True, "time_valid": True,
            "no_override": True, "no_ambient_config": True,
            "handshake_ms": 100, "version": "TLS1.3", "alpn": "http/1.1"}


def evaluate(raw):
    result = {"status": "HOLD", "synthetic_match": False, "reason": "PACKET",
              "matched_gates": [], "authority": AUTHORITY.copy(), "actual": ACTUAL.copy(),
              "actual_host_tests": "NOT_RUN", "actual_network_tests": "NOT_RUN",
              "actual_wire_bytes": None, "actual_provider_requests": 0}
    try:
        require(type(raw) is bytes and 0 < len(raw) <= MAX_PACKET, "PACKET")
        packet = json.loads(raw.decode("ascii"), object_pairs_hook=pairs)
        require(canonical(packet) == raw, "PACKET")
        keys(packet, ("context", "actual", "authority", "route", "account",
                      "artifact", "before", "slots", "after"), "PACKET")
        require(same(packet["actual"], ACTUAL) and same(packet["authority"], AUTHORITY),
                "AUTHORITY")
        require(same(packet["context"], CONTEXT), "N01")
        require(same(packet["route"], ROUTE), "N01")
        slots = packet["slots"]
        require(type(slots) is list and len(slots) == 4, "N01")
        # Validate all route bindings before considering trust or accounting.
        for i, (method, origin, peer) in enumerate(ROSTER):
            slot = slots[i]
            keys(slot, ("route", "tls", "traffic"), "N01")
            require(same(slot["route"], {
                **PHASE, "index": i, "method": method, "origin": origin,
                "resolver": CONTEXT["resolver"], "answers": [peer], "peer": peer,
                "port": 443, "connected_peer": peer, "one_connection": True,
                "dns_queries": 1, "other_traffic_denied": True}), "N01")
        result["matched_gates"].append("N01")
        for slot, (_, origin, peer) in zip(slots, ROSTER):
            expected = expected_tls(origin, peer)
            tls = slot["tls"]
            keys(tls, expected, "N02")
            require(1 <= count(tls["handshake_ms"], 7500, "N02"), "N02")
            require(tls["version"] in ("TLS1.2", "TLS1.3"), "N02")
            expected.update(handshake_ms=tls["handshake_ms"], version=tls["version"])
            require(same(tls, expected), "N02")
        result["matched_gates"].append("N02")
        require(same(packet["account"], ACCOUNT) and same(packet["artifact"], ARTIFACT), "N03")
        running = dict.fromkeys(DIRECTIONS, 0)
        phase(packet["before"], "before", running)
        for i, slot in enumerate(slots):
            traffic = slot["traffic"]
            keys(traffic, ("observer", "route", "phase", "index", *DIRECTIONS), "N03")
            require(same({key: traffic[key] for key in ("observer", "route", "phase", "index")},
                         {"observer": CONTEXT["observer"], "route": CONTEXT["route"],
                          "phase": "during", "index": i}), "N03")
            for direction in DIRECTIONS:
                row = traffic[direction]
                keys(row, ("start", "end", "buckets", "cutoff_sample", "latent_upper",
                           "cutoff_latched", "pending_end"), "N03")
                start = count(row["start"], TOTALS[direction], "N03")
                end = count(row["end"], TOTALS[direction], "N03")
                require(start == running[direction] and end >= start, "N03")
                buckets = row["buckets"]
                keys(buckets, CATEGORIES, "N03")
                values = [count(buckets[k], CAPS[direction], "N03") for k in CATEGORIES]
                delta = end - start
                require(delta == sum(values), "N03")
                require(all(buckets[k] > 0 for k in ("dns", "tls_handshake",
                                                     "tls_application", "tcp_control")), "N03")
                sample = count(row["cutoff_sample"], CAPS[direction] - RESERVE, "N03")
                latent = count(row["latent_upper"], RESERVE, "N03")
                require(sample <= delta <= sample + latent, "N03")
                require(sample + latent <= CAPS[direction] and
                        start + sample <= TOTALS[direction] - RESERVE and
                        start + sample + latent <= TOTALS[direction], "N03")
                require(row["cutoff_latched"] is True and
                        type(row["pending_end"]) is int and row["pending_end"] == 0, "N03")
                running[direction] = end
        # All close/teardown packet bytes belong to the slot; zero later traffic.
        phase(packet["after"], "after", running)
        result["matched_gates"].append("N03")
        result.update(synthetic_match=True, reason="MODEL_MATCH_ACTUAL_HOLD")
    except Reject as err:
        result["reason"] = err.args[0]
    except (ValueError, TypeError, RecursionError, UnicodeError, OverflowError):
        result["reason"] = "PACKET"
    return result
