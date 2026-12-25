"""Staged, unconnected HTTPS opener and POSIX synthetic outer-deadline rehearsal.

No CLI, live continuation coordinator, workflow or dispatch wiring.
Constructing the opener does not send a request. Tests replace HTTPS dispatch.
"""
import math
import os
import signal
import ssl
import subprocess
import sys
import time
from urllib import request, error

from scripts import ci_snapshot_metadata_observation as obs

class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("redirect refused")

    def http_error_302(self, req, fp, code, msg, headers):
        fp.close()
        raise ValueError("redirect refused")

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302

class _DirectHTTPSOpener:
    """Fixed ledger scope. No ambient proxy, cookies, auth or redirect handler."""
    def __init__(self, ledger):
        self.rows = tuple(obs.load_ledger(ledger)[1:])
        if any(os.environ.get(k) for k in ("SSLKEYLOGFILE","SSL_CERT_FILE","SSL_CERT_DIR")):
            raise ValueError("ambient TLS override refused")
        self.context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        if not self.context.check_hostname or self.context.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("TLS verification required")
        # No build_opener(): its defaults include proxy and alternate schemes.
        self.director = request.OpenerDirector()
        self.director.add_handler(request.HTTPSHandler(context=self.context))
        self.director.add_handler(_NoRedirect())
        self.director.add_handler(request.HTTPDefaultErrorHandler())
        self.director.add_handler(request.HTTPErrorProcessor())
        self.director.add_handler(request.UnknownHandler())
        self.failed = False

    def open(self, req, timeout):
        try:
            if self.failed or type(req) is not request.Request:
                raise ValueError("opener closed or unexpected request type")
            if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0 < timeout <= 8:
                raise ValueError("invalid timeout")
            if req.get_method() != "GET" or req.data is not None or not obs.request_allowed("GET", req.full_url, self.rows):
                raise ValueError("unapproved request")
            headers = {k.lower():v for k,v in req.header_items()}
            expected = {"user-agent":"Skogssikt-CI-metadata-completion-candidate/1","accept-encoding":"identity"}
            if req.full_url.startswith("https://pypi.org/"):
                expected["accept"] = "application/vnd.pypi.simple.v1+json"
            if headers != expected or req.unredirected_hdrs or req.unverifiable:
                raise ValueError("unexpected headers or request context")
            # Reconstruct the request; do not trust mutable Request host/selector.
            clean = request.Request(req.full_url, headers=expected, method="GET")
            return self.director.open(clean, timeout=timeout)
        except error.HTTPError as exc:
            self.failed = True
            try:
                exc.close()
            except Exception:
                pass
            raise ValueError("HTTP response refused") from None
        except Exception:
            self.failed = True
            raise ValueError("HTTPS opener refused") from None

# Only this sealed synthetic workload can be launched. No external executable,
# URL, shell, environment supplied by the caller, or live worker is accepted.
_FIXTURES = {
    "success": "raise SystemExit(0)",
    "failure": "raise SystemExit(7)",
    "blocked": "import time; time.sleep(60)",
}
def rehearse_outer_deadline(scenario, seconds):
    if os.name != "posix":
        raise ValueError("POSIX fixture only")
    if type(scenario) is not str or scenario not in _FIXTURES:
        raise ValueError("unknown fixture")
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0.1 <= seconds <= 5:
        raise ValueError("fixture deadline outside reviewed range")
    start = time.monotonic()
    child = subprocess.Popen([sys.executable,"-I","-c",_FIXTURES[scenario]],
                             stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,start_new_session=True,
                             env={"PATH":os.defpath})
    killed = False
    try:
        try:
            child.wait(timeout=max(0, seconds-(time.monotonic()-start)))
        except subprocess.TimeoutExpired:
            killed = True
            try:
                os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait(timeout=2)
    finally:
        if child.poll() is None:
            try:
                os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait(timeout=2)
    elapsed = time.monotonic()-start
    status = "HOLD_SYNTHETIC_DEADLINE" if killed or elapsed >= seconds else "HOLD_SYNTHETIC_EXIT"
    return {"status":status,"scenario":scenario,"returncode":child.returncode,
            "terminated_on_timeout":killed,"child_reaped":child.poll() is not None,
            "elapsed_seconds":round(elapsed,6),"deadline_seconds":seconds,
            "live_io_deadline_verified":False,"wire_bytes_verified":False,
            "external_observation_authorized":False}
