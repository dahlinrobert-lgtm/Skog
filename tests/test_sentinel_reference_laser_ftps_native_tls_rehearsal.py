"""Actual native TLS, strictly in memory, with ephemeral artificial PKI.

OpenSSL CLI creates only test certificates in a TemporaryDirectory. No socket,
DNS, provider, user trust store, real credentials or persisted private keys.
"""
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import sentinel_reference_laser_ftps_tls_peer as tls

NAME = "ftps-fixture.invalid"
MAX_ROUNDS = 64
MAX_WIRE = 65536


def _openssl():
    executable = shutil.which("openssl")
    if executable is None and os.name == "nt":
        candidate = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "usr" / "bin" / "openssl.exe"
        if candidate.is_file():
            executable = str(candidate)
    if executable is None:
        raise RuntimeError("local OpenSSL fixture generator required")
    return str(Path(executable).resolve())


class PKI:
    def __init__(self, path):
        self.path = Path(path)
        self.exe = _openssl()
        self.conf = self.path / "fixture.cnf"
        self.conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n", encoding="ascii")
        self.env = {k: v for k, v in os.environ.items()
                    if not k.upper().startswith(("OPENSSL_", "SSL_")) and k.upper() != "SSLKEYLOGFILE"}
        self.env["OPENSSL_CONF"] = str(self.conf)
        self.run("req", "-new", "-x509", "-newkey", "rsa:2048", "-nodes",
                 "-keyout", "ca.key", "-out", "ca.pem", "-days", "2",
                 "-subj", "/CN=Artificial FTPS test CA",
                 "-addext", "basicConstraints=critical,CA:TRUE",
                 "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        self.leaf("good", 1, NAME, "serverAuth")
        self.leaf("wrong", 2, "wrong.invalid", "serverAuth")
        self.leaf("cn_only", 3, None, "serverAuth")
        self.leaf("client_only", 4, NAME, "clientAuth")

    def run(self, *args):
        process = subprocess.run([self.exe, *args], cwd=self.path, env=self.env,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=15, check=False)
        if process.returncode:
            raise RuntimeError("fixture certificate generation failed")

    def leaf(self, label, serial, san, eku):
        ext = "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=" + eku + "\n"
        if san is not None:
            ext += "subjectAltName=DNS:" + san + "\n"
        (self.path / (label + ".ext")).write_text(ext, encoding="ascii")
        self.run("req", "-new", "-newkey", "rsa:2048", "-nodes",
                 "-keyout", label + ".key", "-out", label + ".csr", "-subj", "/CN=" + NAME)
        self.run("x509", "-req", "-in", label + ".csr", "-CA", "ca.pem",
                 "-CAkey", "ca.key", "-set_serial", str(serial), "-days", "2",
                 "-extfile", label + ".ext", "-out", label + ".pem")

    def client(self, trust=True):
        ctx = tls._client_context()
        if trust:
            ctx.load_verify_locations(cadata=(self.path / "ca.pem").read_text(encoding="ascii"))
        return ctx

    def server(self, label="good", version=None):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.maximum_version = ssl.TLSVersion.TLSv1_3
        if version is not None:
            ctx.minimum_version = ctx.maximum_version = version
        ctx.load_cert_chain(str(self.path / (label + ".pem")), str(self.path / (label + ".key")))
        return ctx


class Channel:
    """Bounded SSLObject/MemoryBIO pump: no transport other than bytes in RAM."""
    def __init__(self, client, server, session=None):
        self.c_in, self.c_out = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.s_in, self.s_out = ssl.MemoryBIO(), ssl.MemoryBIO()
        self.client = client.wrap_bio(self.c_in, self.c_out, server_hostname=NAME, session=session)
        self.server = server.wrap_bio(self.s_in, self.s_out, server_side=True)
        self.total = 0

    def move(self, source, destination):
        data = source.read()
        self.total += len(data)
        if self.total > MAX_WIRE:
            raise RuntimeError("fixture wire limit")
        if data:
            destination.write(data)
        return data

    def cycle(self, operation):
        done = [False, False]
        for _ in range(MAX_ROUNDS):
            for i, peer in enumerate((self.client, self.server)):
                if not done[i]:
                    try:
                        getattr(peer, operation)()
                        done[i] = True
                    except (ssl.SSLWantReadError, ssl.SSLWantWriteError):
                        pass
                self.move(self.c_out, self.s_in)
                self.move(self.s_out, self.c_in)
            if all(done):
                return
        raise RuntimeError("fixture TLS round limit")

    def handshake(self):
        self.cycle("do_handshake")
        return self

    def send(self, payload, reverse=False):
        writer, reader = (self.server, self.client) if reverse else (self.client, self.server)
        outgoing, incoming = (self.s_out, self.c_in) if reverse else (self.c_out, self.s_in)
        if writer.write(payload) != len(payload):
            raise RuntimeError("fixture short write")
        ciphertext = self.move(outgoing, incoming)
        return ciphertext, reader.read(len(payload))


class NativeTLSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="ftps-native-fixture-")
        cls.addClassCleanup(temp.cleanup)
        cls.pki = PKI(temp.name)

    def setUp(self):
        overrides = {k: "" for k in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE")}
        env = patch.dict(os.environ, overrides)
        env.start()
        self.addCleanup(env.stop)
        # Native memory BIO is deliberately not allowed to use network sockets.
        for target in ("socket.socket", "socket.create_connection", "socket.getaddrinfo"):
            guard = patch(target, side_effect=AssertionError("network forbidden"))
            guard.start()
            self.addCleanup(guard.stop)

    def channel(self, label="good", version=None, trust=True):
        return Channel(self.pki.client(trust), self.pki.server(label, version)).handshake()

    def test_native_client_policy(self):
        ctx = tls._client_context()
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(ctx.check_hostname)
        self.assertFalse(ctx.hostname_checks_common_name)
        self.assertEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertEqual(ctx.maximum_version, ssl.TLSVersion.TLSv1_3)
        self.assertIsNone(ctx.keylog_filename)
        # Some managed runtimes prepopulate a distrust record; do not bypass it.
        # The policy factory must not load the system trust store.
        with patch.object(ssl.SSLContext, "load_default_certs", side_effect=AssertionError("system trust")), \
             patch.object(ssl.SSLContext, "set_default_verify_paths", side_effect=AssertionError("system trust")):
            self.assertEqual(tls._client_context().cert_store_stats(), ctx.cert_store_stats())

    def test_fixture_only_root(self):
        baseline = set(tls._client_context().get_ca_certs(binary_form=True))
        added = set(self.pki.client().get_ca_certs(binary_form=True))
        fixture = ssl.PEM_cert_to_DER_cert((self.pki.path / "ca.pem").read_text(encoding="ascii"))
        self.assertNotIn(fixture, baseline)
        self.assertEqual(added, baseline | {fixture})

    def test_tls12(self):
        channel = self.channel(version=ssl.TLSVersion.TLSv1_2)
        self.assertEqual(channel.client.version(), "TLSv1.2")
        self.assertEqual(channel.server.version(), "TLSv1.2")
        self.assertTrue(channel.client.getpeercert())

    def test_tls13(self):
        channel = self.channel(version=ssl.TLSVersion.TLSv1_3)
        self.assertEqual(channel.client.version(), "TLSv1.3")
        self.assertEqual(channel.server.version(), "TLSv1.3")

    def test_wrong_san_even_matching_cn(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.channel("wrong")

    def test_cn_fallback_rejected(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.channel("cn_only")

    def test_untrusted_root(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.channel(trust=False)

    def test_wrong_certificate_purpose(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self.channel("client_only")

    def test_environment_overrides(self):
        for key in ("SSL_CERT_FILE", "SSL_CERT_DIR", "SSLKEYLOGFILE"):
            with self.subTest(key=key), patch.dict(os.environ, {key: "synthetic"}):
                with self.assertRaisesRegex(tls.Stop, "tls_environment"):
                    tls._client_context()

    def test_encrypted_control_and_data(self):
        for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            with self.subTest(version=version):
                control = self.channel(version=version)
                data = self.channel(version=version)
                for channel, plaintext, reverse in (
                        (control, b"MLSD\r\n", False),
                        (control, b"150 fixture\r\n", True),
                        (data, b"type=file;size=42; tile.tif\r\n", True)):
                    encrypted, decoded = channel.send(plaintext, reverse)
                    self.assertNotIn(plaintext, encrypted)
                    self.assertEqual(decoded, plaintext)

    def test_tls12_session_reuse(self):
        client = self.pki.client()
        server = self.pki.server(version=ssl.TLSVersion.TLSv1_2)
        control = Channel(client, server).handshake()
        self.assertFalse(control.client.session_reused)
        data = Channel(client, server, session=control.client.session).handshake()
        self.assertTrue(data.client.session_reused)
        self.assertTrue(data.server.session_reused)

    def test_session_not_portable_to_new_context(self):
        client = self.pki.client()
        server = self.pki.server(version=ssl.TLSVersion.TLSv1_2)
        control = Channel(client, server).handshake()
        with self.assertRaises(ValueError):
            Channel(self.pki.client(), server, session=control.client.session)

    def test_fresh_context_is_not_reuse(self):
        server = self.pki.server(version=ssl.TLSVersion.TLSv1_2)
        Channel(self.pki.client(), server).handshake()
        data = Channel(self.pki.client(), server).handshake()
        self.assertFalse(data.client.session_reused)

    def test_clean_close_notify(self):
        channel = self.channel()
        channel.cycle("unwrap")

    def test_truncated_without_close_notify(self):
        channel = self.channel()
        channel.c_in.write_eof()
        with self.assertRaises(ssl.SSLEOFError):
            channel.client.read(1)

    def test_modified_ciphertext_rejected(self):
        channel = self.channel(version=ssl.TLSVersion.TLSv1_2)
        channel.server.write(b"synthetic data")
        encrypted = bytearray(channel.s_out.read())
        encrypted[-1] ^= 1
        channel.c_in.write(encrypted)
        with self.assertRaises(ssl.SSLError):
            channel.client.read(32)

    def test_tls13_session_reuse(self):
        client = self.pki.client()
        server = self.pki.server(version=ssl.TLSVersion.TLSv1_3)
        control = Channel(client, server).handshake()
        # Read application data, which also processes post-handshake tickets.
        self.assertEqual(control.send(b"fixture", reverse=True)[1], b"fixture")
        self.assertTrue(control.client.session.has_ticket)
        data = Channel(client, server, session=control.client.session).handshake()
        self.assertTrue(data.client.session_reused)
        self.assertTrue(data.server.session_reused)

    def test_weakened_policy_rejected(self):
        ctx = self.pki.client()
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        with self.assertRaisesRegex(tls.Stop, "tls_context"):
            tls._validate_context(ctx)
