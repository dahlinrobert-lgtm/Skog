"""Socket-free synthetic transport. Injected decisions are not real authentication.

This boundary can only handle the local SyntheticIndexStore; it never exposes a
network service or validates an identity-provider token. Callback functions are
trusted synthetic fixtures, not a production authentication implementation.
"""
import json
from scripts.private_property_offline_api import private_search
from scripts.private_property_versioned_index import SyntheticIndexStore
from scripts.private_property_search_index import normalize

MAX_BODY = 4096
MAX_RESPONSE = 16384

# Only opaque, fixture-specific decisions are supported in this offline prototype.
# A callback returning a truthy object must never be treated as authorization.

def handle(store, method, content_type, token, chunks, *, verify, entitled, admit, scoped_entitled=None, require_scope=False):
    """Return a synthetic result; require_scope fails closed without scope verifier."""
    def reply(status, body):
        return status, {"content-type": "application/json", "cache-control": "no-store"}, json.dumps(body, ensure_ascii=True).encode()
    def deny(status):
        return reply(status, {"status": "blocked", "synthetic": True, "customer_publication": False})
    if type(store) is not SyntheticIndexStore:
        return deny(503)
    if type(method) is not str or method != "POST":
        return deny(405)
    if type(content_type) is not str or content_type != "application/json":
        return deny(415)
    if type(token) is not str or not token or len(token) > 4096:
        return deny(401)
    if (type(require_scope) is not bool or
            (require_scope and not callable(scoped_entitled)) or
            not callable(verify) or not callable(entitled) or not callable(admit) or
            (scoped_entitled is not None and not callable(scoped_entitled))):
        return deny(503)
    try:
        subject = verify(token)
        if type(subject) is not str or not subject or len(subject) > 256:
            return deny(401)
        if entitled(subject) is not True:
            return deny(403)
        # For legacy non-scoped fixtures, preserve admission-before-body behavior.
        if scoped_entitled is None and admit(subject) is not True:
            return deny(429)
    except Exception:
        return deny(503)
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result
    try:
        raw = bytearray()
        for count, chunk in enumerate(chunks):
            if count >= MAX_BODY:
                return deny(413)
            if type(chunk) is not bytes:
                return deny(400)
            if len(chunk) > MAX_BODY - len(raw):
                return deny(413)
            raw.extend(chunk)
        def reject_non_finite(value):
            raise ValueError("non-finite JSON value")
        request = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                             parse_constant=reject_non_finite)
    except Exception:
        return deny(400)
    if type(request) is not dict or set(request) != {"designation"}:
        return deny(400)
    designation = request["designation"]
    if type(designation) is not dict or set(designation) != {"kommunkod", "trakt", "block", "enhet"}:
        return deny(400)
    code, unit = designation["kommunkod"], designation["enhet"]
    if (type(code) is not str or len(code) != 4 or
            not code.isascii() or not code.isdigit() or
            type(unit) is not int or unit < 0):
        return deny(400)
    try:
        normalize(designation["trakt"])
        normalize(designation["block"])
    except (ValueError, TypeError):
        return deny(400)
    try:
        # The scoped fixture checks the municipality parsed from this exact request.
        # Neither the client nor a hard-coded test municipality selects the scope.
        if scoped_entitled is not None and scoped_entitled(subject, code) is not True:
            return deny(403)
        if scoped_entitled is not None and admit(subject) is not True:
            return deny(429)
    except Exception:
        return deny(503)
    try:
        result = private_search(store, request, offline_authorized=True)
        if result["status"] == "blocked":
            return deny(400 if result.get("reason") in {"invalid_request", "invalid_designation"} else 503)
        if result["status"] not in {"candidate", "ambiguous", "missing_reference", "no_match_in_synthetic_scope"}:
            return deny(503)
        if (result.get("synthetic") is not True or result.get("customer_publication") is not False
                or result.get("source_attested") is not False
                or result.get("national_coverage_verified") is not False):
            return deny(503)
        if type(result.get("candidates")) is not list:
            return deny(503)
        refs = []
        for candidate in result["candidates"]:
            if type(candidate) is not dict:
                return deny(503)
            ref = candidate["reference"]
            if type(ref) is not str or not ref or len(ref) > 256:
                return deny(503)
            refs.append(ref)
        if len(set(refs)) != len(refs):
            return deny(503)
        response = reply(200, {"status": result["status"], "synthetic": True,
                               "customer_publication": False, "national_coverage_verified": False,
                               "references": refs})
        return response if len(response[2]) <= MAX_RESPONSE else deny(503)
    except Exception:
        return deny(503)
