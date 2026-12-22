"""Offline same-toolchain repeat-build witness, not a provenance verifier.

Historical reference from #2106 is an observed CI record, not a publisher pin.
No process, file, network, signature, library-loading or authorization API.
"""
if __name__ == "__main__":
    print('{"decision":"HOLD","reason":"inert_build_origin_contract"}')
    raise SystemExit(2)

import hashlib
import struct
from types import MappingProxyType
from . import sentinel_reference_laser_windows_pe_dependency_contract as pe

MAX_BYTES = 4 * 1024 * 1024
REFERENCE_REVISION = "98ebfb0a5231e50cf0e400a44a4c6caae8a80e23"
REFERENCE_COMPILER = "0aeaac2ec1ba2fb290ad3a4bbe7b76d5baedd3743530e5da6d64fb57a2d71850"
REFERENCE_VERSION = "15.2.0"
REFERENCE_TARGET = "x86_64-w64-mingw32"
REFERENCE_IMPORTS = (
    ("api-ms-win-crt-environment-l1-1-0.dll", 1),
    ("api-ms-win-crt-heap-l1-1-0.dll", 4),
    ("api-ms-win-crt-locale-l1-1-0.dll", 1),
    ("api-ms-win-crt-math-l1-1-0.dll", 1),
    ("api-ms-win-crt-private-l1-1-0.dll", 4),
    ("api-ms-win-crt-runtime-l1-1-0.dll", 14),
    ("api-ms-win-crt-stdio-l1-1-0.dll", 5),
    ("api-ms-win-crt-string-l1-1-0.dll", 5),
    ("kernel32.dll", 42),
)
SOURCE_PINS = MappingProxyType({
    "guarded_reader_job_composition": "86c69314afc934a3734ba538124bc6df741d6284821afb43c00ba4659aad4e0b",
    "path_fixture": "514887165775766035a3ab5410688aeae6196ba92194bc0e583ae93df3c1098c",
    "reader_fixture": "ffd19bbc87701bd41fec25e2e50b1ec35128f9bd0415de7b9fba4c2d726e2c45",
    "job_fixture": "278b32ff5e855020e30fef7846294268e01dcb03b9d27d8c0e7eecee801a0f83",
})
COMMON_FLAGS = ("-std=c17", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                "-frandom-seed=skogssikt-native-repeat-v1")
WINDOWS_FLAGS = COMMON_FLAGS + ("-static", "-Wl,--no-insert-timestamp")


def _digest(value):
    return type(value) is str and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _exact(value, expected):
    return (type(value) is dict and set(value) == set(expected)
            and all(type(value[k]) is type(v) and value[k] == v for k, v in expected.items()))


def _report(reason, **observed):
    return {"decision": "HOLD", "reason": reason, "same_toolchain_repeat_match": False,
            "historical_compiler_match": None, "historical_import_match": None,
            "binary_sha256": None, "actual_build_provenance_verified": False,
            "actual_dependency_provenance_verified": False, "actual_runtime_provenance_verified": False,
            "actual_network_isolation_verified": False, "hard_os_deadline_verified": False,
            "native_binding_authorized": False, "census_authorized": False,
            "listing_authorized": False, "download_authorized": False, **observed}


def compare_build_pair(first, second, witness):
    """Check bounded binary bytes against explicit observed build inputs.

    Equal output is only repeatability in one toolchain, not reproducibility
    across independent trusted builders. The witness is not authenticated.
    """
    if any(type(x) is not bytes or not 1 <= len(x) <= MAX_BYTES for x in (first, second)):
        return _report("binary_size_rejected")
    keys = {"platform", "recipe", "source_before", "source_after", "compiler_before",
            "compiler_after", "target", "version", "distinct_output_slots"}
    if type(witness) is not dict or set(witness) != keys or type(witness["platform"]) is not str or witness["platform"] not in ("win32", "linux"):
        return _report("witness_rejected")
    windows = witness["platform"] == "win32"
    recipe = WINDOWS_FLAGS if windows else COMMON_FLAGS
    if (type(witness["recipe"]) is not tuple or witness["recipe"] != recipe or witness["distinct_output_slots"] is not True
            or not _exact(witness["source_before"], dict(SOURCE_PINS)) or not _exact(witness["source_after"], dict(SOURCE_PINS))):
        return _report("source_recipe_rejected")
    if (not _digest(witness["compiler_before"]) or not _digest(witness["compiler_after"])
            or witness["compiler_before"] != witness["compiler_after"]
            or type(witness["target"]) is not str or not 1 <= len(witness["target"]) <= 64
            or type(witness["version"]) is not str or not 1 <= len(witness["version"]) <= 32):
        return _report("compiler_observation_rejected")
    if first != second:
        return _report("repeat_bytes_differ")
    digest = hashlib.sha256(first).hexdigest()
    if windows:
        census = pe.inspect_fixture(first)
        if census["reason"] != "ordinary_imports_observed" or census["binary_sha256"] != digest:
            return _report("pe_binding_rejected")
        offset = struct.unpack_from("<I", first, 60)[0]
        if struct.unpack_from("<I", first, offset + 8)[0] != 0:
            return _report("timestamp_not_zero")
        compiler_match = (witness["compiler_before"] == REFERENCE_COMPILER and witness["target"] == REFERENCE_TARGET
                          and witness["version"] == REFERENCE_VERSION)
        import_match = census["ordinary_imports"] == REFERENCE_IMPORTS
    else:
        if not first.startswith(b"\x7fELF"):
            return _report("elf_prefix_rejected")
        compiler_match = import_match = None
    return _report("same_toolchain_repeat_observed", same_toolchain_repeat_match=True,
                   binary_sha256=digest, historical_compiler_match=compiler_match,
                   historical_import_match=import_match)
