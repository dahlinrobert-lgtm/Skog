"""Offline-only completion candidate: original HTTP boundary replay, never live."""
import io
import json
import time
import zipfile
from email.message import Message

from scripts import ci_snapshot_metadata_observation as obs

ARCHIVE_SHA = "ebd4deb030db32967a4116410551ff7ad649ba161d9218956fed0b8be9334c19"
ARCHIVE_SIZE = 1495
RECEIPT_SHA = "6af30d7cde04dffe57689b15d2f2402c5806da1f622da50ab37bcca60ee04d15"
RECEIPT_NAME = "metadata-observation-HOLD.json"
RUN_ID = 51684289061
RUN_REVISION = "d1211d8f1bce7df83c1480a39b48ff3d5345635a"
MAX_NEW_REQUESTS = 78
# Original fifth request could have read a sidecar without crediting its bytes.
# One OSV page + two affine requests + two attrs requests fixes its size class.
HISTORICAL_UNCOUNTED_RESERVE = obs.MAX_METADATA + 1
# Original reader may read one sentinel byte on an over-budget response.
NEW_OVERFLOW_SENTINEL_RESERVE = 1
DENIALS = ("artifact_bytes_verified", "dependency_graph_verified",
           "security_review_complete", "installation_authorized", "workflow_change_authorized")

def _load_historical(archive, rows):
    with open(archive, "rb") as stream:
        raw = stream.read(ARCHIVE_SIZE + 1)
    if len(raw) != ARCHIVE_SIZE or obs.sha(raw) != ARCHIVE_SHA:
        raise ValueError("unapproved archive bytes")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        if len(members) != 1 or members[0].filename != RECEIPT_NAME or not 1 <= members[0].file_size <= 65536:
            raise ValueError("unexpected archive member")
        receipt = z.read(members[0])
    if obs.sha(receipt) != RECEIPT_SHA:
        raise ValueError("unapproved receipt bytes")
    x = obs.unique_json(receipt)
    if (x["status"] != "HOLD_PARTIAL_OR_FAILED" or
        x["failure_at"] != {"error": "ValueError", "source": "attrs"} or
        type(x["request_count"]) is not int or x["request_count"] != 5 or
        type(x["response_bytes"]) is not int or x["response_bytes"] != 68526 or
        any(x.get(k) is not False for k in DENIALS)):
        raise ValueError("unexpected historical state")
    packages = x["packages"]
    if len(packages) != 1:
        raise ValueError("historical prefix mismatch")
    p = packages[0]
    row = rows[0]
    if (p["distribution"], p["version"], p["filename"], p["pypi_wheel_published_sha256"]) != (
        row["distribution"], row["version"], row["observed_wheel_filename"], row["pypi_published_sha256"]) or p["artifact_bytes_verified"] is not False:
        raise ValueError("historical prefix mismatch")
    obs.checked_hash(p["index_sha256"])
    obs.checked_hash(p["metadata_sha256"])
    expected = [{"distribution": r["distribution"], "version": r["version"], "complete": True, "advisory_ids": {}} for r in rows]
    if x["osv"]["results"] != expected:
        raise ValueError("historical OSV cohort mismatch")
    body = json.dumps({"queries": [{"package": {"name": r["distribution"], "ecosystem": "PyPI"}, "version": r["version"]} for r in rows]},
                      sort_keys=True, separators=(",", ":")).encode()
    pages = x["osv"]["pages"]
    if len(pages) != 1 or pages[0]["indices"] != list(range(40)) or pages[0]["request_sha256"] != obs.sha(body):
        raise ValueError("historical OSV query mismatch")
    obs.checked_hash(pages[0]["response_sha256"])
    return x

class _FixtureResponse:
    def __init__(self, url, body, status, content_type, encoding, final_url):
        self.body = io.BytesIO(body)
        self.status = status
        self.final_url = final_url or url
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.headers["Content-Encoding"] = encoding

    def geturl(self):
        return self.final_url

    def read(self, size):
        return self.body.read(size)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.body.close()

class _FixtureOpener:
    """No socket or real opener, and no caller injection of an opener/callback."""
    def __init__(self, fixtures):
        if type(fixtures) is not dict:
            raise ValueError("fixture mapping must be a plain dict")
        self.fixtures = dict(fixtures)
        self.calls = []

    def open(self, request, timeout):
        url = request.full_url
        if request.get_method() != "GET" or request.data is not None or not 0 < timeout <= 8:
            raise ValueError("fixture request refused")
        self.calls.append(url)
        fixture = self.fixtures[url]
        if type(fixture) is not dict or type(fixture.get("body")) is not bytes:
            raise ValueError("invalid fixture")
        response = _FixtureResponse(url, fixture["body"], fixture.get("status", 200),
                                    fixture.get("content_type", "application/vnd.pypi.simple.v1+json" if url.startswith("https://pypi.org/") else "application/octet-stream"),
                                    fixture.get("encoding", "identity"), fixture.get("final_url"))
        return response

class _ReplayTransport(obs.Transport):
    """Reuse the actual merged HTTP-response validation, not a second validator."""
    def __init__(self, rows, historical, fixtures):
        # Do not call Transport.__init__: it creates a real HTTP opener.
        self.rows = rows
        self.started = time.monotonic()
        self.requests = historical["request_count"]
        self.total = historical["response_bytes"] + HISTORICAL_UNCOUNTED_RESERVE + NEW_OVERFLOW_SENTINEL_RESERVE
        self.initial_requests = self.requests
        self.initial_total = self.total
        self.seen = set()
        self.opener = _FixtureOpener(fixtures)

    def __call__(self, method, url, body, limit):
        if (method != "GET" or body is not None or limit not in (obs.MAX_INDEX, obs.MAX_METADATA)
            or not obs.request_allowed(method, url, self.rows) or url in self.seen
            or self.requests - self.initial_requests >= MAX_NEW_REQUESTS):
            raise ValueError("completion request refused")
        self.seen.add(url)
        return super().__call__(method, url, body, limit)

def rehearse(ledger, archive, fixtures):
    """Fixed local replay; no live option, credentials, CLI, or workflow dispatch."""
    rows = obs.load_ledger(ledger)
    historical = _load_historical(archive, rows)
    remaining = rows[1:]
    transport = _ReplayTransport(remaining, historical, fixtures)
    result = {"status": "HOLD_SYNTHETIC_COMPLETION", "mode": "offline_http_response_replay",
              "source": {"run_id": RUN_ID, "revision": RUN_REVISION, "archive_sha256": ARCHIVE_SHA,
                         "receipt_sha256": RECEIPT_SHA, "ledger_sha256": obs.LEDGER_SHA},
              "historical_packages": historical["packages"], "historical_osv": historical["osv"],
              "historical_failure": historical["failure_at"], "historical_osv_freshness_verified": False,
              "historical_request_count": historical["request_count"],
              "historical_response_bytes": historical["response_bytes"],
              "synthetic_packages": [], "failure_at": None, **{k: False for k in DENIALS}}
    for row in remaining:
        try:
            result["synthetic_packages"].append(obs.package_observation(row, transport))
        except obs.PackageFailure as err:
            result["status"] = "HOLD_SYNTHETIC_PARTIAL_OR_FAILED"
            result["failure_at"] = {"source":row["distribution"], "error":err.error, "stage":err.stage}
            break
    result.update(new_request_count=transport.requests-transport.initial_requests,
                  new_response_bytes=transport.total-transport.initial_total,
                  combined_request_count=transport.requests,
                  combined_response_bytes=historical["response_bytes"]+transport.total-transport.initial_total,
                  budget_reserved_bytes=HISTORICAL_UNCOUNTED_RESERVE+NEW_OVERFLOW_SENTINEL_RESERVE,
                  budget_accounted_bytes=transport.total)
    return result
