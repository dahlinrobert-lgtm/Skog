"""Owner-gated private-host feed metadata probe; never requests the ZIP."""
import argparse
from contextlib import contextmanager
import http.client
import json
import multiprocessing
import os
from pathlib import Path
import ssl
import sys
import time
from types import SimpleNamespace
from urllib.parse import urlsplit

# Standalone execution from the pinned repository checkout.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import samrad_national_zip_z2 as z

SOCKET_SECONDS = 8
WALL_SECONDS = 30
MEDIA = {"application/atom+xml", "application/xml", "text/xml"}
STOP_ENV = ("SSLKEYLOGFILE", "SSL_CERT_FILE", "SSL_CERT_DIR",
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
            "http_proxy", "https_proxy", "all_proxy")


def hold(reason):
    return {"status": "HOLD", "reason": reason, "zip_requests": 0,
            "snapshot_written": False, "national_completeness_proven": False,
            "production_authorized": False}


@contextmanager
def exact_feed_get(url):
    # No configurable destination, sessions, tokens, redirects or retries.
    z.require(url == z.FEED, "unexpected_response")
    if any(os.environ.get(key) for key in STOP_ENV):
        raise RuntimeError("environment_hold")
    target = urlsplit(z.FEED)
    context = ssl.create_default_context()
    conn = http.client.HTTPSConnection(target.hostname, 443,
                                       timeout=SOCKET_SECONDS, context=context)
    try:
        conn.request("GET", target.path, headers={
            "Accept": "application/atom+xml, application/xml, text/xml",
            "Accept-Encoding": "identity", "Connection": "close",
            "User-Agent": "Skogssikt-Samrad-metadata/1",
        })
        response = conn.getresponse()
        try:
            yield SimpleNamespace(url=z.FEED, status=response.status,
                                  headers=response.getheaders(), read=response.read)
        finally:
            response.close()
    finally:
        conn.close()


def observe(fetch):
    """One injected feed call, bounded response, no archive request."""
    result = hold("transport_hold")
    result["attempted_feed_calls"] = 1
    try:
        with fetch(z.FEED) as response:
            if type(response.status) is int and response.status in (
                    301, 302, 303, 307, 308, 401, 403, 404, 429, 500, 502, 503, 504):
                result["reason"] = "http_" + str(response.status)
                return result
            declared = z.response_length(response, z.FEED, z.FEED_LIMIT, MEDIA, required=False)
            raw = bytearray()
            count, digest = z.read_bounded(response, z.FEED_LIMIT, declared, raw.extend)
        delivery = z.parse_feed(bytes(raw))
        result.update(status="PASS_FEED_METADATA_ONLY", feed_bytes=count,
                      feed_sha256=digest, feed_updated=delivery.feed_updated,
                      entry_updated=delivery.entry_updated, delivery_url=delivery.url,
                      declared_zip_bytes=delivery.declared_bytes)
        del result["reason"]
    except z.Hold as exc:
        result["reason"] = str(exc) if str(exc) in z.REASONS else "transport_hold"
    except Exception:
        pass
    return result


def worker(pipe):
    try:
        pipe.send(observe(exact_feed_get))
    finally:
        pipe.close()


def run_once():
    # Separate process so stalled DNS or response reads cannot keep the
    # parent waiting indefinitely. No retry; process startup/cleanup overhead
    # and underlying OS network activity are not a hard egress attestation.
    if any(os.environ.get(key) for key in STOP_ENV):
        return hold("environment_hold")
    ctx = multiprocessing.get_context("spawn")
    reader, writer = ctx.Pipe(duplex=False)
    process = ctx.Process(target=worker, args=(writer,), daemon=True)
    start = time.monotonic()
    try:
        process.start()
        writer.close()
        if not reader.poll(max(0, WALL_SECONDS - (time.monotonic() - start))):
            return hold("deadline_hold")
        result = reader.recv()
        process.join(max(0, WALL_SECONDS - (time.monotonic() - start)))
        if process.is_alive() or process.exitcode != 0:
            return hold("worker_hold")
        return result
    except Exception:
        return hold("worker_hold")
    finally:
        if process.pid is not None and process.is_alive():
            process.kill()
            process.join(2)
        reader.close()
        writer.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-private-host-metadata-only", action="store_true")
    args = parser.parse_args(argv)
    result = (run_once() if args.approved_private_host_metadata_only
              else hold("owner_confirmation_required"))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS_FEED_METADATA_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
