"""Offline-only WinVerifyTrust lifecycle model. No ctypes/native/provider loading."""
from types import MappingProxyType
from authenticode_policy import Hold, require, sha, MAX_BYTES
from authenticode_file_evidence import snapshot, certificate_table
from test_authenticode_file_evidence import Reader

REQUEST = MappingProxyType(dict(action="generic_verify_v2", ui="none",
    retrieval="cache_only", revocation="whole_chain", subject="retained_file",
    signature_selection="explicit_primary", secondary_count_required=True))
FLAGS = ("native_trust_called", "signature_verified", "provenance_verified",
         "acquisition_allowed", "installation_allowed", "google_requests_allowed",
         "browser_execution_allowed")


class MockProvider:
    """Inert provider state, recording only the exact synthetic handle/session."""
    def __init__(self, *, status=0, close_status=0, secondary=0, signers=1,
                 timestamps=1, kind="embedded", fault=None, mutate=None):
        self.status, self.close_status = status, close_status
        self.secondary, self.signers, self.timestamps = secondary, signers, timestamps
        self.kind, self.fault, self.mutate = kind, fault, mutate
        self.events = []
        self.binding = None

    def verify(self, handle, state, request):
        self.events.append("verify")
        self.binding = (handle, state, request)
        require(request is REQUEST, "request")
        if self.mutate == "verify_bytes":
            handle.seek(400)
            handle.write(b"y")
        if self.fault == "verify":
            raise RuntimeError("mock failure")
        return self.status

    def observe(self, handle, state, request):
        self.events.append("observe")
        require(self.binding == (handle, state, request), "state_binding")
        if self.fault == "observe":
            raise RuntimeError("mock failure")
        return dict(kind=self.kind, secondary=self.secondary,
                    signers=self.signers, timestamps=self.timestamps)

    def close(self, handle, state, request):
        self.events.append("close")
        require(self.binding == (handle, state, request), "state_binding")
        if self.mutate == "close_identity":
            handle.token = (1, 3, handle.token[2], 1)
        if self.fault == "close":
            raise RuntimeError("mock failure")
        return self.close_status


def zero_long(value):
    """Only integer zero succeeds; never HRESULT success or boolean coercion."""
    return type(value) is int and value == 0


def rehearse(handle, provider, *, expected_bytes, expected_sha256):
    """Pure synthetic rehearsal; never supply a native provider or file handle."""
    report = dict(decision="HOLD", scope="synthetic_trust_lifecycle_only",
                  mock_ready=False, verify_attempted=False, close_attempted=False,
                  close_confirmed=False, retained_unchanged=False,
                  **dict.fromkeys(FLAGS, False))
    try:
        require(type(handle) is Reader and type(provider) is MockProvider
                and not provider.events and provider.binding is None, "synthetic_scope")
        sha(expected_sha256)
        require(type(expected_bytes) is int and 0 < expected_bytes <= MAX_BYTES, "size")
        before, digest, data = snapshot(handle, expected_bytes)
        require(digest == expected_sha256, "file_pin")
        certificate_table(data)
        state = object()
        reason = None
        report["verify_attempted"] = True
        try:
            require(zero_long(provider.verify(handle, state, REQUEST)), "mock_status")
            obs = provider.observe(handle, state, REQUEST)
            require(type(obs) is dict and set(obs) == {"kind", "secondary", "signers", "timestamps"}
                    and obs["kind"] == "embedded"
                    and all(type(obs[k]) is int for k in ("secondary", "signers", "timestamps"))
                    and (obs["secondary"], obs["signers"], obs["timestamps"]) == (0, 1, 1),
                    "mock_signature_scope")
        except Hold as exc:
            reason = str(exc)
        except Exception:
            reason = "mock_provider_failure"
        finally:
            report["close_attempted"] = True
            try:
                report["close_confirmed"] = zero_long(provider.close(handle, state, REQUEST))
            except Exception:
                report["close_confirmed"] = False
        require(report["close_confirmed"], "mock_close_unconfirmed")
        after, second, current = snapshot(handle, expected_bytes)
        require(before == after and digest == second and data == current, "file_changed")
        report["retained_unchanged"] = True
        require(reason is None, reason)
        report.update(mock_ready=True, reason="mock_lifecycle_complete_no_authority")
    except Hold as exc:
        report["reason"] = str(exc)
    except Exception:
        report["reason"] = "mock_rehearsal_stopped"
    return report
