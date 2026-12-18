"""F1R-A9: inert provider-owned evidence lifecycle, NOT a native adapter.

All evidence is fabricated byte strings and object identities. No pointer
dereference, native function, certificate parsing, network or file acquisition.
"""
import hashlib
from authenticode_policy import Hold, require, sha, MAX_BYTES
from authenticode_file_evidence import snapshot, certificate_table
from authenticode_trust_lifecycle import FLAGS, zero_long
from test_authenticode_file_evidence import Reader

MAX_CHAIN = 8
MAX_CERT = 16384


def signer(chain, *, kind="primary", error=0, counters=()):
    return dict(kind=kind, error=error, count=len(chain), chain=chain,
                counters_count=len(counters), counters=counters)


def fixture_state():
    stamp = signer((b"synthetic timestamp leaf", b"synthetic timestamp root"),
                   kind="timestamp")
    return dict(signature_index=0, secondary=0, count=1,
                signers=(signer((b"synthetic primary leaf", b"synthetic primary root"),
                                counters=(stamp,)),))


class MockBorrow:
    """Single-use provider state. Owned by mock, not transferred to caller."""
    def __init__(self, value=None, *, status=0, close_status=0, fault=None):
        self.value = fixture_state() if value is None else value
        self.status, self.close_status, self.fault = status, close_status, fault
        self.events = []
        self.owner = self.state = None
        self.open = False

    def verify(self, handle, state):
        require(not self.events, "reuse")
        self.events.append("verify")
        self.owner, self.state, self.open = handle, state, True
        if self.fault == "verify":
            raise RuntimeError("mock")
        return self.status

    def read(self, handle, state):
        require(self.open and handle is self.owner and state is self.state, "borrow_scope")
        self.events.append("read")
        if self.fault == "read":
            raise RuntimeError("mock")
        return self.value

    def close(self, handle, state):
        require(self.open and handle is self.owner and state is self.state, "borrow_scope")
        self.events.append("close")
        self.open = False
        # Release fixture references even if the close status is unconfirmed.
        self.owner = self.state = self.value = None
        if self.fault == "close":
            raise RuntimeError("mock")
        if self.fault == "mutate_at_close":
            handle.seek(400)
            handle.write(b"y")
        return self.close_status


def exact_fields(value, names):
    require(type(value) is dict and set(value) == set(names.split()), "fields")


def count_match(count, seq, minimum, maximum):
    require(type(seq) is tuple and type(count) is int and
            minimum <= count <= maximum and count == len(seq), "bounded_count")


def copy_chain(value, role, counter_count):
    exact_fields(value, "kind error count chain counters_count counters")
    require(type(value["kind"]) is str and value["kind"] == role and
            zero_long(value["error"]), "signer_role_or_error")
    count_match(value["count"], value["chain"], 1, MAX_CHAIN)
    count_match(value["counters_count"], value["counters"], counter_count, counter_count)
    copied = []
    for cert in value["chain"]:
        require(type(cert) is bytes and 0 < len(cert) <= MAX_CERT, "certificate_scope")
        copied.append((len(cert), hashlib.sha256(cert).hexdigest()))
    require(len({digest for _, digest in copied}) == len(copied), "duplicate_certificate")
    return tuple(copied)


def copy_evidence(value):
    exact_fields(value, "signature_index secondary count signers")
    require(zero_long(value["signature_index"]) and zero_long(value["secondary"]),
            "signature_selection")
    count_match(value["count"], value["signers"], 1, 1)
    primary = value["signers"][0]
    primary_copy = copy_chain(primary, "primary", 1)
    stamp = primary["counters"][0]
    stamp_copy = copy_chain(stamp, "timestamp", 0)
    require(primary_copy[0][1] != stamp_copy[0][1], "leaf_alias")
    # These are hashes of mock bytes, not real certificate identity or trust.
    return dict(primary_mock_digests=primary_copy, timestamp_mock_digests=stamp_copy)


def rehearse(handle, provider, *, expected_bytes, expected_sha256):
    report = dict(decision="HOLD", scope="synthetic_provider_borrow_only",
                  copied=False, close_attempted=False, close_confirmed=False,
                  retained_unchanged=False, **dict.fromkeys(FLAGS, False))
    try:
        require(type(handle) is Reader and type(provider) is MockBorrow and
                not provider.events and not provider.open, "synthetic_scope")
        sha(expected_sha256)
        require(type(expected_bytes) is int and 0 < expected_bytes <= MAX_BYTES, "size")
        before, digest, data = snapshot(handle, expected_bytes)
        require(digest == expected_sha256, "file_pin")
        certificate_table(data)
        state, copied, reason = object(), None, None
        try:
            require(zero_long(provider.verify(handle, state)), "mock_status")
            copied = copy_evidence(provider.read(handle, state))
        except Hold as exc:
            reason = str(exc)
        except Exception:
            reason = "mock_failure"
        finally:
            report["close_attempted"] = True
            try:
                report["close_confirmed"] = zero_long(provider.close(handle, state))
            except Exception:
                pass
        require(report["close_confirmed"], "mock_close_unconfirmed")
        after, second, current = snapshot(handle, expected_bytes)
        require((before, digest, data) == (after, second, current), "file_changed")
        report["retained_unchanged"] = True
        require(reason is None and copied is not None, reason or "copy_missing")
        report.update(copied=True, mock_evidence=copied, reason="mock_copy_no_authority")
    except Hold as exc:
        report["reason"] = str(exc)
    except Exception:
        report["reason"] = "mock_rehearsal_stopped"
    return report
