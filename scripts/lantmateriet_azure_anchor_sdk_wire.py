"""One-shot Azure SDK PUT contract, exclusively for an injected offline fixture.

Not a live adapter, service emulator, authentication or retention proof.
A terminal fixture transport must call before_dispatch/accept_response.
"""
from dataclasses import dataclass
import hashlib
import re
from urllib.parse import urlsplit

from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError
from azure.storage.blob import ContentSettings

from scripts.lantmateriet_pinned_sdk_candidate import _etag, _error_code, _NO_RETRY

MAX_BYTES = 8192
CONTROL = "https://control-fixture.invalid/synthetic-control"
EVIDENCE = "https://evidence-fixture.invalid/synthetic-evidence"
_VERSION = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}Z")
_RECORD = re.compile(r"anchor/9768/[0-9]{4}/(?:intent|outcome)\.json")
CONTROL_NAME = "anchor/9768/current.json"


class WireRejected(ValueError):
    pass


class WireHold(RuntimeError):
    pass


class WireConflict(WireHold):
    """Single observed conditional rejection; no retry or release."""


@dataclass(frozen=True)
class WriteSpec:
    name: str
    raw: bytes
    expected_etag: str | None = None
    previous_version: str | None = None

    def __post_init__(self):
        if type(self.name) is not str or type(self.raw) is not bytes or not 0 < len(self.raw) <= MAX_BYTES:
            raise WireRejected("invalid bounded specification")
        if self.name == CONTROL_NAME:
            if not _etag(self.expected_etag) or not valid_version(self.previous_version):
                raise WireRejected("control update requires exact predecessor")
        elif _RECORD.fullmatch(self.name):
            if not 1 <= int(self.name.split("/")[2]) <= 16:
                raise WireRejected("outside fixture sequence")
            if self.expected_etag is not None or self.previous_version is not None:
                raise WireRejected("retained records are create-only")
        else:
            raise WireRejected("outside fixture object scope")

    @property
    def container_url(self):
        return CONTROL if self.name == CONTROL_NAME else EVIDENCE


def valid_version(value):
    # Narrow fixture syntax, not a general Azure version parser.
    return type(value) is str and _VERSION.fullmatch(value) is not None


@dataclass(frozen=True)
class Receipt:
    name: str
    sha256: str
    etag: str
    version_id: str


def _headers(pairs):
    if len(pairs) > 64:
        raise WireRejected("header count exceeded")
    h = {}
    for key, value in pairs:
        if (type(key) is not str or type(value) is not str or len(key) > 128
                or len(value) > 2048 or "\r" in value or "\n" in value or key.lower() in h):
            raise WireRejected("invalid or duplicate header")
        h[key.lower()] = value
    return h


class PutGate:
    def __init__(self, spec):
        if type(spec) is not WriteSpec:
            raise WireRejected("exact specification required")
        self.spec = spec
        self.started = False
        self.attempted = 0
        self.forwarded = 0
        self.status = None
        self.code = None
        self.receipt = None

    def before_dispatch(self, method, url, pairs, raw):
        self.attempted += 1
        if not self.started or self.attempted != 1:
            raise WireHold("second or unadmitted dispatch")
        s = self.spec
        h = _headers(pairs)
        if (method != "PUT" or url != s.container_url + "/" + s.name
                or len(urlsplit(url).query) or type(raw) is not bytes or raw != s.raw
                or h.get("content-length") != str(len(raw))
                or h.get("x-ms-blob-type") != "BlockBlob"
                or h.get("x-ms-blob-content-type") != "application/json"):
            raise WireRejected("wrong actual PUT route or body")
        expected = {"if-match": s.expected_etag} if s.expected_etag else {"if-none-match": "*"}
        actual = {k:v for k,v in h.items() if k.startswith("if-")}
        if actual != expected:
            raise WireRejected("wrong actual conditional headers")
        if any(k in h for k in ("authorization", "cookie", "x-ms-copy-source", "x-ms-lease-id",
                                "x-ms-encryption-key", "x-ms-encryption-key-sha256",
                                "x-ms-immutability-policy-until-date", "x-ms-legal-hold")):
            raise WireRejected("unsupported authority or mutation")
        self.forwarded += 1

    def accept_response(self, status, pairs, body):
        if self.forwarded != 1 or self.status is not None:
            raise WireHold("unexpected response")
        if type(status) is not int or type(body) is not bytes or len(body) > 4096:
            raise WireHold("unbounded response")
        h = _headers(pairs)
        self.status = status
        self.code = h.get("x-ms-error-code")
        if status != 201:
            return
        etag, version_id = h.get("etag"), h.get("x-ms-version-id")
        if (body or self.code or not _etag(etag) or not valid_version(version_id)
                or etag == self.spec.expected_etag or version_id == self.spec.previous_version):
            raise WireHold("invalid success response")
        self.receipt = Receipt(self.spec.name, hashlib.sha256(self.spec.raw).hexdigest(),
                               etag, version_id)

    def put_once(self, container):
        if self.started:
            raise WireHold("one-use gate")
        self.started = True
        if getattr(container, "url", None) != self.spec.container_url:
            raise WireRejected("outside injected fixture container")
        s = self.spec
        create = s.expected_etag is None
        try:
            result = container.get_blob_client(s.name).upload_blob(
                s.raw, length=len(s.raw), overwrite=not create,
                etag="*" if create else s.expected_etag,
                match_condition=MatchConditions.IfMissing if create else MatchConditions.IfNotModified,
                max_concurrency=1, content_settings=ContentSettings(content_type="application/json"),
                **_NO_RETRY)
        except HttpResponseError as error:
            if (self.attempted == self.forwarded == 1 and self.status == error.status_code
                    and self.code == _error_code(error)
                    and ((self.status == 412 and self.code == "ConditionNotMet")
                         or (create and self.status == 409 and self.code == "BlobAlreadyExists"))):
                raise WireConflict("conditional rejection; HOLD") from error
            raise WireHold("unknown result; HOLD") from error
        except Exception as error:
            raise WireHold("unknown result; HOLD") from error
        r = self.receipt
        if (self.attempted != 1 or self.forwarded != 1 or self.status != 201 or r is None
                or not isinstance(result, dict) or result.get("etag") != r.etag
                or result.get("version_id") != r.version_id):
            raise WireHold("missing or divergent SDK receipt; HOLD")
        # No claim of independent readback, WORM, causal signed receipt or readiness.
        return r
