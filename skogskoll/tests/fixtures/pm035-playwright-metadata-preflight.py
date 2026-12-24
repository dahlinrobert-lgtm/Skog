"""Offline-only, provisional Playwright metadata consistency check.

Fixed candidate, not an acquisition tool or provenance/security attestation.
All input is explicit local JSON metadata; no network, installation or execution.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

VERSION = "1.66.0"
MAX_BYTES = 2 * 1024 * 1024
INDEX_TYPES = {"application/vnd.oci.image.index.v1+json",
               "application/vnd.docker.distribution.manifest.list.v2+json"}
MANIFEST_TYPES = {"application/vnd.oci.image.manifest.v1+json",
                  "application/vnd.docker.distribution.manifest.v2+json"}
CONFIG_TYPES = {"application/vnd.oci.image.config.v1+json",
                "application/vnd.docker.container.image.v1+json"}
LAYER_TYPES = {"application/vnd.oci.image.layer.v1.tar",
               "application/vnd.oci.image.layer.v1.tar+gzip",
               "application/vnd.oci.image.layer.v1.tar+zstd",
               "application/vnd.docker.image.rootfs.diff.tar.gzip"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def read_json(directory, name):
    path = directory / name
    require(stat.S_ISREG(path.lstat().st_mode), "non-regular metadata file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(0 < len(raw) <= MAX_BYTES, "metadata size limit")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                       parse_constant=lambda _: require(False, "non-finite JSON"))
    require(isinstance(value, dict), "metadata root must be object")
    return raw, value


def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def descriptor(value, types):
    require(isinstance(value, dict), "invalid descriptor")
    require(value.get("mediaType") in types, "unexpected descriptor type")
    d = value.get("digest")
    size = value.get("size")
    require(isinstance(d, str) and re.fullmatch(r"sha256:[a-f0-9]{64}", d),
            "invalid descriptor digest")
    require(type(size) is int and size > 0, "invalid descriptor size")
    return d, size


def package(value, name):
    require(value.get("name") == name and value.get("version") == VERSION,
            "package identity mismatch")
    dist = value.get("dist")
    require(isinstance(dist, dict), "missing package dist")
    require(dist.get("tarball") ==
            f"https://registry.npmjs.org/{name}/-/{name}-{VERSION}.tgz",
            "unexpected tarball locator")
    integrity = dist.get("integrity")
    require(isinstance(integrity, str) and integrity.startswith("sha512-"),
            "missing SHA-512 SRI")
    encoded = integrity[7:]
    decoded = base64.b64decode(encoded, validate=True)
    require(len(decoded) == 64 and base64.b64encode(decoded).decode() == encoded,
            "invalid SHA-512 SRI")

    def dependencies(field):
        data = value.get(field, {})
        require(isinstance(data, dict) and len(data) <= 100 and
                all(isinstance(k, str) and k and isinstance(v, str) and v
                    for k, v in data.items()), "invalid dependency map")
        return data

    return {"name": name, "version": VERSION, "sri": integrity,
            "dependencies": dependencies("dependencies"),
            "optional_dependencies": dependencies("optionalDependencies"),
            "peer_dependencies": dependencies("peerDependencies")}


def evaluate(directory):
    require(directory.is_dir() and not directory.is_symlink(),
            "explicit metadata directory required")
    _, receipt = read_json(directory, "tag-receipt.json")
    index_raw, index = read_json(directory, "index.json")
    require(set(receipt) == {"tag", "observed_content_digest"} and
            receipt["tag"] == f"mcr.microsoft.com/playwright:v{VERSION}-noble" and
            receipt["observed_content_digest"] == digest(index_raw),
            "tag receipt/index digest mismatch")
    require(type(index.get("schemaVersion")) is int and index["schemaVersion"] == 2
            and index.get("mediaType") in INDEX_TYPES, "invalid image index")
    manifests = index.get("manifests")
    require(isinstance(manifests, list) and 0 < len(manifests) <= 100,
            "invalid index manifest list")
    candidates = []
    for item in manifests:
        require(isinstance(item, dict), "invalid index item")
        platform = item.get("platform")
        if isinstance(platform, dict) and platform.get("os") == "linux" and platform.get("architecture") == "amd64":
            require(platform.get("variant") in (None, ""), "unexpected amd64 variant")
            candidates.append(item)
    require(len(candidates) == 1, "linux/amd64 descriptor not unique")
    expected_digest, expected_size = descriptor(candidates[0], MANIFEST_TYPES)
    manifest_raw, manifest = read_json(directory, "manifest.json")
    require(len(manifest_raw) == expected_size and digest(manifest_raw) == expected_digest,
            "platform manifest byte/digest mismatch")
    require(type(manifest.get("schemaVersion")) is int and manifest["schemaVersion"] == 2
            and manifest.get("mediaType") == candidates[0]["mediaType"],
            "invalid image manifest")
    config_digest, _ = descriptor(manifest.get("config"), CONFIG_TYPES)
    layers = manifest.get("layers")
    require(isinstance(layers, list) and 0 < len(layers) <= 100, "invalid layer list")
    layer_digests = [descriptor(layer, LAYER_TYPES)[0] for layer in layers]
    _, pn = read_json(directory, "playwright.json")
    _, pc = read_json(directory, "playwright-core.json")
    packages = [package(pn, "playwright"), package(pc, "playwright-core")]
    require(packages[0]["dependencies"].get("playwright-core") == VERSION,
            "playwright/core dependency mismatch")
    _, release = read_json(directory, "release.json")
    require(release.get("tag_name") == "v" + VERSION and
            release.get("html_url") == f"https://github.com/microsoft/playwright/releases/tag/v{VERSION}"
            and release.get("draft") is False and release.get("prerelease") is False,
            "release identity/status mismatch")
    return {"decision": "CONSISTENT_METADATA_ONLY", "version": VERSION,
            "index_digest": digest(index_raw), "manifest_digest": expected_digest,
            "config_digest": config_digest, "layer_digests": layer_digests,
            "packages": packages, "release_tag": release["tag_name"],
            "source_authenticity_verified": False, "signature_verified": False,
            "support_status_verified": False, "package_bytes_verified": False,
            "dependency_closure_verified": False, "runtime_isolation_verified": False,
            "acquisition_authorized": False, "browser_authorized": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata_directory", type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(args.metadata_directory)
    except (OSError, ValueError, TypeError, RecursionError):
        print(json.dumps({"decision": "HOLD", "acquisition_authorized": False,
                          "browser_authorized": False}))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
