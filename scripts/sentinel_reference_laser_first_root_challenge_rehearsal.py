"""Offline first-root WWW-Authenticate scheme census candidate.

No credentials, default live factory, approval, owner custody or live CLI.
The synthetic wrapper accepts only trusted synthetic I/O; the shared observer
is also used by the separately gated owner candidate. Conservative
single-challenge subset of RFC 9110; unsupported/ambiguous inputs stay blocked.
"""
import http.client
import json
import re
import ssl
import sys
import time

HOST = "geodata.skogsstyrelsen.se"
PATH = "/arcgis/rest/services/Publikt/Tradh%C3%B6jd_3_2/ImageServer?f=json"
CONTRACT = "laser-first-root-auth-challenge-rehearsal-v1"
SCHEMES = {"basic": "basic", "digest": "digest", "bearer": "bearer",
           "negotiate": "negotiate", "ntlm": "ntlm"}
FLAGS = ("actual_historical_coverage_verified", "actual_reference_verified",
         "model_evaluation_authorized", "live_execution_authorized", "root_schema_observed",
         "authentication_scheme_verified")
TOKEN = r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
SCHEME = re.compile(r"^(" + TOKEN + r")(?: +(.+))?$")
PARAM = re.compile(r"(" + TOKEN + r")[ \t]*=[ \t]*(" + TOKEN +
                   r'|"(?:[\x20-\x21\x23-\x5b\x5d-\x7e]|\\[\x20-\x7e])*")')
TOKEN68 = re.compile(r"[A-Za-z0-9._~+/\-]+=*")


class Stop(ValueError):
    pass


def _parameters(text):
    """Parse bounded auth-param list; refuse combined challenges or duplicates."""
    params = {}
    pos = 0
    while pos < len(text):
        match = PARAM.match(text, pos)
        if not match:
            return None
        name, value = match.groups()
        name = name.lower()
        if name in params or len(params) >= 16:
            return None
        params[name] = value
        pos = match.end()
        while pos < len(text) and text[pos] in " \t":
            pos += 1
        if pos == len(text):
            return params
        if text[pos] != ",":
            return None
        pos += 1
        while pos < len(text) and text[pos] in " \t":
            pos += 1
        if pos == len(text):
            return None
    return None


def _classify(values):
    """Only finite labels escape; values/realm/token/URI are never returned."""
    if values is None or (type(values) is list and not values):
        return "missing"
    if type(values) is not list:
        return "malformed"
    if len(values) > 4:
        return "budget_exceeded"
    total = 0
    for value in values:
        if type(value) is not str:
            return "malformed"
        total += len(value)
        if total > 4096:
            return "budget_exceeded"
        if not value or any(not 32 <= ord(ch) <= 126 and ch != "\t" for ch in value):
            return "malformed"
    if len(values) != 1:
        return "ambiguous"
    match = SCHEME.fullmatch(values[0].strip(" \t"))
    if not match:
        return "malformed"
    name, rest = match.groups()
    name = name.lower()
    if name not in SCHEMES:
        return "unsupported"
    if rest is None:
        return SCHEMES[name] if name in ("negotiate", "ntlm") else "ambiguous"
    params = _parameters(rest)
    if name == "basic":
        # Conservative subset: realm required; optional UTF-8 charset only.
        if (params is None or "realm" not in params or set(params) - {"realm", "charset"}
                or ("charset" in params and params["charset"].lower() not in ('"utf-8"', "utf-8"))):
            return "ambiguous"
        return "basic"
    if params is not None or (name in ("negotiate", "ntlm") and TOKEN68.fullmatch(rest)):
        return SCHEMES[name]
    return "ambiguous"


def _report(reason, attempts=0, diagnostic=None, scheme="not_applicable"):
    return {"contract": CONTRACT, "status": "blocked", "reason": reason,
            "synthetic_request_attempts_upper_bound": attempts, "network_requests": 0,
            "challenge_scheme_observed": scheme, "diagnostic": diagnostic,
            **dict.fromkeys(FLAGS, False)}


def _remaining(deadline):
    now = time.monotonic()
    if not now < deadline <= now+15:
        raise Stop("deadline")
    return deadline-now


def _observe(index, deadline, *, connection_factory, report):
    """No Authorization or Proxy-Authorization, no default connection factory.

    http.client may parse/read ahead protocol bytes; only WWW-Authenticate
    on HTTP 401 is accessed by the application, never body/other headers.
    """
    from scripts import sentinel_reference_laser_http_status_contract as status
    if type(index) is not int or index != 0:
        return report("request_outside_plan")
    if type(deadline) not in (int,float):
        return report("deadline")
    connection = response = None
    attempts = 0
    diagnostic = None
    scheme = "not_applicable"
    reason = "transport_error"
    try:
        _remaining(deadline)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_default_certs(ssl.Purpose.SERVER_AUTH)
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise Stop("tls_context")
        connection = connection_factory(HOST,443,timeout=_remaining(deadline),context=context)
        connection.connect()
        connection.auto_open = 0
        connection.sock.settimeout(_remaining(deadline))
        attempts = 1
        connection.request("GET",PATH,headers={
            "Accept":"application/json","Accept-Encoding":"identity",
            "Connection":"close","User-Agent":"Skogssikt-auth-challenge/1"})
        connection.sock.settimeout(_remaining(deadline))
        response=connection.getresponse()
        _remaining(deadline)
        numeric=response.status
        if type(numeric) is not int or not 100<=numeric<=599:
            raise Stop("invalid_http_status")
        diagnostic=status.classify_status(0,numeric)
        reason=diagnostic["reason"]
        if numeric==401:
            try:
                scheme=_classify(response.headers.get_all("WWW-Authenticate"))
            except Exception:
                scheme="unavailable"
        _remaining(deadline)
    except Stop as exc:
        reason=exc.args[0] if len(exc.args)==1 and exc.args[0] in ("deadline","tls_context","invalid_http_status") else "transport_error"
        diagnostic,scheme=None,"not_applicable"
    except TimeoutError:
        reason,diagnostic,scheme="deadline_or_io_timeout",None,"not_applicable"
    except Exception:
        reason,diagnostic,scheme="transport_error",None,"not_applicable"
    finally:
        cleanup=True
        for item in (response,connection):
            if item is not None:
                try:
                    item.close()
                except Exception:
                    cleanup=False
        if not cleanup:
            reason,diagnostic,scheme="cleanup_unverified",None,"not_applicable"
    if diagnostic is not None:
        try:
            _remaining(deadline)
        except Stop:
            reason,diagnostic,scheme="deadline",None,"not_applicable"
    return report(reason,attempts,diagnostic,scheme)


def _capture_synthetic(index, deadline, *, fake_factory):
    """Private synthetic seam; do not supply a real factory to this wrapper."""
    return _observe(index, deadline, connection_factory=fake_factory, report=_report)


def validate_receipt(value):
    """Canonical synthetic receipt only; no proof of actual server identity."""
    from scripts import sentinel_reference_laser_http_status_contract as status
    expected=set(_report("deadline"))
    if (type(value) is not dict or set(value)!=expected
            or value["contract"]!=CONTRACT or value["status"]!="blocked"
            or any(value[k] is not False for k in FLAGS)
            or type(value["network_requests"]) is not int or value["network_requests"]!=0
            or type(value["synthetic_request_attempts_upper_bound"]) is not int
            or value["synthetic_request_attempts_upper_bound"] not in (0,1)
            or type(value["reason"]) is not str or type(value["challenge_scheme_observed"]) is not str):
        raise Stop("untrusted_receipt")
    n=value["synthetic_request_attempts_upper_bound"]
    scheme=value["challenge_scheme_observed"]
    if value["diagnostic"] is None:
        if scheme!="not_applicable" or value["reason"] not in (
                "deadline","deadline_or_io_timeout","transport_error","tls_context",
                "invalid_http_status","cleanup_unverified","request_outside_plan"):
            raise Stop("untrusted_receipt")
        return _report(value["reason"],n)
    try:
        diagnostic=status.validate_receipt(value["diagnostic"],0)
    except status.Blocked:
        raise Stop("untrusted_receipt") from None
    numeric=diagnostic["http_status"]
    permitted=(*SCHEMES.values(),"missing","malformed","ambiguous","unsupported",
               "budget_exceeded","unavailable") if numeric==401 else ("not_applicable",)
    if type(numeric) is not int or n!=1 or value["reason"]!=diagnostic["reason"] or scheme not in permitted:
        raise Stop("untrusted_receipt")
    return _report(value["reason"],n,diagnostic,scheme)


def main():
    print(json.dumps(_report("challenge_activation_not_implemented"),sort_keys=True))
    return 2


if __name__=="__main__":
    sys.exit(main())
