"""Offline Phase B descriptor projection; never an acquisition or runtime authority.

Only caller-supplied original ZIP bytes and externally recorded size/hash,
plus exact pinned public source bytes. No CLI, network, install, archive
extraction, workflow or persistence. Result contains PRIVATE metadata pins;
retain it privately; publish only a separately sanitized summary.
"""
import hashlib
import re
import types

VERSION = "1.66.1"
PINS = {
    "readback": "1ab966276029e7ae997af408219ea6d4480c505629194adca3f8f3b52a37aa9a",
    "review": "cad3f6237357b0e17b67a1ce9b1ce7bfb247ceaa6e684d35328eac5c6df1e58f",
    "workflow": "ffb007fb3811f7ca0bf07d7f574a989a5cf19d8f071af7ee409c1063b89799c8",
}
MAX_SAFE_INT = (1 << 53) - 1
GATE_NAME = "pm035-playwright-metadata-preflight.py"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load_module(raw, pin, name):
    require(type(raw) is bytes and sha(raw) == pin, "source pin")
    mod = types.ModuleType(name)
    mod.__file__ = name + ".py"
    exec(compile(raw, mod.__file__, "exec"), mod.__dict__)
    return mod


def descriptor(gate, value, types):
    digest, size = gate.descriptor(value, types)
    # A descriptor is not a permission to follow alternative/inline locators.
    require("urls" not in value and "data" not in value, "unsupported locator")
    require(size <= MAX_SAFE_INT, "size range")
    return {"media_type": value["mediaType"], "digest": digest,
            "declared_bytes": size}


def package(gate, value, name):
    checked = gate.package(value, name)
    engines = value.get("engines")
    if engines is not None:
        require(type(engines) is dict and len(engines) <= 100 and
                all(type(k) is str and type(v) is str and 0 < len(k) <= 256
                    and 0 < len(v) <= 1024 for k, v in engines.items()),
                "unsupported engine declaration")
    # unpackedSize, fileCount, download counts etc. do not prove tarball length.
    return {**checked, "tarball": value["dist"]["tarball"],
            "declared_engines": engines, "archive_bytes": None,
            "archive_bytes_verified": False, "dependency_closure_verified": False}


def project_archive(raw, expected_size, expected_sha256, sources):
    """Raise on invalid bytes. Successful projection still unconditionally HOLD.

    Binding is to caller-supplied expected digest/size, not a provider signature
    or authentication of the caller. The caller must independently verify custody.
    """
    require(type(sources) is dict and set(sources) == set(PINS), "source roster")
    for name, pin in PINS.items():
        require(type(sources[name]) is bytes and sha(sources[name]) == pin,
                "source pin")
    rb = load_module(sources["readback"], PINS["readback"], "pm035_ledger_rb")
    rev = load_module(sources["review"], PINS["review"], "pm035_ledger_review")
    adapter, payload = rev.bootstrap(sources["workflow"])
    runner = load_module(adapter, rb.RUNNER_PIN, "pm035_ledger_runner")
    source = runner.decode_sources(payload)
    gate = load_module(source[GATE_NAME], rb.GATE_PIN, "pm035_ledger_gate")
    require(gate.VERSION == rb.VERSION == VERSION and runner.WORKFLOW == rb.WORKFLOW
            and runner.ARCHIVE == rb.ARCHIVE and runner.LIMITS == rb.LIMITS
            and runner.MAX_ZIP == rb.MAX_ZIP, "version/scope mismatch")
    require(type(raw) is bytes and type(expected_size) is int
            and 22 <= expected_size == len(raw) <= rb.MAX_ZIP
            and type(expected_sha256) is str
            and re.fullmatch(r"[a-f0-9]{64}", expected_sha256)
            and sha(raw) == expected_sha256, "archive byte binding")
    data = rb.members(raw)
    require(set(data) == set(rb.LIMITS) | {rb.MANIFEST}, "incomplete originals")
    data.pop(rb.MANIFEST)
    packed, state = runner.pack(data, 0)
    require(packed == raw and state == "CONSISTENT_METADATA_ONLY"
            and rb.scope_matches(data), "canonical original/scope mismatch")
    rb.replay_full(data, gate)
    summary = rb.object_value(data[rb.SUMMARY])
    require(type(summary.get("attempts")) is int and summary["attempts"] == 5,
            "metadata attempt scope")
    index = rb.object_value(data["index.json"])
    manifest = rb.object_value(data["manifest.json"])
    # The pinned replay independently establishes uniqueness and byte matching.
    matches = [x for x in index["manifests"] if
               isinstance(x.get("platform"), dict) and
               x["platform"].get("os") == "linux" and
               x["platform"].get("architecture") == "amd64"]
    require(len(matches) == 1, "platform uniqueness")
    selected = descriptor(gate, matches[0], gate.MANIFEST_TYPES)
    require(selected["digest"] == gate.digest(data["manifest.json"])
            and selected["declared_bytes"] == len(data["manifest.json"]),
            "manifest binding")
    config = descriptor(gate, manifest["config"], gate.CONFIG_TYPES)
    layers = [descriptor(gate, x, gate.LAYER_TYPES) for x in manifest["layers"]]
    unique = {}
    for item in [config, *layers]:
        earlier = unique.setdefault(item["digest"], item)
        require(earlier == item, "conflicting digest descriptor")
    total = sum(x["declared_bytes"] for x in unique.values())
    require(total <= MAX_SAFE_INT, "aggregate range")
    packages = [package(gate, rb.object_value(data[name + ".json"]), name)
                for name in ("playwright", "playwright-core")]
    return {"schema": "pm035-private-descriptor-ledger-v1", "decision": "HOLD",
            "version": VERSION, "archive_bytes": len(raw),
            "archive_sha256": expected_sha256, "original_member_count": len(data),
            "canonical_original_match": True, "semantic_replay_consistent": True,
            "source_pins": dict(PINS),
            "oci": {"registry_repository": "mcr.microsoft.com/playwright",
                    "platform": "linux/amd64",
                    "index": {"digest": gate.digest(data["index.json"]),
                              "observed_metadata_bytes": len(data["index.json"]),
                              "media_type": index["mediaType"]},
                    "manifest": selected, "config": config,
                    "ordered_layers": [{"ordinal": i, **x} for i, x in enumerate(layers)],
                    "unique_config_layer_objects": len(unique),
                    "unique_declared_config_layer_bytes": total,
                    "payload_bytes_verified": False,
                    "decompressed_diff_ids_verified": False},
            "npm": packages, "release_tag": summary["release_tag"],
            "missing": ["independent_source_signature_support_security_licenses",
                        "config_layer_payload_and_diff_id_verification",
                        "npm_archive_byte_sizes_and_hash_verification",
                        "complete_dependency_engine_browser_runtime_closure",
                        "reviewed_acquisition_scope_and_resource_ceiling",
                        "same_job_isolation", "actual_browser_acceptance"],
            "source_authenticity_verified": False, "runtime_qualified": False,
            "custody_authenticated_by_ledger": False, "acquisition_authorized": False,
            "browser_authorized": False, "hosting_authorized": False,
            "publication_authorized": False}


def sanitized(ledger):
    """Only counts and fixed state; no byte totals, digests, URLs or package fields."""
    require(ledger["schema"] == "pm035-private-descriptor-ledger-v1"
            and ledger["decision"] == "HOLD", "ledger shape")
    return {"decision": "HOLD", "original_members": ledger["original_member_count"],
            "oci_configs": 1, "oci_ordered_layers": len(ledger["oci"]["ordered_layers"]),
            "oci_unique_config_layer_objects": ledger["oci"]["unique_config_layer_objects"],
            "npm_metadata_records": len(ledger["npm"]),
            "npm_archive_sizes_unknown": sum(x["archive_bytes"] is None for x in ledger["npm"]),
            "runtime_payloads_verified": 0, "missing_gate_count": len(ledger["missing"]),
            "runtime_qualified": False, "acquisition_authorized": False,
            "browser_authorized": False}
