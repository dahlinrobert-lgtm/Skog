"""Offline-only SDK call-contract candidate, not wired to live activation.

Requires an injected trusted SDK-shaped client. No client creation, credentials,
CLI or scheduling. The caller must establish retry-free single-request pointer
PUT semantics and object immutability before any future live use. Keyword flags
alone do not prove the actual SDK pipeline or service behavior.
"""
from __future__ import annotations

import hashlib
import re

from azure.core import MatchConditions
from azure.core.exceptions import HttpResponseError
from azure.storage.blob import ContentSettings

from scripts.lantmateriet_pinned_activation import (
    ActivationRejected, DefinitiveConflict, MAX_MANIFEST, MAX_PACKAGE,
    MAX_POINTER, Snapshot,
)

_POINTER = re.compile(r"municipalities/[0-9]{4}/active\.json")
_MANIFEST = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/manifest\.json")
_PACKAGE = re.compile(r"deliveries/[A-Za-z0-9][A-Za-z0-9._-]{0,99}/packages/[0-9]{4}\.zip")
# Strong, single opaque Azure ETag, not an HTTP list or wildcard.
_ETAG = re.compile(r'"[!#-+\--~]{1,253}"')
_NO_RETRY = dict(retry_total=0, retry_connect=0, retry_read=0, retry_status=0,
                 retry_to_secondary=False, permit_redirects=False, redirect_max=0)


def _etag(value):
    return type(value) is str and _ETAG.fullmatch(value) is not None


def _cap(name):
    if type(name) is str:
        for pattern, cap in ((_POINTER, MAX_POINTER), (_MANIFEST, MAX_MANIFEST),
                             (_PACKAGE, MAX_PACKAGE)):
            if pattern.fullmatch(name):
                return cap
    raise ActivationRejected("outside municipal object scope")


def _error_code(error):
    code = getattr(error, "error_code", None)
    return getattr(code, "value", code)


class SdkTransportCandidate:
    """Proposed SDK parameter mapping; usable only in offline rehearsal today."""

    def __init__(self, injected_container):
        self._container = injected_container

    def read_snapshot(self, name, max_bytes):
        cap = _cap(name)
        if type(max_bytes) is not int or not 0 < max_bytes <= cap:
            raise ActivationRejected("invalid snapshot limit")
        blob = self._container.get_blob_client(name)
        try:
            head = blob.get_blob_properties(**_NO_RETRY)
        except HttpResponseError as error:
            if error.status_code == 404 and _error_code(error) == "BlobNotFound":
                return None
            raise
        size, etag = head.size, head.etag
        if type(size) is not int or not 0 < size <= max_bytes or not _etag(etag):
            raise ActivationRejected("invalid or oversized object properties")
        # Never interpret a GET 404 (after a successful HEAD) as initial absence.
        stream = blob.download_blob(offset=0, length=size, etag=etag,
                                    match_condition=MatchConditions.IfNotModified,
                                    max_concurrency=1, **_NO_RETRY)
        if stream.properties.etag != etag:
            raise ActivationRejected("snapshot revision mismatch")
        raw = stream.readall()
        if type(raw) is not bytes or len(raw) != size:
            raise ActivationRejected("snapshot length mismatch")
        return Snapshot(raw, etag)

    def write_pointer_once(self, name, raw, *, expected_etag):
        if (_cap(name) != MAX_POINTER or not _POINTER.fullmatch(name)
                or type(raw) is not bytes or not 0 < len(raw) <= MAX_POINTER
                or (expected_etag is not None and not _etag(expected_etag))):
            raise ActivationRejected("invalid pointer write")
        blob = self._container.get_blob_client(name)
        metadata = {"object_type": "active_municipal_pointer",
                    "municipality_code": name.split("/")[1],
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": str(len(raw))}
        create = expected_etag is None
        try:
            result = blob.upload_blob(
                raw, length=len(raw), overwrite=not create,
                etag="*" if create else expected_etag,
                match_condition=MatchConditions.IfMissing if create else MatchConditions.IfNotModified,
                max_concurrency=1, metadata=metadata,
                content_settings=ContentSettings(content_type="application/json"),
                **_NO_RETRY)
        except HttpResponseError as error:
            # Valid only under the stipulated trusted, single-request contract.
            code = _error_code(error)
            if ((create and error.status_code == 409 and code == "BlobAlreadyExists")
                    or (error.status_code == 412 and code == "ConditionNotMet")):
                raise DefinitiveConflict("conditional write rejected") from error
            raise
        # The core checks this commit revision against exact post-write readback.
        etag = result["etag"]
        if not _etag(etag):
            raise RuntimeError("unverified commit revision")
        return etag
