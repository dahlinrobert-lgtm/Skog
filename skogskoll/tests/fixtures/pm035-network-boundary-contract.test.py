"""Pure fabricated-packet tests, no network/host operations."""
import runpy
import unittest
from pathlib import Path

M = runpy.run_path(str(Path(__file__).with_name("pm035-network-boundary-contract.py")))
C = M["CONTEXT"]


def packet():
    from copy import deepcopy
    p = {k: deepcopy(M[v]) for k, v in (
        ("context", "CONTEXT"), ("actual", "ACTUAL"), ("authority", "AUTHORITY"),
        ("route", "ROUTE"), ("account", "ACCOUNT"), ("artifact", "ARTIFACT"))}
    running = {d: 0 for d in M["DIRECTIONS"]}
    p["before"] = {**M["PHASE"], "phase": "before", "counters": running.copy(),
                   "pending_packets": 0}
    p["slots"] = []
    for i, (method, origin, peer) in enumerate(M["ROSTER"]):
        route = {**M["PHASE"], "index": i, "method": method, "origin": origin,
                 "resolver": C["resolver"], "answers": [peer], "peer": peer,
                 "port": 443, "connected_peer": peer, "one_connection": True,
                 "dns_queries": 1, "other_traffic_denied": True}
        traffic = {"observer": C["observer"], "route": C["route"], "phase": "during", "index": i}
        for d in M["DIRECTIONS"]:
            buckets = dict(zip(M["CATEGORIES"], (80, 500, 1400, 100, 0)))
            total = sum(buckets.values())
            traffic[d] = {"start": running[d], "end": running[d]+total,
                          "buckets": buckets, "cutoff_sample": total-20,
                          "latent_upper": 32, "cutoff_latched": True, "pending_end": 0}
            running[d] += total
        p["slots"].append({"route": route, "traffic": traffic,
                           "tls": M["expected_tls"](origin, peer)})
    p["after"] = {**M["PHASE"], "phase": "after", "counters": running.copy(),
                  "pending_packets": 0}
    return p


def resize_final(p, d, delta, sample, latent):
    r = p["slots"][-1]["traffic"][d]
    r["buckets"]["tls_application"] = delta - sum(v for k, v in r["buckets"].items()
                                                   if k != "tls_application")
    r.update(end=r["start"]+delta, cutoff_sample=sample, latent_upper=latent)
    p["after"]["counters"][d] = r["end"]


class Model(unittest.TestCase):
    def examine(self, raw, reason):
        r = M["evaluate"](raw)
        self.assertEqual(r["status"], "HOLD")
        self.assertEqual(r["reason"], reason)
        self.assertEqual(r["synthetic_match"], reason == "MODEL_MATCH_ACTUAL_HOLD")
        self.assertFalse(any(r["authority"].values()))
        self.assertTrue(all(v is None for v in r["actual"].values()))
        self.assertIsNone(r["actual_wire_bytes"])
        self.assertEqual(r["actual_network_tests"], "NOT_RUN")
        self.assertEqual(r["actual_host_tests"], "NOT_RUN")
        self.assertEqual(r["actual_provider_requests"], 0)
        self.assertEqual(r["matched_gates"], {"N01": [], "N02": ["N01"],
            "N03": ["N01", "N02"], "MODEL_MATCH_ACTUAL_HOLD": ["N01", "N02", "N03"]
            }.get(reason, []))

    def check(self, p, reason):
        self.examine(M["canonical"](p), reason)

    def test_match(self):
        self.check(packet(), "MODEL_MATCH_ACTUAL_HOLD")

    def test_inclusive_slot_bound(self):
        p = packet()
        for d in M["DIRECTIONS"]:
            cap = M["CAPS"][d]
            resize_final(p, d, cap, cap-M["RESERVE"], M["RESERVE"])
        self.check(p, "MODEL_MATCH_ACTUAL_HOLD")

    def test_packet(self):
        for raw in (b"", b" "*32769, b'{"a":1,"a":2}', b'{"x":NaN}',
                    b"\xff", b"[]", b"{}", M["canonical"](packet())+b" ", "x"):
            self.examine(raw, "PACKET")

    def test_authority(self):
        for k in M["AUTHORITY"]:
            p = packet(); p["authority"][k] = True; self.check(p,"AUTHORITY")
        for k in M["ACTUAL"]:
            p = packet(); p["actual"][k] = "MOCK"; self.check(p,"AUTHORITY")

    def test_context(self):
        for k in C:
            p = packet(); p["context"][k] = "WRONG"; self.check(p,"N01")

    def test_route(self):
        for k in M["ROUTE"]:
            p = packet(); p["route"][k] = not p["route"][k]; self.check(p,"N01")

    def test_roster(self):
        p = packet(); p["slots"].reverse(); self.check(p,"N01")
        p = packet(); p["slots"].append(p["slots"][0]); self.check(p,"N01")

    def test_dns_peer(self):
        for k,v in (("answers",["MOCK-PEER-A","MOCK-PEER-B"]),("connected_peer","MOCK-PEER-B"),
                    ("port",80),("dns_queries",True),("one_connection",False),
                    ("other_traffic_denied",False),("external_control","WRONG")):
            p=packet(); p["slots"][0]["route"][k]=v; self.check(p,"N01")

    def test_trust(self):
        for k,v in (("baseline","OTHER"),("synthetic_only",False),("chain_valid",False),
                    ("hostname_valid",False),("time_valid",False),("no_override",False),
                    ("no_ambient_config",False),("hostname","WRONG"),("peer","WRONG"),
                    ("handshake_ms",7501),("handshake_ms",True),("version","TLS1.1"),
                    ("alpn","h2")):
            p=packet(); p["slots"][0]["tls"][k]=v; self.check(p,"N02")

    def test_measurement_boundary(self):
        for k in M["ACCOUNT"]:
            p=packet(); p["account"][k]="WRONG"; self.check(p,"N03")
        for k in M["ARTIFACT"]:
            p=packet(); p["artifact"][k]="WRONG"; self.check(p,"N03")

    def test_phases(self):
        for phase in ("before","after"):
            for k in ("observer","route","phase","pending_packets"):
                p=packet(); p[phase][k]="WRONG"; self.check(p,"N03")
        p=packet(); p["slots"][0]["traffic"]["index"]=1; self.check(p,"N03")

    def test_counter_continuity(self):
        for d in M["DIRECTIONS"]:
            p=packet(); p["slots"][1]["traffic"][d]["start"]=0; self.check(p,"N03")
            p=packet(); p["slots"][1]["traffic"][d]["end"]=0; self.check(p,"N03")
            p=packet(); p["after"]["counters"][d]+=1; self.check(p,"N03")

    def test_buckets(self):
        for d in M["DIRECTIONS"]:
            for k in M["CATEGORIES"]:
                p=packet(); del p["slots"][0]["traffic"][d]["buckets"][k]; self.check(p,"N03")
                p=packet(); p["slots"][0]["traffic"][d]["buckets"][k]=True; self.check(p,"N03")
            p=packet(); p["slots"][0]["traffic"][d]["buckets"]["dns"]+=1; self.check(p,"N03")

    def test_stop(self):
        for k,v in (("latent_upper",4097),("cutoff_latched",False),("pending_end",1),
                    ("cutoff_sample",0),("latent_upper",0)):
            p=packet(); p["slots"][0]["traffic"]["ingress"][k]=v; self.check(p,"N03")

    def test_slot_overflow(self):
        p=packet(); cap=M["CAPS"]["ingress"]
        resize_final(p,"ingress",cap+1,cap-M["RESERVE"],M["RESERVE"]); self.check(p,"N03")
        p=packet(); resize_final(p,"ingress",cap,cap-M["RESERVE"]+1,M["RESERVE"]-1)
        self.check(p,"N03")

    def test_inclusive_aggregate_bound(self):
        p=packet()
        for d in M["DIRECTIONS"]:
            delta=M["TOTALS"][d]//4
            start=0
            for slot in p["slots"]:
                r=slot["traffic"][d]
                r["start"]=start
                r["buckets"]["tls_application"]=delta-680
                r.update(end=start+delta,cutoff_sample=delta-M["RESERVE"],
                         latent_upper=M["RESERVE"])
                start+=delta
            p["after"]["counters"][d]=start
        self.check(p,"MODEL_MATCH_ACTUAL_HOLD")

    def test_aggregate_overflow(self):
        p=packet(); d="ingress"; cap=M["CAPS"][d]; start=0
        for slot in p["slots"]:
            r=slot["traffic"][d]
            r["start"]=start
            r["buckets"]["tls_application"]=cap-680
            r.update(end=start+cap,cutoff_sample=cap-M["RESERVE"],latent_upper=M["RESERVE"])
            start+=cap
        p["after"]["counters"][d]=start
        self.check(p,"N03")

    def test_first_gate(self):
        p=packet(); p["route"]["default_deny"]=False; p["account"]["shared"]=True
        self.check(p,"N01")
        p=packet(); p["slots"][0]["tls"]["chain_valid"]=False; p["account"]["shared"]=True
        self.check(p,"N02")


if __name__ == "__main__":
    unittest.main(verbosity=2)
