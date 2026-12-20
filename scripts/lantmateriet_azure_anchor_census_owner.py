"""Offline-only composition of a future F03 identity receipt and owner decision.

Two distinct public test keys, not separate real people or a new identity
provider. The trusted expectation is a fixture input, not a F03 attestation.
No login, WebAuthn/Entra, actual owner authorization, credentials or Azure.
"""
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from scripts.lantmateriet_azure_anchor_census_execution import Disposition, _reserve_marker
from scripts.lantmateriet_azure_anchor_census_plan import Scope, Rejected, _canonical, plan_digest
from scripts.lantmateriet_azure_anchor_census_tls import tls_disposition_bytes, execute_tls_fixture, _verify_tls

_ISSUER = "urn:skog:synthetic:f03-receipt-verifier"
_SUBJECT = "urn:skog:synthetic:owner"
_AUDIENCE = "urn:skog:synthetic:arm-census-tls"
_IDENTITY_DOMAIN = b"skog/synthetic-f03-arm-census-identity-receipt/v1\x00"
_OWNER_DOMAIN = b"skog/synthetic-f03-arm-census-owner-disposition/v1\x00"
_VERIFIER_PUBLIC = bytes.fromhex("0e34c045c22372f70828069cdc3df899c02d55ccc932a5470c2d152023a644aa")
_OWNER_PUBLIC = bytes.fromhex("4c71b3dc27513f994bd3391fdfcc6300b2e7daf180979468b34e432cf14e5e35")
MAX_WINDOW = 60
MAX_FILE_BYTES = 64 * 1024
_FILES = (
    "lantmateriet_azure_anchor_census_owner.py",
    "lantmateriet_azure_anchor_census_retained.py",
    "lantmateriet_azure_anchor_census_plan.py",
    "lantmateriet_azure_anchor_census_execution.py",
    "lantmateriet_azure_anchor_census_wire.py",
    "lantmateriet_azure_anchor_census_tls.py",
    "rewetting_pilot_azure_custody_inventory.py",
)


@dataclass(frozen=True)
class Expectation:
    revision: str
    manifest_sha256: str
    challenge: str


@dataclass(frozen=True)
class OwnerProof:
    identity_signature: bytes
    owner_signature: bytes
    decision: str = "APPROVE_SYNTHETIC_TLS_REHEARSAL"


def _hex(value, size):
    return (type(value) is str and re.fullmatch(r"[a-f0-9]{"+str(size)+r"}",value) is not None
            and value != "0"*size)


def _file_bytes(name):
    """Fixed package-relative files only; bounded, reject symlink/nonregular."""
    path = Path(__file__).resolve().parent / name
    try:
        # Nonblocking open guards against an accidental FIFO at the fixed path.
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode) or not 0 < before.st_size <= MAX_FILE_BYTES:
                raise OSError()
            chunks = bytearray()
            while len(chunks) <= MAX_FILE_BYTES:
                block = os.read(fd,min(8192,MAX_FILE_BYTES+1-len(chunks)))
                if not block:
                    break
                chunks.extend(block)
            after = os.fstat(fd)
            current = os.stat(path,follow_symlinks=False)
            def identity(s):
                return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            if (identity(before) != identity(after) or identity(after) != identity(current)
                    or len(chunks) != before.st_size):
                raise OSError()
            return bytes(chunks)
        finally:
            os.close(fd)
    except OSError:
        raise Rejected("fixture code measurement unavailable") from None


def fixture_manifest_sha256():
    """Measured selected source bytes, NOT running-code or Git attestation."""
    members = [{"path":"scripts/"+name,"sha256":sha256(_file_bytes(name)).hexdigest()}
               for name in _FILES]
    return sha256(_canonical({"schema":"synthetic-arm-census-source-manifest-v1",
                              "members":members})).hexdigest()


def request_bytes(scope, disposition, expected):
    if (type(scope) is not Scope or type(disposition) is not Disposition
            or type(expected) is not Expectation or not _hex(expected.revision,40)
            or not _hex(expected.manifest_sha256,64) or not _hex(expected.challenge,32)
            or expected.challenge == scope.nonce or disposition.revision != expected.revision
            or not 0 < scope.expires-scope.not_before <= MAX_WINDOW):
        raise Rejected("invalid synthetic owner expectation")
    tls = tls_disposition_bytes(scope, disposition.revision, disposition.per_request_ms, disposition.total_ms)
    if disposition.total_ms > (scope.expires - scope.not_before) * 1000:
        raise Rejected("synthetic execution budget exceeds owner window")
    return _canonical({
        "schema":"synthetic-arm-census-owner-request-v1",
        "issuer":_ISSUER,"subject":_SUBJECT,"audience":_AUDIENCE,
        "revision":expected.revision,"manifest_sha256":expected.manifest_sha256,
        "challenge":expected.challenge,"nonce":scope.nonce,
        "issued_at":scope.not_before,"expires_at":scope.expires,
        "plan_sha256":plan_digest(scope),"tls_profile_sha256":sha256(tls).hexdigest(),
        "max_attempts":8,"per_request_ms":disposition.per_request_ms,
        "total_ms":disposition.total_ms,"synthetic_only":True,"live_authorized":False,
    })


def identity_receipt_bytes(scope, disposition, expected):
    req = request_bytes(scope, disposition, expected)
    return _IDENTITY_DOMAIN + _canonical({
        "request_sha256":sha256(req).hexdigest(),
        "issuer":_ISSUER,"subject":_SUBJECT,"audience":_AUDIENCE,
        "challenge":expected.challenge,"receipt_kind":"synthetic_f03_identity_result",
        "synthetic_only":True,"live_authorized":False,
    })


def owner_decision_bytes(scope, disposition, expected, identity_signature, decision):
    if (type(identity_signature) is not bytes or len(identity_signature)!=64
            or type(decision) is not str or decision not in ("APPROVE_SYNTHETIC_TLS_REHEARSAL","DENY")):
        raise Rejected("invalid synthetic owner decision")
    req = request_bytes(scope, disposition, expected)
    receipt = identity_receipt_bytes(scope, disposition, expected)
    return _OWNER_DOMAIN + _canonical({
        "request_sha256":sha256(req).hexdigest(),
        "identity_receipt_sha256":sha256(receipt+identity_signature).hexdigest(),
        "decision":decision,"subject":_SUBJECT,"challenge":expected.challenge,
        "synthetic_only":True,"live_authorized":False,
    })


def verify_fixture_owner(scope, disposition, expected, proof):
    """Verify two role signatures and independently expected file/plan binding.

    Caller-supplied fixture expectation and local clock are NOT trusted F03
    context. This verifier never issues any permission or reservation itself.
    """
    if (type(proof) is not OwnerProof or type(expected) is not Expectation
            or type(proof.identity_signature) is not bytes or len(proof.identity_signature)!=64
            or type(proof.owner_signature) is not bytes or len(proof.owner_signature)!=64):
        raise Rejected("invalid synthetic owner proof")
    receipt = identity_receipt_bytes(scope,disposition,expected)
    decision = owner_decision_bytes(scope,disposition,expected,proof.identity_signature,proof.decision)
    _verify_tls(scope,disposition,expected.revision)
    try:
        Ed25519PublicKey.from_public_bytes(_VERIFIER_PUBLIC).verify(proof.identity_signature,receipt)
        Ed25519PublicKey.from_public_bytes(_OWNER_PUBLIC).verify(proof.owner_signature,decision)
    except InvalidSignature:
        raise Rejected("invalid synthetic identity or owner signature") from None
    if proof.decision != "APPROVE_SYNTHETIC_TLS_REHEARSAL":
        raise Rejected("synthetic owner denied")
    if fixture_manifest_sha256() != expected.manifest_sha256:
        raise Rejected("fixture reviewed source mismatch")
    if not scope.not_before <= time.time() < scope.expires:
        raise Rejected("synthetic owner window expired")


def _challenge_marker_bytes(scope, disposition, expected, proof):
    decision = owner_decision_bytes(scope, disposition, expected, proof.identity_signature, proof.decision)
    return sha256(decision + proof.owner_signature).hexdigest().encode("ascii")


def execute_owner_fixture(scope, disposition, expected, proof, reservation_root, replies):
    """Only a successful synthetic composition can enter the existing TLS fixture."""
    verify_fixture_owner(scope,disposition,expected,proof)
    # Reserve the authenticated fixture challenge before any TLS preparation
    # or scope dispatch. A different scope/nonce cannot reuse this challenge.
    # A partial marker, failed second reservation or failed dispatch stays HOLD.
    _reserve_marker(reservation_root, expected.challenge + ".challenge-hold",
                    _challenge_marker_bytes(scope, disposition, expected, proof))
    report = execute_tls_fixture(scope,disposition,expected.revision,reservation_root,replies)
    return {**report,"synthetic_identity_receipt_verified":True,
            "synthetic_owner_disposition_verified":True,
            "reviewed_fixture_source_bytes_matched":True,
            "local_fixture_challenge_consumed":True,
            "actual_owner_identity_verified":False,"owner_authorized":False,
            "code_attested":False,"trusted_clock_verified":False,
            "authoritative_reservation_verified":False,"decision":"HOLD"}
