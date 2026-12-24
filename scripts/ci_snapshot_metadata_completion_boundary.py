"""Inert continuation boundary candidate. No real opener factory or CLI."""
import math
import time
from urllib.request import Request

from scripts import ci_snapshot_metadata_continuation as cont
from scripts import ci_snapshot_metadata_observation as obs

CHUNK = 65536

class _CompletionBoundary:
    """An injected response seam; application-body accounting, not wire accounting.

    A future reviewed adapter must enforce direct TLS, no redirects/proxies,
    cancellation of blocked I/O and an independent outer process deadline.
    This module deliberately does not instantiate such an adapter.
    """
    def __init__(self, rows, historical, opener, clock):
        self.rows = tuple(rows)
        self.opener = opener
        self.clock = clock
        self.started = self.last_clock = clock()
        self.initial_total = historical["response_bytes"] + cont.HISTORICAL_UNCOUNTED_RESERVE
        self.initial_requests = historical["request_count"]
        self.requests = 0
        self.received = 0
        self.failed_read_reserve = 0
        self.failed = False
        self.failure_code = None
        self.position = 0

    @property
    def accounted(self):
        return self.initial_total + self.received + self.failed_read_reserve

    def _time_left(self):
        now = self.clock()
        if not math.isfinite(now) or not math.isfinite(self.started) or now < self.last_clock:
            raise ValueError("invalid clock")
        self.last_clock = now
        left = obs.MAX_SECONDS - (now - self.started)
        if left <= 0:
            raise ValueError("deadline reached")
        return left

    def _check_request(self, method, url, body, limit):
        if self.failed or self.position >= 2 * len(self.rows) or self.requests >= cont.MAX_NEW_REQUESTS:
            raise ValueError("closed or exhausted boundary")
        if self.initial_requests + self.requests >= obs.MAX_REQUESTS or self.accounted >= obs.MAX_TOTAL:
            raise ValueError("combined budget exhausted")
        row = self.rows[self.position // 2]
        if method != "GET" or body is not None:
            raise ValueError("only GET without payload")
        if self.position % 2 == 0:
            expected = f"https://pypi.org/simple/{row['distribution']}/"
            if url != expected or limit != obs.MAX_INDEX:
                raise ValueError("unexpected index request")
        elif limit != obs.MAX_METADATA or not obs.request_allowed("GET", url, [row]) or not url.endswith(".metadata"):
            raise ValueError("unexpected sidecar request")

    @staticmethod
    def _check_headers(response, url, limit, available):
        if response.status != 200 or response.geturl() != url:
            raise ValueError("response identity refused")
        headers = response.headers
        encoding = headers.get_all("Content-Encoding", [])
        if len(encoding) > 1 or (encoding and encoding[0] != "identity"):
            raise ValueError("content encoding refused")
        types = headers.get_all("Content-Type", [])
        if len(types) != 1:
            raise ValueError("content type refused")
        ctype = headers.get_content_type()
        if url.startswith("https://pypi.org/"):
            allowed = ("application/vnd.pypi.simple.v1+json",)
        else:
            allowed = ("application/octet-stream", "text/plain")
        if ctype not in allowed:
            raise ValueError("content type refused")
        lengths = headers.get_all("Content-Length", [])
        if not lengths:
            return None
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 12:
            raise ValueError("content length refused")
        length = int(lengths[0])
        # Without spare space no EOF probe is allowed, so fail conservatively.
        if length >= min(limit, available):
            raise ValueError("declared response budget refused")
        return length

    def __call__(self, method, url, body, limit):
        code = "request_scope_or_budget"
        try:
            self._check_request(method, url, body, limit)
            code = "deadline_before_open"
            timeout = min(8, self._time_left())
            headers = {"User-Agent":"Skogssikt-CI-metadata-completion-candidate/1","Accept-Encoding":"identity"}
            if url.startswith("https://pypi.org/"):
                headers["Accept"] = "application/vnd.pypi.simple.v1+json"
            request = Request(url, headers=headers, method="GET")
            self.requests += 1
            chunks = []
            size = 0
            code = "response_open"
            with self.opener.open(request, timeout=timeout) as response:
                code = "deadline_after_open"
                self._time_left()
                code = "response_headers"
                length = self._check_headers(response, url, limit, obs.MAX_TOTAL-self.accounted)
                while True:
                    code = "deadline_before_read"
                    self._time_left()
                    code = "body_budget"
                    n = min(CHUNK, limit-size, obs.MAX_TOTAL-self.accounted)
                    if n <= 0:
                        raise ValueError("no room for EOF check")
                    code = "body_read"
                    try:
                        chunk = response.read(n)
                    except Exception:
                        # The read may have consumed up to n bytes before raising.
                        self.failed_read_reserve += n
                        raise ValueError("read failed") from None
                    if type(chunk) is not bytes:
                        self.failed_read_reserve += n
                        raise ValueError("non-byte response")
                    # Count every delivered body byte before validating or checking time.
                    self.received += len(chunk)
                    size += len(chunk)
                    code = "read_cap_contract"
                    if len(chunk) > n:
                        raise ValueError("opener violated read cap")
                    code = "deadline_after_read"
                    self._time_left()
                    if not chunk:
                        break
                    chunks.append(chunk)
                code = "content_length_mismatch"
                if length is not None and size != length:
                    raise ValueError("content length mismatch")
                code = "response_close"
            code = "deadline_after_close"
            self._time_left()
            self.position += 1
            return b"".join(chunks)
        except Exception:
            if not self.failed:
                self.failure_code = code
            self.failed = True
            raise ValueError("completion boundary refused") from None

def rehearse(ledger, archive, fixtures):
    """Only plain fixture mapping allowed; no callable/real opener accepted here."""
    rows = obs.load_ledger(ledger)
    historical = cont._load_historical(archive, rows)
    opener = cont._FixtureOpener(fixtures)
    boundary = _CompletionBoundary(rows[1:], historical, opener, time.monotonic)
    result = {"status":"HOLD_SYNTHETIC_BOUNDARY", "mode":"offline_response_boundary",
              "source":{"run_id":cont.RUN_ID, "revision":cont.RUN_REVISION,
                        "archive_sha256":cont.ARCHIVE_SHA, "receipt_sha256":cont.RECEIPT_SHA,
                        "ledger_sha256":obs.LEDGER_SHA},
              "historical_packages":historical["packages"], "historical_osv":historical["osv"],
              "historical_osv_freshness_verified":False, "historical_failure":historical["failure_at"],
              "synthetic_packages":[], "failure_at":None,
              "wire_bytes_verified":False, "blocking_io_deadline_verified":False,
              **{key:False for key in cont.DENIALS}}
    for row in rows[1:]:
        try:
            result["synthetic_packages"].append(obs.package_observation(row, boundary))
        except obs.PackageFailure as exc:
            result["status"] = "HOLD_SYNTHETIC_BOUNDARY_FAILED"
            result["failure_at"] = {"source":row["distribution"], "stage":exc.stage, "error":exc.error, "boundary_code":boundary.failure_code}
            break
    result.update(new_request_count=boundary.requests,
                  combined_request_count=boundary.initial_requests+boundary.requests,
                  new_delivered_body_bytes=boundary.received,
                  failed_read_reserved_bytes=boundary.failed_read_reserve,
                  historical_uncredited_reserved_bytes=cont.HISTORICAL_UNCOUNTED_RESERVE,
                  budget_accounted_bytes=boundary.accounted)
    return result
