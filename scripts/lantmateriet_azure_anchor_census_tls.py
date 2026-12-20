"""Public synthetic TLS/HTTPS rehearsal over an unnamed AF_UNIX socketpair.

No external connect, DNS, production trust store, credentials or Azure.
Only ephemeral generated test certificates and the fixed ARM fixture scope.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time

from cryptography import x509
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from scripts.lantmateriet_azure_anchor_census_execution import (
    Disposition, _PUBLIC, _execute_verified, _CHUNK,
)
from scripts.lantmateriet_azure_anchor_census_plan import requests, Rejected, MAX_BODY
from scripts.lantmateriet_azure_anchor_census_wire import (
    WireReply, wire_disposition_bytes, _request_bytes, _response, _HOST,
    MAX_HEADER, MAX_REQUEST, _CASES,
)

_DOMAIN = b"skog/synthetic-arm-census-tls-socketpair/v1\x00"
_PROFILES = ("valid", "tls12", "wrong_host", "cn_only", "untrusted", "expired",
             "future", "missing_intermediate", "wrong_eku", "no_alpn")
_TLS_CASES = _CASES + ("handshake", "ragged")


@dataclass(frozen=True)
class TLSReply:
    wire: WireReply
    profile: str = "valid"


@dataclass(frozen=True)
class _Prepared:
    reply: TLSReply
    root_pem: str
    cert_path: str
    key_path: str


def tls_disposition_bytes(scope, revision, per_request_ms, total_ms):
    return _DOMAIN + wire_disposition_bytes(scope, revision, per_request_ms, total_ms)


def _verify_tls(scope, disposition, expected_revision):
    if (type(disposition) is not Disposition or disposition.revision != expected_revision
            or type(disposition.signature) is not bytes or len(disposition.signature) != 64):
        raise Rejected("invalid TLS fixture disposition")
    raw = tls_disposition_bytes(scope, disposition.revision, disposition.per_request_ms, disposition.total_ms)
    try:
        Ed25519PublicKey.from_public_bytes(_PUBLIC).verify(disposition.signature, raw)
    except InvalidSignature:
        raise Rejected("invalid TLS fixture signature") from None
    if not scope.not_before <= time.time() < scope.expires:
        raise Rejected("TLS fixture disposition outside window")


def _key():
    return ec.generate_private_key(ec.SECP256R1())


def _name(value):
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, value)])


def _cert(subject_key, name, issuer_key, issuer, start, end, *, ca=False, path_length=None,
          san=None, eku=None):
    builder = (x509.CertificateBuilder().subject_name(_name(name)).issuer_name(issuer)
               .public_key(subject_key.public_key()).serial_number(x509.random_serial_number())
               .not_valid_before(start).not_valid_after(end)
               .add_extension(x509.BasicConstraints(ca=ca, path_length=path_length), critical=True)
               .add_extension(x509.KeyUsage(digital_signature=not ca, content_commitment=False,
                                           key_encipherment=False, data_encipherment=False,
                                           key_agreement=False, key_cert_sign=ca, crl_sign=ca,
                                           encipher_only=False, decipher_only=False), critical=True)
               .add_extension(x509.SubjectKeyIdentifier.from_public_key(subject_key.public_key()), critical=False)
               .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()),
                              critical=False))
    if san is not None:
        builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName(san)]), critical=False)
    if eku is not None:
        builder = builder.add_extension(x509.ExtendedKeyUsage([eku]), critical=False)
    return builder.sign(issuer_key, hashes.SHA256())


def _pem(cert):
    return cert.public_bytes(serialization.Encoding.PEM)


def _prepare(root, replies):
    """Fixed test profiles only. Parent owns and cleans ephemeral PEM files."""
    now = datetime.now(timezone.utc)
    start, end = now - timedelta(days=2), now + timedelta(days=3)
    ca_key, inter_key, other_key = _key(), _key(), _key()
    ca = _cert(ca_key, "Synthetic ARM root", ca_key, _name("Synthetic ARM root"),
               start, end, ca=True, path_length=1)
    inter = _cert(inter_key, "Synthetic ARM intermediate", ca_key, ca.subject,
                  start, end, ca=True, path_length=0)
    other = _cert(other_key, "Untrusted synthetic root", other_key, _name("Untrusted synthetic root"),
                  start, end, ca=True, path_length=0)
    root_pem = _pem(ca).decode("ascii")
    profiles = {}
    for profile in sorted({r.profile for r in replies}):
        leaf_key = _key()
        issuer_key, issuer = (other_key, other) if profile == "untrusted" else (inter_key, inter)
        leaf_start, leaf_end = now-timedelta(hours=1), now+timedelta(days=1)
        if profile == "expired":
            leaf_start, leaf_end = now-timedelta(days=1), now-timedelta(hours=1)
        if profile == "future":
            leaf_start, leaf_end = now+timedelta(hours=1), now+timedelta(days=1)
        san = None if profile == "cn_only" else "wrong.invalid" if profile == "wrong_host" else _HOST
        eku = ExtendedKeyUsageOID.CLIENT_AUTH if profile == "wrong_eku" else ExtendedKeyUsageOID.SERVER_AUTH
        leaf = _cert(leaf_key, _HOST, issuer_key, issuer.subject, leaf_start, leaf_end, san=san, eku=eku)
        cert_path = root / (profile + ".pem")
        key_path = root / (profile + ".key")
        chain = _pem(leaf) + (b"" if profile == "missing_intermediate" else _pem(issuer))
        cert_path.write_bytes(chain)
        fd = os.open(key_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(leaf_key.private_bytes(serialization.Encoding.PEM,
                          serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        profiles[profile] = (str(cert_path), str(key_path))
    return tuple(_Prepared(r, root_pem, *profiles[r.profile]) for r in replies)


def _client_context(root_pem):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.check_hostname = True
    ctx.hostname_checks_common_name = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.verify_flags |= ssl.VERIFY_X509_STRICT
    ctx.load_verify_locations(cadata=root_pem)
    ctx.set_alpn_protocols(["http/1.1"])
    return ctx



def _strict_peer(config, actual_der):
    """Independently verify the actual leaf against ONLY the generated root.

    Some runtimes prepopulate native SSLContext stores. Native TLS is still
    required; the independent verifier cannot inherit that ambient trust.
    The supplied intermediates are the fixed prepared fixture chain, not a
    transcript of presented TLS intermediates.
    """
    try:
        actual = x509.load_der_x509_certificate(actual_der)
        prepared = x509.load_pem_x509_certificates(Path(config.cert_path).read_bytes())
        root = x509.load_pem_x509_certificate(config.root_pem.encode("ascii"))
        if not prepared or actual.fingerprint(hashes.SHA256()) != prepared[0].fingerprint(hashes.SHA256()):
            return False
        verifier = PolicyBuilder().store(Store([root])).build_server_verifier(x509.DNSName(_HOST))
        verifier.verify(actual, prepared[1:])
        return True
    except (OSError, ValueError, TypeError, VerificationError):
        return False


def _server_context(config):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    if config.reply.profile == "tls12":
        ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(config.cert_path, config.key_path)
    ctx.set_alpn_protocols(["h2"] if config.reply.profile == "no_alpn" else ["http/1.1"])

    def require_sni(_sock, name, _ctx):
        return None if name == _HOST else ssl.ALERT_DESCRIPTION_UNRECOGNIZED_NAME
    ctx.set_servername_callback(require_sni)
    return ctx


def _peer(sock, config, matched, clean):
    wire = config.reply.wire
    with sock:
        try:
            if wire.case == "handshake":
                time.sleep(3600)
            ctx = _server_context(config)
            with ctx.wrap_socket(sock, server_side=True, suppress_ragged_eofs=False) as secured:
                if secured.selected_alpn_protocol() != "http/1.1":
                    return
                seen = bytearray()
                while not seen.endswith(b"\r\n\r\n"):
                    if len(seen) >= MAX_REQUEST:
                        return
                    chunk = secured.recv(1)
                    if not chunk:
                        return
                    seen.extend(chunk)
                if seen != wire.expected_request:
                    return
                matched[0] = True
                if wire.case == "header":
                    secured.sendall(wire.response[:10])
                    time.sleep(3600)
                if wire.case == "body":
                    boundary = wire.response.find(b"\r\n\r\n") + 4
                    secured.sendall(wire.response[:boundary])
                    time.sleep(3600)
                size = 1 if wire.case == "fragment" else _CHUNK
                for offset in range(0, len(wire.response), size):
                    secured.sendall(wire.response[offset:offset+size])
                if wire.case == "eof":
                    time.sleep(3600)
                if wire.case == "ragged":
                    # Raw transport close, deliberately no TLS close_notify.
                    return
                with secured.unwrap():
                    clean[0] = True
        except (OSError, ValueError):
            return


def _tls_worker(scope, ordinal, request_sha, config, packet, state):
    try:
        request = _request_bytes(scope, ordinal, request_sha)
    except Rejected:
        state[0] = 4
        return
    case = config.reply.wire.case
    if case == "ignore_term":
        import signal
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        time.sleep(3600)
    if case == "before":
        time.sleep(3600)
    if case == "crash":
        os._exit(9)
    state[0] = 1
    matched, clean = [False], [False]
    client, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    thread = threading.Thread(target=_peer, args=(peer, config, matched, clean), daemon=True)
    thread.start()
    result = (5, 0, 0)
    secured = None
    try:
        ctx = _client_context(config.root_pem)
        secured = ctx.wrap_socket(client, server_hostname=_HOST, suppress_ragged_eofs=False)
        if (secured.version() in ("TLSv1.2", "TLSv1.3")
                and secured.selected_alpn_protocol() == "http/1.1"
                and _strict_peer(config, secured.getpeercert(binary_form=True))):
            # No HTTP bytes before native chain/SAN + profile verification.
            result = (4, 0, 0)
            secured.sendall(request)
            result = _response(secured, packet)
            if result[:2] == (2, 200):
                try:
                    with secured.unwrap():
                        pass
                except OSError:
                    result = (4, 0, 0)
    except (OSError, ValueError, Rejected):
        pass
    finally:
        if secured is not None:
            secured.close()
        client.close()
        thread.join()
    if result[0] == 2 and (not matched[0] or (result[1] == 200 and not clean[0])):
        result = (4, 0, 0)
    if case == "after":
        time.sleep(3600)
    state[:] = result


def execute_tls_fixture(scope, disposition, expected_revision, reservation_root, replies):
    """Inert HTTPS rehearsal; separate signed fixture mode, same reservation."""
    _verify_tls(scope, disposition, expected_revision)
    if type(replies) not in (tuple, list):
        raise Rejected("invalid fixture sequence")
    replies = tuple(replies)
    if (len(replies) != len(requests(scope))
            or any(type(r) is not TLSReply or type(r.profile) is not str or r.profile not in _PROFILES
                   or type(r.wire) is not WireReply or type(r.wire.expected_request) is not bytes
                   or not 1 <= len(r.wire.expected_request) <= MAX_REQUEST
                   or type(r.wire.response) is not bytes or len(r.wire.response) > MAX_HEADER + MAX_BODY + 1
                   or type(r.wire.case) is not str or r.wire.case not in _TLS_CASES for r in replies)):
        raise Rejected("invalid TLS fixture")
    with tempfile.TemporaryDirectory(prefix="synthetic-arm-tls-") as directory:
        prepared = _prepare(Path(directory), replies)
        report = _execute_verified(scope, disposition, reservation_root, prepared, _tls_worker)
    return {**report, "transport": "fixture_unix_socketpair_tls_http1", "actual_azure_attempts": 0}
