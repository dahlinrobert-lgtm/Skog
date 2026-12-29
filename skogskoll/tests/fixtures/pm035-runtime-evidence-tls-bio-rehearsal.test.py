"""Actual in-memory TLS with disposable local test certificates; zero sockets."""
import copy
import hashlib
from pathlib import Path
import runpy
import shutil
import socket
import ssl
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).parent
T = runpy.run_path(str(HERE / "pm035-runtime-evidence-tls-bio-rehearsal.py"))
A = runpy.run_path(str(HERE / "pm035-runtime-evidence-transport-rehearsal.test.py"))
PARSER = (HERE / "pm035-runtime-evidence-transport-rehearsal.py").read_bytes()
DISCOVERY = (HERE / "pm035-runtime-evidence-discovery.py").read_bytes()
# Test address only; neither resolved nor contacted, not an asserted provider IP.
ADDRESS = "8.8.8.8"


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


class Clock:
    def __init__(self):
        self.now = 1

    def __call__(self):
        return self.now


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="pm035-synthetic-tls-")
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(cls.temp.name)
        openssl = shutil.which("openssl")
        if openssl is None:
            raise RuntimeError("local OpenSSL executable required for disposable certificates")
        config = root / "req.cnf"
        config.write_text("[req]\ndistinguished_name=dn\n[dn]\n", encoding="ascii")
        cls.certs = {}
        for label, san in (("matching", "DNS:mcr.microsoft.com,DNS:registry.npmjs.org"),
                           ("wrong", "DNS:wrong.invalid")):
            key, cert = root / (label + ".key"), root / (label + ".pem")
            subprocess.run([openssl, "req", "-config", str(config), "-x509", "-newkey", "rsa:2048",
                            "-nodes", "-days", "1", "-subj", "/CN=PM035 synthetic test only",
                            "-addext", "subjectAltName="+san,
                            "-addext", "basicConstraints=critical,CA:TRUE",
                            "-keyout", str(key), "-out", str(cert)],
                           cwd=root, env={"OPENSSL_CONF": str(config)}, check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            cls.certs[label] = (cert, key, cert.read_text(encoding="ascii"))

    def setUp(self):
        self.ledger, self.packet, self.rows = A["fixture"]()
        self.clock = Clock()

    def session(self, trust="matching", **updates):
        params = dict(parser_source=PARSER, discovery_source=DISCOVERY,
                      ledger=self.ledger, ledger_pin=pin(self.ledger), packet=self.packet,
                      packet_size=len(self.packet), packet_pin=pin(self.packet),
                      ca_pem=self.certs[trust][2], clock=self.clock)
        params.update(updates)
        return T["SyntheticSession"](**params)

    def wire(self, i):
        return b"".join(chunk for _, chunk in self.rows[i]["chunks"])

    def peer(self, session, response, label="matching", version=ssl.TLSVersion.TLSv1_3,
             alpn="http/1.1", close=True, before_close=None, step=4096):
        """One synthetic peer in the same process, no underlying network."""
        cert, key, _ = self.certs[label]
        server_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_ctx.minimum_version = server_ctx.maximum_version = version
        server_ctx.load_cert_chain(str(cert), str(key))
        server_ctx.set_alpn_protocols([alpn])
        incoming, outgoing = ssl.MemoryBIO(), ssl.MemoryBIO()
        server = server_ctx.wrap_bio(incoming, outgoing, server_side=True)
        session.start([ADDRESS], ADDRESS)
        expected_host, expected = T["request_bytes"](session.roster[len(session.observations)])
        got = bytearray()
        handshake = False
        sent = 0
        closed = False
        for _ in range(1500):
            session.advance()
            while True:
                buf = session.drain()
                if not buf:
                    break
                incoming.write(buf)
            if session.phase == "CLOSED":
                self.assertEqual(bytes(got), expected)
                self.assertEqual(server.version(), version.name.replace("TLSv1_", "TLSv1."))
                session.finish_slot()
                return
            try:
                if not handshake:
                    server.do_handshake()
                    handshake = True
                if len(got) < len(expected):
                    got.extend(server.read(1024))
                if len(got) >= len(expected):
                    self.assertEqual(bytes(got), expected)
                    if sent < len(response):
                        part = response[sent:sent+4096]
                        sent += server.write(part)
                    if sent == len(response) and close and not closed:
                        if before_close is not None:
                            before_close(session)
                        server.unwrap()
                        closed = True
            except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                pass
            while outgoing.pending:
                session.feed(outgoing.read(min(step, outgoing.pending)))
            if sent == len(response) and not close and session.collector.valid:
                session.peer_eof()
        self.fail("synthetic loop exhausted")

    def test_exact_request_serialization(self):
        s = self.session()
        for idx, record in enumerate(s.roster):
            host, raw = T["request_bytes"](record)
            self.assertTrue(raw.endswith(b"\r\n\r\n"))
            self.assertEqual(raw.count(b"\r\n\r\n"), 1)
            self.assertIn(b"Host: "+host.encode()+b"\r\n", raw)
            self.assertTrue(raw.startswith((b"GET " if idx < 2 else b"HEAD ")))
            for denied in (b"Authorization:", b"Cookie:", b"Proxy-", b"Range:", b"?", b"#"):
                self.assertNotIn(denied, raw)
            self.assertLessEqual(len(raw), T["MAX_REQUEST"])

    def test_route_mutations(self):
        roster = self.session().roster
        for edit in ({"url":"https://elsewhere.invalid/"}, {"method":"POST"},
                     {"id":"unknown"}, {"url":roster[0]["url"]+"?x=1"},
                     {"url":roster[0]["url"].replace("mcr.microsoft.com","mcr.microsoft.com:443")},
                     {"url":roster[0]["url"].replace("mcr.microsoft.com","mcr.microsoft.com@other.invalid")},
                     {"url":roster[0]["url"]+"\r\nX: y"}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                T["request_bytes"]({**roster[0], **edit})

    def test_supplied_address_policy(self):
        self.assertEqual(T["select_ipv4"]([ADDRESS],ADDRESS),ADDRESS)
        for a in ("127.0.0.1","10.0.0.1","169.254.1.1","0.0.0.0","224.0.0.1",
                  "100.64.0.1","192.0.0.9","192.0.2.1","255.255.255.255",
                  "::ffff:8.8.8.8","008.8.8.8","8.8.8.8 ","8.8.8.8:443"):
            with self.subTest(addr=a), self.assertRaises(ValueError):
                T["select_ipv4"]([a],a)
        for answers, selected in (([],ADDRESS),([ADDRESS,ADDRESS],ADDRESS),
                                  ([ADDRESS],"1.1.1.1"),([ADDRESS,"1.1.1.1"],ADDRESS)):
            with self.assertRaises(ValueError):
                T["select_ipv4"](answers,selected)

    def test_four_real_in_memory_tls_slots_no_sockets(self):
        s = self.session()
        with patch.object(socket, "socket", side_effect=AssertionError("network")), \
             patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS")), \
             patch.object(ssl, "create_default_context", side_effect=AssertionError("ambient trust")):
            for i in range(4):
                self.peer(s, self.wire(i), version=ssl.TLSVersion.TLSv1_2 if i==0 else ssl.TLSVersion.TLSv1_3,
                          step=127)
        self.assertEqual(s.plain_total, sum(len(self.wire(i)) for i in range(4)))
        self.assertGreater(s.rx_total, s.plain_total)
        self.assertGreater(s.tx_total, 0)
        self.assertLessEqual(s.rx_total,T["MAX_TLS_RX_TOTAL"])
        self.assertLessEqual(s.tx_total,T["MAX_TLS_TX_TOTAL"])
        out=s.result()
        self.assertEqual(out["synthetic_tls_slots"],4)
        self.assertEqual(out["actual_provider_requests"],0)
        self.assertTrue(out["synthetic_tls_consistent"])
        for flag in ("real_transport_qualified","execution_authorized","runtime_qualified",
                     "acquisition_authorized","source_authenticity_verified"):
            self.assertIs(out[flag],False)
        self.assertIsNone(out["actual_wire_bytes"])
        self.assertIsNone(out["actual_elapsed_ms"])
        self.assertEqual(out["decision"],"HOLD")
        self.assertNotIn("https",str(out))
        with self.assertRaises(ValueError):
            s.result()

    def test_source_and_packet_pins(self):
        for updates in ({"parser_source":PARSER+b" "},{"discovery_source":DISCOVERY+b" "},
                        {"packet_pin":"0"*64},{"ledger_pin":"0"*64}):
            with self.assertRaises(ValueError):
                self.session(**updates)

    def test_bad_host_and_untrusted_certificate(self):
        for trust, server in (("wrong","wrong"),("matching","wrong"),("wrong","matching")):
            s=self.session(trust)
            with self.subTest(trust=trust,server=server), self.assertRaises(ValueError):
                self.peer(s,self.wire(0),label=server)
            self.assertEqual(s.phase,"HOLD")
            self.assertEqual(s.sent,0)
            with self.assertRaises(ValueError):
                s.start([ADDRESS],ADDRESS)

    def test_alpn_and_tls_policy(self):
        s=self.session()
        with self.assertRaises(ValueError):
            self.peer(s,self.wire(0),alpn="h2")
        self.assertEqual(s.sent,0)
        for edit in (lambda ctx:setattr(ctx,"check_hostname",False),
                     lambda ctx:setattr(ctx,"hostname_checks_common_name",True),
                     lambda ctx:setattr(ctx,"minimum_version",ssl.TLSVersion.TLSv1_3)):
            s=self.session()
            edit(s.context)
            with self.assertRaises(ValueError):
                s.start([ADDRESS],ADDRESS)

    def test_tls_alert_invalid_ciphertext_and_raw_eof(self):
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        s.advance()
        s.feed(b"not TLS ciphertext")
        with self.assertRaises(ValueError):
            s.advance()
        s=self.session()
        with self.assertRaises(ValueError):
            self.peer(s,self.wire(0),close=False)
        self.assertTrue(s.failed)

    def test_semantic_and_header_denials_before_later_slot(self):
        orig=self.wire(0)
        for resp in (orig.replace(b"HTTP/1.1 200 OK",b"HTTP/1.1 301 Moved",1),
                     orig.replace(b"\r\n\r\n",b"\r\nTransfer-Encoding: chunked\r\n\r\n",1),
                     A["wire"](A["D"]["INDEX"].encode(),2,b"{}"),
                     orig[:-1],orig+b"x"):
            s=self.session()
            with self.assertRaises(ValueError):
                self.peer(s,resp)
            self.assertEqual(len(s.observations),0)
            self.assertTrue(s.failed)
            with self.assertRaises(ValueError):
                s.start([ADDRESS],ADDRESS)

    def test_head_extra_body_denied(self):
        s=self.session()
        for i in range(2):
            self.peer(s,self.wire(i))
        with self.assertRaises(ValueError):
            self.peer(s,self.wire(2)+b"x")
        self.assertEqual(len(s.observations),2)
        self.assertTrue(s.failed)

    def test_rx_ceiling_before_write_and_aggregate(self):
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        for _ in range(T["MAX_TLS_RX_GET"]//T["MAX_TLS_CHUNK"]):
            s.feed(b"x"*T["MAX_TLS_CHUNK"])
        self.assertEqual(s.incoming.pending,T["MAX_TLS_RX_GET"])
        with self.assertRaises(ValueError):
            s.feed(b"x")
        self.assertEqual(s.rx,T["MAX_TLS_RX_GET"])
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        s.rx_total=T["MAX_TLS_RX_TOTAL"]-1  # synthetic counter boundary only
        with self.assertRaises(ValueError):
            s.feed(b"xx")
        self.assertEqual(s.incoming.pending,0)

    def test_head_ciphertext_ceiling(self):
        s=self.session()
        for i in range(2):
            self.peer(s,self.wire(i))
        s.start([ADDRESS],ADDRESS)
        for _ in range(T["MAX_TLS_RX_HEAD"]//T["MAX_TLS_CHUNK"]):
            s.feed(b"x"*T["MAX_TLS_CHUNK"])
        self.assertEqual(s.incoming.pending,T["MAX_TLS_RX_HEAD"])
        with self.assertRaises(ValueError):
            s.feed(b"x")
        self.assertEqual(s.rx,T["MAX_TLS_RX_HEAD"])

    def test_exact_max_plaintext_over_local_tls(self):
        s=self.session()
        body=A["D"]["index"]([])
        body+=b" "*(s.parser.MAX_BODY-len(body))
        for i in range(4):
            is_get=i<2
            data=body if is_get else b""
            media=A["D"]["INDEX"].encode() if is_get else b"application/gzip"
            n=len(data) if is_get else 67108864
            plain=A["wire"](media,n,data)
            remaining=s.parser.MAX_HEADER-(len(plain)-len(data))
            extra=b""
            for j in range(4):
                take=remaining//(4-j)
                prefix=("X-Pad-"+str(j)+": ").encode()
                extra+=prefix+b"a"*(take-len(prefix)-2)+b"\r\n"
                remaining-=take
            full=A["wire"](media,n,data,extra)
            self.assertEqual(len(full)-len(data),s.parser.MAX_HEADER)
            self.peer(s,full)
        self.assertEqual(s.plain_total,s.parser.MAX_PLAINTEXT)
        self.assertGreater(s.rx_total,s.plain_total)
        self.assertTrue(s.result()["synthetic_tls_consistent"])

    def test_tx_ceiling_before_drain(self):
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        # Synthetic BIO pending-byte boundary; not a claim of actual wire size.
        s.outgoing.write(b"x"*T["MAX_TLS_TX_SLOT"])
        drained=0
        while s.outgoing.pending:
            drained+=len(s.drain())
        self.assertEqual(drained,T["MAX_TLS_TX_SLOT"])
        s.outgoing.write(b"x")
        with self.assertRaises(ValueError):
            s.drain()
        self.assertEqual(s.outgoing.pending,1)
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        s.tx_total=T["MAX_TLS_TX_TOTAL"]-1
        s.outgoing.write(b"xx")
        with self.assertRaises(ValueError):
            s.drain()
        self.assertEqual(s.outgoing.pending,2)

    def test_chunks_and_operation_budget(self):
        for raw in (b"",b"x"*(T["MAX_TLS_CHUNK"]+1),"x"):
            s=self.session()
            s.start([ADDRESS],ADDRESS)
            with self.assertRaises(ValueError):
                s.feed(raw)
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        s.ops=T["MAX_SLOT_OPS"]
        with self.assertRaises(ValueError):
            s.advance()

    def test_cooperative_deadline_and_monotonicity(self):
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        self.clock.now+=T["SLOT_NS"]+1
        with self.assertRaises(ValueError):
            s.advance()
        self.clock=Clock()
        s=self.session()
        self.clock.now+=T["TOTAL_NS"]+1
        with self.assertRaises(ValueError):
            s.start([ADDRESS],ADDRESS)
        self.clock=Clock()
        s=self.session()
        self.clock.now=0
        with self.assertRaises(ValueError):
            s.start([ADDRESS],ADDRESS)

    def test_partial_and_premature_completion(self):
        s=self.session()
        with self.assertRaises(ValueError):
            s.result()
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        with self.assertRaises(ValueError):
            s.finish_slot()
        s=self.session()
        s.start([ADDRESS],ADDRESS)
        with self.assertRaises(ValueError):
            s.start([ADDRESS],ADDRESS)

    def test_actual_monotonic_clock_local_only(self):
        s=self.session(clock=T["time"].monotonic_ns)
        self.peer(s,self.wire(0))
        self.assertGreaterEqual(s.last,s.started)
        self.assertLessEqual(s.last-s.started,T["TOTAL_NS"])
        self.assertEqual(len(s.observations),1)
        # No claim of external deadline or host resource enforcement.
        self.assertFalse(s.failed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
