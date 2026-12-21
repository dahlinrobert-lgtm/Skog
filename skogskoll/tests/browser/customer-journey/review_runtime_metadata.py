"""Offline-only validator for supplied runtime metadata observations.

No HTTP client, subprocess, resolver, download or execution entry point.
Passing validates consistency of supplied observations, not their provenance,
network bounds, dependency closure, support, safety or authorization.
"""
import hashlib
import json
import re

MAX_BYTES = 2 * 1024 * 1024
MAX_SECONDS = 120
MAX_REQUEST_SECONDS = 30
INDEX_TYPES = ("application/vnd.oci.image.index.v1+json",
               "application/vnd.docker.distribution.manifest.list.v2+json")
MANIFEST_FOR = dict(zip(INDEX_TYPES, (
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
)))
REGISTRY = "https://mcr.microsoft.com/v2/playwright/python/manifests/"
TAG = REGISTRY + "v1.66.0-noble"
RELEASE = "https://pypi.org/pypi/playwright/1.66.0/json"
VERSION = "1.66.0"
HEX = re.compile(r"[0-9a-f]{64}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
WHEEL = re.compile(r"playwright-1\.66\.0-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+-[A-Za-z0-9_.]+\.whl")


class Hold(ValueError):
    """Fixed reason code only; never includes untrusted content."""


def need(test, reason):
    if not test:
        raise Hold(reason)


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, "duplicate_json_key")
        result[key] = value
    return result


def reject_constant(_):
    raise Hold("invalid_json")


def decode(raw):
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                           parse_constant=reject_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise Hold("invalid_json") from None
    need(type(value) is dict, "invalid_json")
    return value


def descriptor(row, allowed):
    need(type(row) is dict and row.get("mediaType") in allowed
         and type(row.get("digest")) is str and DIGEST.fullmatch(row["digest"])
         and type(row.get("size")) is int and row["size"] > 0
         and not any(k in row for k in ("urls", "data")), "invalid_descriptor")
    return row


def _review(observations, prefix=False):
    report = dict(schema="skogssikt-v1-runtime-metadata-review-1", status="hold",
                  metadata_status="unverified", reviewed_responses=0,
                  body_bytes=0, reason="observation_missing",
                  provenance_verified=False, transport_verified=False,
                  dependency_closure_verified=False,
                  acquisition_authorized=False, execution_authorized=False)
    try:
        need(type(observations) is list and (0 <= len(observations) <= 3 if prefix else len(observations) == 3), "observation_count")
        if prefix and not observations:
            return dict(report, next_url=TAG, next_media_types=INDEX_TYPES, next_expected_bytes=None)
        previous_end = 0

        def response(i, url, media_types, registry):
            nonlocal previous_end
            row = observations[i]
            need(type(row) is dict and set(row) == {
                "url", "method", "status", "media_type", "content_digest",
                "start_ms", "end_ms", "body", "redirected", "credentials", "retried"
            }, "observation_fields")
            need(row["url"] == url and row["method"] == "GET"
                 and row["redirected"] is False and row["credentials"] is False
                 and row["retried"] is False, "request_scope")
            need(type(row["start_ms"]) is int and type(row["end_ms"]) is int
                 and previous_end <= row["start_ms"] <= row["end_ms"] <= MAX_SECONDS * 1000
                 and row["end_ms"] - row["start_ms"] <= MAX_REQUEST_SECONDS * 1000,
                 "time_bounds")
            previous_end = row["end_ms"]
            need(type(row["status"]) is int and row["status"] == 200, "http_status")
            need(row["media_type"] in media_types, "media_type")
            raw = row["body"]
            need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES - report["body_bytes"],
                 "byte_bounds")
            report["body_bytes"] += len(raw)
            if registry:
                need(row["content_digest"] == digest(raw), "registry_digest")
            else:
                need(row["content_digest"] is None, "unexpected_digest")
            parsed = decode(raw)
            report["reviewed_responses"] += 1
            return parsed, raw, row["media_type"]

        index, raw_index, media = response(0, TAG, INDEX_TYPES, True)
        need(type(index.get("schemaVersion")) is int and index["schemaVersion"] == 2
             and index.get("mediaType") == media and type(index.get("manifests")) is list,
             "index_schema")
        matches = []
        for row in index["manifests"]:
            need(type(row) is dict and type(row.get("platform")) is dict, "platform_schema")
            platform = row["platform"]
            if platform.get("os") == "linux" and platform.get("architecture") == "amd64":
                need(set(platform) == {"os", "architecture"}, "platform_ambiguous")
                matches.append(descriptor(row, (MANIFEST_FOR[media],)))
        need(len(matches) == 1, "platform_count")
        child = matches[0]
        if prefix and len(observations) == 1:
            need(child["size"] <= MAX_BYTES - report["body_bytes"], "byte_bounds")
            return dict(report, next_url=REGISTRY + child["digest"],
                        next_media_types=(child["mediaType"],), next_expected_bytes=child["size"])
        manifest, raw_child, child_media = response(1, REGISTRY + child["digest"],
                                                    (child["mediaType"],), True)
        need(digest(raw_child) == child["digest"] and len(raw_child) == child["size"],
             "child_binding")
        need(type(manifest.get("schemaVersion")) is int and manifest["schemaVersion"] == 2
             and manifest.get("mediaType") == child_media
             and type(manifest.get("layers")) is list and bool(manifest["layers"]),
             "manifest_schema")
        oci = media == INDEX_TYPES[0]
        config = descriptor(manifest.get("config"), (
            "application/vnd.oci.image.config.v1+json" if oci
            else "application/vnd.docker.container.image.v1+json",))
        layer_types = (("application/vnd.oci.image.layer.v1.tar+gzip",
                        "application/vnd.oci.image.layer.v1.tar+zstd",
                        "application/vnd.oci.image.layer.v1.tar") if oci else
                       ("application/vnd.docker.image.rootfs.diff.tar.gzip",))
        layers = [descriptor(row, layer_types) for row in manifest["layers"]]

        if prefix and len(observations) == 2:
            need(report["body_bytes"] < MAX_BYTES, "byte_bounds")
            return dict(report, next_url=RELEASE, next_media_types=("application/json",),
                        next_expected_bytes=None)

        release, raw_release, _ = response(2, RELEASE, ("application/json",), False)
        info = release.get("info")
        need(type(info) is dict and info.get("name") == "playwright"
             and info.get("version") == VERSION and info.get("yanked") is False
             and type(info.get("requires_python")) is str and bool(info["requires_python"])
             and type(info.get("requires_dist")) is list and bool(info["requires_dist"])
             and all(type(item) is str and 0 < len(item) <= 1024 for item in info["requires_dist"])
             and type(release.get("urls")) is list, "release_identity")
        wheels = []
        for row in release["urls"]:
            need(type(row) is dict and type(row.get("filename")) is str, "release_file")
            filename = row["filename"]
            if row.get("packagetype") != "bdist_wheel" or "manylinux" not in filename or "x86_64" not in filename:
                continue
            hashes = row.get("digests")
            need(WHEEL.fullmatch(filename) and row.get("yanked") is False
                 and type(row.get("size")) is int and row["size"] > 0
                 and type(hashes) is dict and type(hashes.get("sha256")) is str
                 and HEX.fullmatch(hashes["sha256"]), "wheel_metadata")
            wheels.append(dict(filename=filename, bytes=row["size"], sha256=hashes["sha256"]))
        need(0 < len(wheels) <= 16 and len({w["filename"] for w in wheels}) == len(wheels),
             "wheel_count")
        report.update(metadata_status="consistent", reason="independent_runtime_review_pending",
                      index_digest=digest(raw_index), child_digest=child["digest"],
                      config_digest=config["digest"], declared_layer_bytes=sum(x["size"] for x in layers),
                      declared_config_bytes=config["size"], layer_count=len(layers),
                      release_metadata_digest=digest(raw_release), wheel_candidates=wheels,
                      declared_dependency_count=len(info["requires_dist"]))
    except Hold as exc:
        report["reason"] = str(exc)
    except (TypeError, ValueError, OverflowError, RecursionError):
        report["reason"] = "invalid_observation"
    return report


def review(observations):
    """Preserve the complete three-response review contract."""
    return _review(observations)


def review_prefix(observations):
    """Derive only the next metadata request from a valid prefix, never authority."""
    return _review(observations, prefix=True)
