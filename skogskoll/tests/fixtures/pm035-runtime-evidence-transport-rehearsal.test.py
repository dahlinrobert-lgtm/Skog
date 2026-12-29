"""Only fabricated packets, plaintext chunks, timings and EOF observations."""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import socket
import ssl
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
T = runpy.run_path(str(HERE / "pm035-runtime-evidence-transport-rehearsal.py"))
D = runpy.run_path(str(HERE / "pm035-runtime-evidence-discovery.test.py"))
SOURCE = (HERE / "pm035-runtime-evidence-discovery.py").read_bytes()


def enc(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


def wire(ctype, length, body=b"", extra=b"", status=b"HTTP/1.1 200 OK"):
    return status + b"\r\nContent-Type: " + ctype + b"\r\nContent-Length: " + str(length).encode() + b"\r\n" + extra + b"\r\n" + body


def chunks(raw, start, step=4096):
    return [(start, raw[i:i+step]) for i in range(0, len(raw), step)]


def fixture():
    ledger, obs = D["sample"]()
    requests = [o["request"] for o in obs]
    packet = enc({"schema": T["SYNTHETIC_SCHEMA"], "ledger_sha256": pin(ledger),
                  "slots": requests, "decision": "HOLD", "execution_authorized": False})
    rows = []
    for i, o in enumerate(obs):
        start = i * 1000
        raw = wire(o["headers"][0][1].encode(), o["headers"][1][1], o["body"])
        rows.append({"request": copy.deepcopy(o["request"]), "start_ms": start,
                     "eof_ms": start + 500, "chunks": chunks(raw, start + 100)})
    return ledger, packet, rows


class Tests(unittest.TestCase):
    def setUp(self):
        self.ledger, self.packet, self.rows = fixture()

    def run_rehearsal(self, **overrides):
        args = dict(source=SOURCE, ledger=self.ledger, ledger_pin=pin(self.ledger),
                    packet=self.packet, packet_size=len(self.packet), packet_pin=pin(self.packet),
                    rows=self.rows)
        args.update(overrides)
        return T["rehearse"](**args)

    def raw(self, i, data, step=4096):
        self.rows[i]["chunks"] = chunks(data, self.rows[i]["start_ms"] + 100, step)

    def test_control_offline_and_public_summary(self):
        with patch.object(socket, "socket", side_effect=AssertionError("network")), \
             patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS")), \
             patch.object(ssl, "create_default_context", side_effect=AssertionError("TLS")):
            out = self.run_rehearsal()
        self.assertEqual(out["decision"], "HOLD")
        self.assertEqual(out["synthetic_slots"], 4)
        self.assertEqual(out["actual_provider_requests"], 0)
        self.assertTrue(out["synthetic_transcript_consistent"])
        self.assertEqual(out["verified_payloads"], 0)
        for key in ("real_transport_qualified", "execution_authorized", "runtime_qualified",
                    "acquisition_authorized", "source_authenticity_verified", "archive_sizes_verified"):
            self.assertIs(out[key], False)
        self.assertIsNone(out["actual_wire_bytes"])
        self.assertIsNone(out["actual_elapsed_ms"])
        safe = enc(out)
        for value in (b"https", b"sha256:", b"1234", b"referrer_counts", b"head_length_hints\""):
            self.assertNotIn(value, safe)

    def test_source_and_ledger_pins(self):
        for args in ({"source": SOURCE+b"\n"}, {"ledger_pin": "0"*64},
                     {"ledger": self.ledger+b" "}):
            with self.subTest(args=list(args)), self.assertRaises(ValueError):
                self.run_rehearsal(**args)

    def test_exact_packet_size_hash_and_json(self):
        for args in ({"packet_size": len(self.packet)+1}, {"packet_size": True},
                     {"packet_pin": pin(self.packet+b" ")}, {"packet": self.packet+b" "}):
            with self.subTest(args=list(args)), self.assertRaises(ValueError):
                self.run_rehearsal(**args)
        for raw in (b'{"schema":"x","schema":"y"}', b'{"a":NaN}', b" "*T["MAX_PLAN"]+b"{}"):
            with self.assertRaises(ValueError):
                self.run_rehearsal(packet=raw, packet_size=len(raw), packet_pin=pin(raw))

    def test_packet_scope_and_roster(self):
        for update in ({"schema": "actual-private-plan"}, {"execution_authorized": True},
                       {"ledger_sha256": "0"*64}, {"decision": "PASS"}, {"extra": 0}):
            obj = json.loads(self.packet)
            obj.update(update)
            raw = enc(obj)
            with self.subTest(update=update), self.assertRaises(ValueError):
                self.run_rehearsal(packet=raw, packet_size=len(raw), packet_pin=pin(raw))
        for edit in (lambda x: x.reverse(), lambda x: x.pop(), lambda x: x[0].update(method="HEAD"),
                     lambda x: x[0].update(url="https://elsewhere.invalid/")):
            obj = json.loads(self.packet)
            edit(obj["slots"])
            raw = enc(obj)
            with self.assertRaises(ValueError):
                self.run_rehearsal(packet=raw, packet_size=len(raw), packet_pin=pin(raw))

    def test_partial_duplicate_reorder_and_alternate_route(self):
        orig = copy.deepcopy(self.rows)
        for rows in (orig[:-1], [orig[0]]*4, list(reversed(orig)), orig+[orig[0]]):
            with self.assertRaises(ValueError):
                self.run_rehearsal(rows=rows)
        for field, value in (("method", "GET"), ("url", "https://elsewhere.invalid/"), ("id", "other")):
            self.rows = copy.deepcopy(orig)
            self.rows[2]["request"][field] = value
            with self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_split_delimiter_and_fragmented_body(self):
        # Split the status/header delimiter and body at every single byte.
        for i in (0, 1, 2, 3):
            raw = b"".join(chunk for _, chunk in self.rows[i]["chunks"])
            self.raw(i, raw, 1)
        self.assertEqual(self.run_rehearsal()["synthetic_slots"], 4)

    def test_status_and_interim_rejected(self):
        original = b"".join(x[1] for x in self.rows[0]["chunks"])
        for line in (b"HTTP/1.1 301 Moved", b"HTTP/1.1 401 Unauthorized",
                     b"HTTP/1.1 404 Missing", b"HTTP/1.1 206 Partial",
                     b"HTTP/1.1 429 Rate", b"HTTP/1.0 200 OK", b"HTTP/2 200 OK",
                     b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 200 OK"):
            self.raw(0, original.replace(b"HTTP/1.1 200 OK", line, 1))
            with self.subTest(line=line), self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_reject_ambiguous_alternate_headers(self):
        raw = b"".join(x[1] for x in self.rows[0]["chunks"])
        for line in (b"Transfer-Encoding: chunked", b"Content-Encoding: gzip",
                     b"CONTENT-LENGTH: 1", b"Link: next", b"Location: alternate",
                     b"Content-Range: bytes 0-5/10", b"WWW-Authenticate: token",
                     b"Proxy-Authenticate: token", b"Set-Cookie: x=y", b"Upgrade: h2c",
                     b"Trailer: x", b"Refresh: x", b"Connection: keep-alive",
                     b" Content-Type: x", b"X: a\t", b"Header : x", b"X:\x00y"):
            self.raw(0, raw.replace(b"\r\n\r\n", b"\r\n"+line+b"\r\n\r\n", 1))
            with self.subTest(line=line), self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_truncated_extra_and_head_body_denied(self):
        raw = b"".join(x[1] for x in self.rows[0]["chunks"])
        head = b"".join(x[1] for x in self.rows[2]["chunks"])
        for candidate in (raw[:-1], raw+b"x", raw+raw, raw.split(b"\r\n\r\n")[0]):
            self.raw(0, candidate)
            with self.assertRaises(ValueError):
                self.run_rehearsal()
        self.raw(0, raw)
        self.raw(2, head+b"x")
        with self.assertRaises(ValueError):
            self.run_rehearsal()
        self.raw(2, head)
        self.rows[2]["chunks"].append((2200, b"x"))
        with self.assertRaises(ValueError):
            self.run_rehearsal()

    def test_declared_lengths_and_media(self):
        for i, media, n in ((0,b"text/html",10), (0,D["INDEX"].encode(),T["MAX_BODY"]+1),
                            (2,b"text/html",1), (2,b"application/gzip",0),
                            (2,b"application/gzip","010"), (2,b"application/gzip",67108865)):
            _, _, self.rows = fixture()
            self.raw(i, wire(media, n))
            with self.subTest(i=i,length=n), self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_semantic_referrer_failure_precedes_later_slot(self):
        body = b'{"schemaVersion":2,"mediaType":"wrong","manifests":[]}'
        self.raw(0, wire(D["INDEX"].encode(),len(body),body))
        self.rows[1] = None
        with self.assertRaisesRegex(ValueError, "referrer index"):
            self.run_rehearsal()

    def test_exact_max_and_combined_plaintext(self):
        body = D["index"]([])
        body += b" "*(T["MAX_BODY"]-len(body))
        for i in range(4):
            is_get = i < 2
            data = body if is_get else b""
            media = D["INDEX"].encode() if is_get else b"application/gzip"
            n = len(data) if is_get else 67108864
            plain = wire(media,n,data)
            remaining = T["MAX_HEADER"]-(len(plain)-len(data))
            extra = b""
            for j in range(4):
                # Each padding header stays under the strict per-value limit.
                take = remaining // (4-j)
                prefix = ("X-Pad-"+str(j)+": ").encode()
                self.assertGreaterEqual(take,len(prefix)+2)
                extra += prefix+b"a"*(take-len(prefix)-2)+b"\r\n"
                remaining -= take
            full = wire(media,n,data,extra)
            self.assertEqual(len(full)-len(data),T["MAX_HEADER"])
            self.raw(i, full)
        self.assertEqual(sum(len(x[1]) for row in self.rows for x in row["chunks"]),T["MAX_PLAINTEXT"])
        self.assertTrue(self.run_rehearsal()["plaintext_limit_rehearsed"])
        # One more byte in the header is rejected, even at otherwise valid body size.
        first = b"".join(x[1] for x in self.rows[0]["chunks"])
        self.raw(0,first.replace(b"X-Pad-0: ",b"X-Pad-0: a",1))
        with self.assertRaises(ValueError):
            self.run_rehearsal()

    def test_aggregate_counter_bound_and_chunk_limits(self):
        mod = T["load_discovery"](SOURCE)
        with self.assertRaisesRegex(ValueError,"aggregate plaintext"):
            T["receive"](mod,self.rows[0]["request"],self.rows[0],0,T["MAX_PLAINTEXT"]-1)
        for events in ([(0,b"")], [(0,b"x"*(T["MAX_CHUNK"]+1))],
                       [(0,b"x")]*(T["MAX_CHUNKS"]+1), [[0,b"x"]], [(0,"x")]):
            _, _, self.rows = fixture()
            self.rows[0]["chunks"] = events
            with self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_time_bounds_and_order(self):
        for i, changes in ((0,{"eof_ms":7501}),(0,{"eof_ms":-1}),
                           (1,{"start_ms":499}),(3,{"eof_ms":30001}),
                           (0,{"start_ms":False}),(0,{"eof_ms":500.0}),
                           (0,{"chunks":[(501,b"x")]}),
                           (0,{"chunks":[(200,b"x"),(199,b"x")]})):
            _, _, self.rows = fixture()
            self.rows[i].update(changes)
            with self.subTest(i=i,fields=list(changes)), self.assertRaises(ValueError):
                self.run_rehearsal()

    def test_exact_timing_ceiling(self):
        for i,row in enumerate(self.rows):
            row["start_ms"]=i*T["SLOT_MS"]
            row["eof_ms"]=(i+1)*T["SLOT_MS"]
            row["chunks"]=[(row["eof_ms"],x[1]) for x in row["chunks"]]
        self.assertEqual(self.rows[-1]["eof_ms"],T["TOTAL_MS"])
        self.assertTrue(self.run_rehearsal()["synthetic_transcript_consistent"])

    def test_invalid_supplied_eof_never_claims_actual(self):
        self.rows[0].pop("eof_ms")
        with self.assertRaises(ValueError):
            self.run_rehearsal()
        self.rows[0]["eof_ms"]=None
        with self.assertRaises(ValueError):
            self.run_rehearsal()


if __name__ == "__main__":
    unittest.main(verbosity=2)
